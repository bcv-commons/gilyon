#!/usr/bin/env python3
"""Convert four bcv-commons datasets for one Old Testament book to Gilyon collections.

The four datasets state facts about the Hebrew text on MACULA word
identifiers, the ones Gilyon uses, so no anchor is derived here. Each
subcommand writes one collection (spec section 16): a manifest and one
annotation file per chapter, without body documents.

    speakers    bcv-commons/hebrew-speaker-layer   who speaks which words            CC BY 4.0
    addressees  bcv-commons/addressees             who a speech is said to           CC BY-SA 4.0
    entities    bcv-commons/entity-mentions        who or what a word refers to      CC BY-SA 4.0
    facts       bcv-commons/passage-facts          voice, force, sections, form ...  CC BY-SA 4.0

Usage (the sources are datasets on Hugging Face, downloaded at a pinned
revision; `--words` is an SQLite file with a table `tokens` (key, book, ch,
v, text, lexeme), one row per MACULA Hebrew word part, not part of this
repository):

    python3 tools/convert_bcv_layers.py speakers --source import/speaker-layer \\
        --revision <sha> --version v0.16 --book JOS --words heb.sqlite --out collections/speakers
    uv run --with pyarrow tools/convert_bcv_layers.py addressees --source import/addressees \\
        --quotations import/speaker-layer/quotations.tsv --mentions import/entity-mentions \\
        --acai collections/acai --revision <sha> --version v0.8 ...
    uv run --with pyarrow tools/convert_bcv_layers.py entities --source import/entity-mentions \\
        --acai collections/acai --revision <sha> --version v0.3 ...
    python3 tools/convert_bcv_layers.py facts --source import/passage-facts \\
        --notes collections/eng_tn --revision <sha> --version v0.3.7 ...

What is added to the sources, and from where:
  - `check` and `lexemes` hints, from the word table;
  - in `addressees` and `entities`, the ACAI identifier and English label of
    an entity, found by comparing words with the ACAI collection of this
    repository (--acai): the datasets name entities by neutral codes only.
    The identifier is given where every word the two share points to one
    ACAI entity, and that ACAI entity to this code alone;
  - in `facts`, a link to the Translation Note a `note` fact stands for,
    where the collection given with --notes has it.

Anchoring status: `authored` where the source states a fact on the Hebrew
words themselves; `derived` where its words were found from a translation
(a speech from quotation marks, a note from its quoted words, a poetry
layout from an alignment), with the dataset's address as the method.
"""
import argparse
import csv
import hashlib
import json
import re
import sqlite3
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

BASE = "https://gilyon.org/collections/"
HF = "https://huggingface.co/datasets/bcv-commons/"
BOOKS = ("GEN EXO LEV NUM DEU JOS JDG RUT 1SA 2SA 1KI 2KI 1CH 2CH EZR NEH EST JOB PSA PRO ECC SNG ISA JER LAM "
         "EZK DAN HOS JOL AMO OBA JON MIC NAM HAB ZEP HAG ZEC MAL").split()
NAMES = {"JOS": "Joshua"}
MACULA = "MACULA Hebrew (Clear Bible / Biblica, CC BY 4.0)"
BY_US = "Converted to Gilyon by the bcv-commons team; changes are listed in the description."
TYPES = {"person": "gilyon:entity/person", "place": "gilyon:entity/place", "group": "gilyon:entity/group",
         "deity": "acai:deity", "fauna": "acai:fauna", "flora": "acai:flora", "realia": "acai:realia"}
FROM_A_TRANSLATION = {"clear", "layer", "tn", "ult", "bsb"}     # passage-facts sources whose words were found so


PRONOUNS = {"i", "me", "you", "he", "him", "she", "her", "it", "we", "us", "they", "them", "to them", "to him",
            "to her", "to us", "to you", "your", "his", "their", "our", "my", "its"}


def gloss_phrase(glosses):
    """MACULA glosses (`the.officers`, `of.(the)`, `Reubenite[s]`) as one English phrase: dots become spaces,
    bracketed glosses in round brackets are left out, square brackets are dropped and their words kept."""
    parts = [re.sub(r"\([^)]*\)", "", g or "").replace(".", " ").replace("[", "").replace("]", "") for g in glosses]
    phrase = re.sub(r"\s+", " ", " ".join(parts)).strip()
    return phrase or None


def bare(phrase):
    """A gloss as a label of its own: without a leading `of`, `and`, `to` or a trailing `of`."""
    if not phrase:
        return None
    phrase = re.sub(r"^(?:(?:of|and|to|for|from|with)\s+)+", "", phrase)
    return re.sub(r"\s+of$", "", phrase) or None


def nfc(s):
    return unicodedata.normalize("NFC", s)


def dump(path, obj):
    data = (json.dumps(obj, ensure_ascii=False, indent=1) + "\n").encode("utf-8")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return hashlib.sha256(data).hexdigest()


class Words:
    """The words of one book of the pinned Hebrew text, and selectors on them."""

    def __init__(self, path, book):
        self.book, self.tokens, self.order, self.list = book, {}, {}, []
        for key, ch, v, text, lexeme, gloss in sqlite3.connect(path).execute(
                "select key, ch, v, text, lexeme, gloss from tokens where book=? order by key", (book,)):
            if re.fullmatch(r"\d{12}", key) and re.search("[א-ת]", text):
                t = dict(id="o" + key, ch=ch, v=v, text=nfc(text), lexeme=lexeme, gloss=gloss or "")
                self.order[t["id"]] = len(self.list)
                self.tokens[t["id"]] = t
                self.list.append(t)

    def ref(self, ts):
        (c1, v1), (c2, v2) = (ts[0]["ch"], ts[0]["v"]), (ts[-1]["ch"], ts[-1]["v"])
        if (c1, v1) == (c2, v2):
            return f"{self.book} {c1}:{v1}"
        return f"{self.book} {c1}:{v1}-{v2}" if c1 == c2 else f"{self.book} {c1}:{v1}-{c2}:{v2}"

    @staticmethod
    def hints(ts):
        return {"check": {t["id"]: t["text"] for t in ts},
                "lexemes": {t["id"]: "hbo:" + t["lexeme"] for t in ts if t["lexeme"]}}

    def has(self, *keys):
        return all("o" + k in self.tokens for k in keys)

    def span(self, first, last, ref=True):
        """Selector for the words from `first` to `last` (bare keys); None if the text lacks one of them."""
        if not self.has(first, last) or self.order["o" + first] > self.order["o" + last]:
            return None
        ts = self.list[self.order["o" + first]:self.order["o" + last] + 1]
        r = {"ref": self.ref(ts)} if ref else {}
        if len(ts) > 3:                                       # spec 7.4: a Range for more than three words
            return dict(type="Range", **r, first=ts[0]["id"], last=ts[-1]["id"], **self.hints([ts[0], ts[-1]]))
        return dict(type="Words", **r, words=[t["id"] for t in ts], **self.hints(ts))

    def these(self, keys):
        """Selector for exactly these words; None if the text lacks one of them."""
        if not keys or not self.has(*keys):
            return None
        ts = sorted({"o" + k: self.tokens["o" + k] for k in keys}.values(), key=lambda t: self.order[t["id"]])
        return dict(type="Words", ref=self.ref(ts), words=[t["id"] for t in ts], **self.hints(ts))

    def english(self, keys):
        """An English phrase for the words that name someone (bare keys): the MACULA glosses of the words from the
        first to the last, so that the `of` and `and` between them are kept, or of these words alone where they
        lie far apart. None if there is none."""
        ts = sorted((self.tokens["o" + k] for k in keys if "o" + k in self.tokens), key=lambda t: self.order[t["id"]])
        if not ts:
            return None
        whole = self.list[self.order[ts[0]["id"]]:self.order[ts[-1]["id"]] + 1]
        return gloss_phrase(t["gloss"] for t in (whole if len(whole) <= 2 * len(ts) + 4 else ts))

    def pronoun(self, keys):
        """True where the words are only pronouns or pronoun suffixes (`them`, `him` ...)."""
        return all(gloss_phrase([self.tokens["o" + k]["gloss"]]) in PRONOUNS for k in keys if "o" + k in self.tokens)

    def verse(self, key):
        return f"{self.book} {int(key[2:5])}:{int(key[5:8])}"


def target(words, selector, status, method=None, key=None, lost=None):
    """A target on the Hebrew text; a verse with status `unresolved` where the text lacks a word."""
    if selector is None:
        if lost is not None:
            lost.append(key)
        return {"text": "heb", "selector": {"type": "Passage", "ref": words.verse(key)},
                "anchoring": {"status": "unresolved", "detail": "UNKNOWN_WORD"}}
    anchoring = {"status": status}
    if status == "derived":
        anchoring["method"] = method
    return {"text": "heb", "selector": selector, "anchoring": anchoring}


def write(a, name, title, description, license, attribution, source, tool_note, annotations, level=1):
    """Chapter files and the manifest. `annotations`: (bare first key, annotation)."""
    book, low, home, out = a.book, a.book.lower(), BASE + name, Path(a.out)
    texts = {"heb": {"role": "base", "edition": a.edition, "release": a.release, "revision": a.text_revision}}
    credit = {"license": license, "attribution": attribution}
    chapters = defaultdict(list)
    for first, ann in annotations:
        chapters[int(first[2:5])].append((first, ann))
    files, total = [], 0
    for chapter in sorted(chapters):
        stem, place = f"{low}{chapter:03d}", f"{book} {chapter}"
        doc_id = f"{home}/{stem}.gilyon.json"
        anns = [ann for _, ann in sorted(chapters[chapter], key=lambda x: (x[0], x[1]["id"]))]
        if len({x["id"] for x in anns}) != len(anns):
            sys.exit(f"{place}: two annotations with one identifier")
        last = max(last_chapter(x) for x in anns)             # a speech may run on into later chapters
        ref = place if last == chapter else f"{book} {chapter}-{last}"
        doc = {"gilyon": "0.1", "conformsTo": 2 if any("structure" in x for x in anns) else level, "id": doc_id,
               "bodies": "separate",
               "meta": {"title": f"{title} in {place}", "description": description, **credit, "status": "draft",
                        "source": source,
                        "generator": {"name": "tools/convert_bcv_layers.py (bcv-commons/gilyon)", "type": "Software",
                                      "version": "0.1"},
                        "created": a.date + "T00:00:00Z"},
               "texts": texts, "annotations": anns}
        total += len(anns)
        files.append({"path": f"{stem}.gilyon.json", "id": doc_id, "books": [book], "ref": ref,
                      "annotations": len(anns), "sha256": dump(out / f"{stem}.gilyon.json", doc)})
    dump(out / "manifest.json", {
        "gilyon": "0.1", "id": home, "title": {"en": f"{title} in {NAMES.get(book, book)}"},
        "description": description, **credit, "texts": texts, "created": a.date + "T00:00:00Z", "files": files})
    print(f"{name}: {total} annotations in {len(files)} files{tool_note}")


def last_chapter(ann):
    """The chapter in which an annotation's target ends, from its verse reference."""
    start, _, end = ann["target"]["selector"]["ref"].split(" ", 1)[1].partition("-")
    return int((end if ":" in end else start).split(":")[0])


def tsv(path):
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader((line for line in f if not line.startswith("#")), delimiter="\t"))


def parquet(path):
    import pyarrow.parquet as pq                              # only the two subcommands that read Parquet need it
    return pq.read_table(path).to_pylist()


def acai_names(acai, mentions, book_prefix):
    """entity code -> (ACAI identifier, English label), by the words both sources link (see the module text)."""
    word = defaultdict(set)                                   # word id -> ACAI entities named there
    label = {}
    for path in sorted(Path(acai).glob("*[0-9].gilyon.json")):
        for ann in json.loads(path.read_text(encoding="utf-8"))["annotations"]:
            link = ann["links"][0]
            sel = ann["target"]["selector"]
            if link["rel"] != "denotes" or sel["type"] != "Words":
                continue
            for w in sel["words"]:
                word[w].add(link["entity"])
            label[link["entity"]] = link.get("label", {}).get("en")
    votes = defaultdict(Counter)
    for m in mentions:
        if m["key"].startswith(book_prefix) and "acai" in m["route"]:
            for e in word.get("o" + m["key"], ()):
                votes[m["entity"]][e] += 1
    one = {code: next(iter(c)) for code, c in votes.items() if len(c) == 1}
    back = Counter(one.values())
    return {code: (e, label.get(e)) for code, e in one.items() if back[e] == 1}


class English:
    """English words for entities and lemmas, from the MACULA glosses of the whole Hebrew Bible, for a label
    where ACAI gives none."""

    def __init__(self, path, mentions, book_prefix):
        db = sqlite3.connect(path)
        gloss = dict(db.execute("select key, gloss from tokens"))
        here, anywhere = defaultdict(Counter), defaultdict(Counter)
        for m in mentions:                                    # the gloss each entity's names and nouns have
            g = m["kind"] == "explicit" and bare(gloss_phrase([gloss.get(m["key"])]))
            if g and g.lower() not in PRONOUNS:
                (here if m["key"].startswith(book_prefix) else anywhere)[m["entity"]][g] += 1
        self.entity = {c: n.most_common(1)[0][0] for c, n in anywhere.items()}
        self.entity.update({c: n.most_common(1)[0][0] for c, n in here.items()})     # the book's own first
        self.lexeme = {}
        for lexeme, g, n in db.execute("select lexeme, gloss, count(*) from tokens where lexeme != '' "
                                       "group by lexeme, gloss order by lexeme, count(*) desc"):
            g = bare(gloss_phrase([g]))
            if g and lexeme not in self.lexeme and g.lower() not in PRONOUNS:
                self.lexeme[lexeme] = g


def english_label(link, en, basis):
    """Add an English label to a link, and say what it is: `acai` (ACAI's name of the entity) or `gloss` (the
    MACULA glosses of the words that name it, a description rather than a name)."""
    if en:
        link["label"] = {**link.get("label", {}), "en": en}
        link["x-labelBasis"] = basis
    return link


def entity_link(rel, code, names, lemma=None, gloss=None):
    """Links for one entity: its code, and its ACAI identifier where known. Both have an English label: ACAI's
    name where the entity has an ACAI identifier, otherwise `gloss` (the glosses of words that name it)."""
    link = {"rel": rel, "entity": "bcv-entity:" + code}
    if lemma:
        link["label"] = lemma
    if code in names and names[code][1]:
        english_label(link, names[code][1], "acai")
    else:
        english_label(link, gloss, "gloss")
    links = [link]
    if code in names:
        e, en = names[code]
        links.append(english_label({"rel": rel, "entity": e}, en, "acai"))
    return links


def lemma_label(lemmas):
    """A language map from an entity's lemma list (`he:`, `arc:`, `el:` + lemma): the first Hebrew or Aramaic."""
    for tag, lang in (("he:", "hbo"), ("arc:", "arc")):
        for lemma in lemmas or ():
            if lemma.startswith(tag):
                return {lang: nfc(lemma[len(tag):])}
    return None


# ---------------------------------------------------------------------------------------------------------------

def speakers(a):
    words = Words(a.words, a.book)
    prefix = f"{BOOKS.index(a.book) + 1:02d}"
    home, method = BASE + a.name, HF + "hebrew-speaker-layer"
    url = f"{method}/tree/{a.revision}"
    rows = [r for r in tsv(Path(a.source) / "quotations.tsv") if r["first"].startswith(prefix)]
    names, entity_of, glosses = {}, {}, {}
    if a.mentions:                                            # speaker -> entity code -> ACAI, as in `addressees`
        mentions = parquet(Path(a.mentions) / "data" / "mentions.parquet")
        names = acai_names(a.acai, mentions, prefix)
        glosses = English(a.words, mentions, prefix).entity
        joined = defaultdict(set)
        for e in parquet(Path(a.mentions) / "data" / "entities.parquet"):
            for c in e["characters"] or ():
                joined[c].add(e["entity"])
        entity_of = {c: next(iter(es)) for c, es in joined.items() if len(es) == 1}
    out, lost, named, far = [], [], 0, 0
    labelled = Counter()
    for r in rows:
        ann = {"id": f"{home}/a/{r['id']}", "motivation": "classifying", "category": ["gilyon:discourse/quotation"],
               "target": target(words, words.span(r["first"], r["last"]), "derived", method, r["first"], lost)}
        links = []
        name = {"hbo": nfc(r["speaker"])} if r["speaker"] else None
        refs = r["speaker_ref"].split()
        said = words.english(refs) if refs else None          # the glosses of the words naming the speaker here
        if refs:
            sel = words.these(refs)
            if sel:
                links.append(english_label({"rel": "speaker", "target": target(words, sel, "authored"),
                                            **({"label": name} if name else {})}, said, "gloss"))
                named += 1
            else:
                far += 1
        code = entity_of.get(r["speaker_id"])
        if r["speaker_id"]:
            proper = {"hbo": nfc(r["speaker_name"])} if r["speaker_name"] else name
            link = {"rel": "speaker", "entity": "bcv-speaker:" + r["speaker_id"], **({"label": proper} if proper else {})}
            if code in names and names[code][1]:
                english_label(link, names[code][1], "acai")
            else:
                english_label(link, said or glosses.get(code), "gloss")
            links.append(link)
        if code:
            links += entity_link("speaker", code, names, None, said or glosses.get(code))
        if links:
            labelled["acai" if any(l.get("x-labelBasis") == "acai" for l in links) else
                     "gloss" if any("en" in l.get("label", {}) for l in links) else "none"] += 1
        if links:
            ann["links"] = links
        src = {"quotation": r["id"], "level": int(r["level"]), "found": r["basis"]}
        for k, col in (("parent", "parent"), ("speakerBasis", "speaker_basis"), ("quoteType", "quote_type")):
            if r[col]:
                src[k] = r[col]
        if r["divine"] == "Y":
            src["divine"] = True
        if r["speaker_members"]:
            src["members"] = ["bcv-speaker:" + x for x in r["speaker_members"].split()]
        if r["pieces"] not in ("", "1"):
            src["pieces"] = int(r["pieces"])
        ann["source"] = src
        out.append((r["first"], ann))
    description = (
        f"Who speaks which words in {NAMES.get(a.book, a.book)}: every quotation of the Hebrew Bible Speaker Layer "
        f"({a.version}), converted to Gilyon. Each annotation is one quotation, on the Hebrew words from its first "
        "to its last, by the source's own MACULA identifiers. The speaker is in `links`: the words of the text "
        "that name the speaker (a link to those words, with the Hebrew lemmas as its label), and the speaker "
        "layer's identifier of the person or group, the same in every quotation they speak; where the "
        "Entity mentions dataset joins that identifier to one entity, also the entity's code (`bcv-entity:`, as "
        "in the collections of addressees and entity mentions) and its ACAI identifier where known. A quotation inside "
        "another has `source.level` 2 or more and names the quotation around it in `source.parent`; the last part "
        "of that annotation's identifier is the same value. `source.found` says how the source found the "
        "quotation, `source.speakerBasis` where the speaker's name comes from (`inquit`: the clause that "
        "introduces this quotation; `same speaker in book`: another quotation of the same speaker), "
        "`source.quoteType` the source's type, `source.divine` that the speaker is God. Anchoring is `derived`: "
        "the source starts from the quotation marks of English translations, carried to the Hebrew words through "
        "a word alignment (MACULA Quotation and Speaker Data), and then moves the edges to the Hebrew clauses, "
        "adds quotations inside quotations and applies corrections; no person has confirmed the spans. Changes "
        "from the original: English labels are added (`label.en`) and marked by `x-labelBasis`: `acai` for the "
        "name ACAI gives the entity, `gloss` for the MACULA glosses of the words that name the speaker (a "
        "description, such as 'the officers of the people', not a name); the entity code and ACAI identifier "
        "are added as said; the source's other tables (clause segments, corrections, review rows, parallels) are "
        "not included; a link to the speaker's words is left out where those words are in another book. "
        "Source: " + url)
    attribution = (f"Hebrew Bible Speaker Layer {a.version}, bcv-commons, CC BY 4.0, {method}. It builds on MACULA "
                   "Quotation and Speaker Data, © 2023 by Clear Bible, Inc, CC BY 4.0, "
                   "https://github.com/Clear-Bible/speaker-quotations/, with character data of Glyssen (SIL and "
                   f"Faith Comes By Hearing, MIT), and on {MACULA}. " + BY_US)
    write(a, a.name, "Speakers and quotations", description, "CC-BY-4.0", attribution,
          {"title": "Hebrew Bible Speaker Layer " + a.version, "url": url, "date": a.source_date},
          f"; {named} with the words that name the speaker, {far} with those words in another book, "
          f"{len(lost)} on a word the pinned text lacks; English speaker label " +
          ", ".join(f"{k}: {v}" for k, v in sorted(labelled.items())), out)


def addressees(a):
    words = Words(a.words, a.book)
    prefix = f"{BOOKS.index(a.book) + 1:02d}"
    home, method = BASE + a.name, HF + "hebrew-speaker-layer"
    url = f"{HF}addressees/tree/{a.revision}"
    last = {r["id"]: r["last"] for r in tsv(a.quotations)}
    mentions = parquet(Path(a.mentions) / "data" / "mentions.parquet")
    lemmas = {e["entity"]: lemma_label(e["lemmas"]) for e in parquet(Path(a.mentions) / "data" / "entities.parquet")}
    names = acai_names(a.acai, mentions, prefix)
    english = English(a.words, mentions, prefix)
    glosses = english.entity
    out, lost, stats = [], [], Counter()
    for r in parquet(Path(a.source) / "data" / "quotations.parquet"):
        if r["corpus"] != "hbo" or not r["first"].startswith(prefix) or not r["addressee"]:
            continue
        if r["quote"] not in last:
            sys.exit(f"quotation {r['quote']} is not in the speaker layer given")
        links = []
        hearer_words = words.these(r["addressee_words"].split()) if r["addressee_words"] else None
        keys = r["addressee_words"].split()
        heard = words.english(keys) if hearer_words else None
        if heard and words.pronoun(keys):                      # 'them': say whom, from the source's lemma or entity
            lemma = r["addressee"][len("lemma:"):] if r["addressee"].startswith("lemma:") else None
            heard = (english.lexeme.get(lemma) if lemma else None) or \
                (names[r["addressee"]][1] if r["addressee"] in names else glosses.get(r["addressee"])) or heard
        if hearer_words:
            links.append(english_label({"rel": "addressee", "target": target(words, hearer_words, "authored")},
                                       heard, "gloss" if not (r["addressee"] in names and heard == names[r["addressee"]][1]) else "acai"))
        src = {"quotation": r["quote"], "basis": r["basis"]}
        if r["addressee"].startswith("lemma:"):
            src["addressee"] = r["addressee"]
            stats["a common noun, by its word"] += 1
            if not hearer_words:
                continue
        else:
            links += entity_link("addressee", r["addressee"], names, lemmas.get(r["addressee"]),
                                 heard or glosses.get(r["addressee"]))
            stats["an entity"] += 1
        if r["speaker"]:
            links += entity_link("speaker", r["speaker"], names, lemmas.get(r["speaker"]), glosses.get(r["speaker"]))
        for k, col in (("number", "number"), ("numberBasis", "number_basis"), ("relation", "relation"),
                       ("around", "around")):
            if r[col]:
                src[k] = r[col]
        out.append((r["first"], {
            "id": f"{home}/a/{r['quote']}", "motivation": "identifying", "category": ["gilyon:discourse/addressee"],
            "target": target(words, words.span(r["first"], last[r["quote"]]), "derived", method, r["first"], lost),
            "links": links, "source": src}))
    description = (
        f"Who each speech in {NAMES.get(a.book, a.book)} is said to: the quotations of the bcv-commons Addressees "
        f"dataset ({a.version}) that have a hearer, converted to Gilyon. Each annotation is on the words of one "
        "quotation of the Hebrew Bible Speaker Layer (the same words and the same last part of the identifier as "
        "in the collection of that layer). `links` name the hearer (`addressee`): the word of the text that names "
        "the hearer, where the clause introducing the speech has one, and the hearer's entity code; and the "
        "speaker's entity code (`speaker`). `source.basis` says how the hearer was found: `inquit` (the clause "
        "that introduces the speech names the hearer), `second_person` (whom the second-person words of the "
        "speech refer to), `turn` (a reply to the speech before), `messenger` (the hearer of the messenger's own "
        "speech). `source.number` is the hearer's number, `source.relation` the relation of speaker to hearer "
        "where the source gives one (`divine_to_human`, `to_group`, `parent_to_child` ...), `source.addressee` "
        "the lemma of a hearer that is no entity ('the people'). The source states that nothing was checked by "
        "hand. Added in the conversion: the ACAI identifier and English label of an entity, where the words the "
        "source and the ACAI collection of this catalogue share point to one ACAI entity; and an English label "
        "on every link that has none from ACAI, made from the MACULA glosses: of the words that name the hearer; "
        "where those words are a pronoun ('them'), of the lemma the source gives for the hearer ('men'); for an "
        "entity without such words, of its most frequent name or noun (in this book, else in the Hebrew Bible). Marked "
        "`x-labelBasis`: `gloss` (a description, such as 'the officers of the people') as against `acai` (a name). "
        "Not included: "
        "quotations without a hearer, the second-person check on its own, and the table of persons. Source: " + url)
    attribution = (f"Addressees {a.version}, bcv-commons, CC BY-SA 4.0, {HF}addressees. Built from {MACULA}, ACAI "
                   "Biblical Entity Data (Mission Mutual, CC BY-SA 4.0, github.com/BibleAquifer/ACAI) and the "
                   "bcv-commons speaker layers. " + BY_US)
    write(a, a.name, "Addressees of the speeches", description, "CC-BY-SA-4.0", attribution,
          {"title": "Addressees " + a.version, "url": url, "date": a.source_date},
          "; hearer is " + ", ".join(f"{k}: {v}" for k, v in sorted(stats.items())) +
          f"; {len(names)} entity codes with an ACAI identifier", out)


def entities(a):
    words = Words(a.words, a.book)
    prefix = f"{BOOKS.index(a.book) + 1:02d}"
    home = BASE + a.name
    url = f"{HF}entity-mentions/tree/{a.revision}"
    mentions = parquet(Path(a.source) / "data" / "mentions.parquet")
    ents = {e["entity"]: e for e in parquet(Path(a.source) / "data" / "entities.parquet")}
    names = acai_names(a.acai, mentions, prefix)
    out, lost, stats, used = [], [], Counter(), set()
    for m in mentions:
        if m["lang"] != "hbo" or not m["key"].startswith(prefix):
            continue
        e = ents[m["entity"]]
        out.append((m["key"], {
            "id": f"{home}/a/o{m['key']}.{m['entity']}", "motivation": "identifying", "category": [TYPES[e["type"]]],
            "target": target(words, words.these([m["key"]]), "authored", key=m["key"], lost=lost),
            "links": entity_link("denotes", m["entity"], names, lemma_label(e["lemmas"])),
            "source": {"kind": m["kind"], "route": m["route"], "agree": m["agree"]}}))
        stats[m["kind"], m["route"]] += 1
        used.add(m["entity"])
    description = (
        f"Who or what the words of {NAMES.get(a.book, a.book)} refer to: the bcv-commons Entity Mentions dataset "
        f"({a.version}), converted to Gilyon. Each annotation is one row of the source: one Hebrew word, by its "
        "MACULA identifier, and one entity (a person, place, group, deity, object, plant or animal). "
        "`source.kind` says what the word is: `explicit` (a name or noun), `pronominal` (a pronoun or pronoun "
        "suffix), `subject` (a verb whose implied subject the entity is), `other`. `source.route` says where the "
        "link comes from: `acai` (the ACAI entity data's own word link), `chain` (the reference MACULA gives "
        "from the word, followed to a word ACAI links) or `acai+chain` (both, the same entity). `source.agree` "
        "is `differs` where the two routes name different entities: the word then has one annotation for each, "
        "and neither is preferred. The source names entities by neutral codes, here in `links` with the "
        "authority `bcv-entity` and a Hebrew lemma as the label where the source has one. Added in the "
        "conversion: the ACAI identifier and English label of the entity, where the words the source and the "
        "ACAI collection of this catalogue share point to one ACAI entity, and that entity to this code alone. "
        "The rows of route `acai` say what the ACAI collection of this catalogue says; the rows of route `chain` "
        "(pronouns, suffixes and implied subjects that ACAI does not link) are what this collection adds. Not "
        "included: the tables of entities and of kinship. Source: " + url)
    attribution = (f"Entity Mentions {a.version}, bcv-commons, CC BY-SA 4.0, {HF}entity-mentions. Built from ACAI "
                   "Biblical Entity Data, © Mission Mutual / BiblioNexus, CC BY-SA 4.0, github.com/BibleAquifer/ACAI, "
                   f"and {MACULA}. " + BY_US)
    write(a, a.name, "Entity mentions", description, "CC-BY-SA-4.0", attribution,
          {"title": "Entity Mentions " + a.version, "url": url, "date": a.source_date},
          f"; {len(used)} entities, {sum(1 for e in used if e in names)} with an ACAI identifier; "
          f"{len(lost)} on a word the pinned text lacks; " +
          ", ".join(f"{k} {r}: {n}" for (k, r), n in sorted(stats.items())), out)


def facts(a):
    words = Words(a.words, a.book)
    home, method = BASE + a.name, HF + "passage-facts"
    url = f"{method}/tree/{a.revision}"
    rows = [json.loads(line) for line in (Path(a.source) / "data" / f"{a.book}.jsonl").open(encoding="utf-8")]
    sources = {r["src"]: r for r in tsv(Path(a.source) / "sources.tsv")}
    notes = set()
    if a.notes:
        for path in sorted(Path(a.notes).glob("*[0-9].gilyon.json")):
            notes |= {x["id"] for x in json.loads(path.read_text(encoding="utf-8"))["annotations"]}
    quote = {r["id"]: r["quote"] for r in rows if r["kind"] == "quote"}
    ids, seen = {}, Counter()
    for r in rows:                                            # the source's ids are running numbers; make stable ones
        if r["kind"] == "quote":
            continue
        code = r["kind"] if r["kind"] == "frame" else f"{r['kind']}.{r['value']}"
        base = f"{code}.o{r['first']}"
        seen[base] += 1
        ids[r["id"]] = f"{home}/a/{base}" + (f".{seen[base]}" if seen[base] > 1 else "")
    out, lost, stats, used, linked = [], [], Counter(), set(), 0
    for r in rows:
        if r["kind"] == "quote":
            continue
        derived = bool(FROM_A_TRANSLATION & set(r["src"]))
        status = "derived" if derived else "authored"
        cats = [f"pf:{r['kind']}" if r["kind"] == "frame" else f"pf:{r['kind']}/{r['value']}"]
        ann = {"id": ids[r["id"]], "motivation": "classifying", "category": cats}
        if r["precision"] == "p.verse":
            ann["target"] = {"text": "heb", "selector": {"type": "Passage", "ref": r["ref"]}}
        elif r["kind"] == "section":                          # a break stands after a word
            if words.has(r["after"]):
                t = words.tokens["o" + r["after"]]
                sel = {"type": "Point", "ref": words.ref([t]), "after": t["id"]}
                following = words.order[t["id"]] + 1
                if following < len(words.list):
                    sel["before"] = words.list[following]["id"]
                sel["check"] = {t["id"]: t["text"]}
            else:
                sel = None
            ann["target"] = target(words, sel, status, method, r["after"], lost)
        else:
            ann["target"] = target(words, words.span(r["first"], r["last"]), status, method, r["first"], lost)
        links = []
        if r.get("of") in quote:
            links.append({"rel": "about", "url": f"{BASE}{a.speakers}/a/{quote[r['of']]}"})
        if r.get("verb") in ids:
            links.append({"rel": "about", "url": ids[r["verb"]]})
        src = {"basis": r["basis"], "sources": r["src"], "licence": r["lic"]}
        if r["kind"] == "frame":
            src["lemma"] = nfc(r["value"])
        if r.get("at") and words.has(*r["at"]):
            src["at"] = ["o" + k for k in r["at"]]
        if r["kind"] == "note":
            cats.append("uw:" + r["value"].split(".", 1)[1])
            src["noteId"] = r["tn_id"]
            note = f"{BASE}{a.notes_name}/a/{a.book}.{r['tn_id']}"
            if note in notes:
                links.append({"rel": "about", "url": note})
                linked += 1
        for k in ("layout", "start", "end", "markers", "words", "fit"):
            if k in r:
                src[k] = r[k]
        if "lines" in r:
            src["lines"] = len(r["lines"])
        occ = [words.span(x, y, ref=False) for x, y in r.get("occurrences", [])]
        if r["value"] == "fm.tx.refrain" and occ and all(occ) and ann["target"]["selector"]["type"] != "Passage":
            cats.insert(0, "gilyon:structure/refrain")
            units = [{"id": str(i), "label": str(i), "selector": sel} for i, sel in enumerate(occ, 1)]
            ann["structure"] = {"units": units, "relations": [{"type": "repeats", "units": [u["id"] for u in units]}]}
        if links:
            ann["links"] = links
        if r["lic"] == "CC BY 4.0":
            ann["license"] = "CC-BY-4.0"
        ann["source"] = src
        out.append((r["first"], ann))
        stats[r["kind"]] += 1
        used |= set(r["src"])
    description = (
        f"Facts about the passages of {NAMES.get(a.book, a.book)}: the bcv-commons Passage Facts dataset "
        f"({a.version}), converted to Gilyon. Each annotation is one fact of the source, on the Hebrew words the "
        "source ties it to, and its content is its category: `pf:<kind>/<code>`, the source's own kind and code. "
        f"The codes are explained in English in the source's table {method}/blob/{a.revision}/codes.tsv . "
        "Kinds: `voice` (the narrator's words, outside every speech), `frame` (the verb that introduces a "
        "speech; its lemma is in `source.lemma`), `domain` (the meaning domain of that verb in the UBS "
        "dictionary), `force` (a clause that is a command, a prohibition, a wish or a question, by its grammar; "
        "`source.at` names the words read), `addressee` (the number of a speech's second-person forms, or the "
        "one spoken to in the clause that introduces it), `section` (a paragraph mark of the Masoretic text, as "
        "a position after a word), `form` (a song or list layout, lines set as poetry in a translation, a line "
        "that comes back), `cue` (a word that marks a register), `note` (a place where an unfoldingWord "
        "Translation Note speaks of speech, address or poetry; the article is also given as a `uw:` category, "
        "and the note is linked where the Translation Notes collection of this catalogue has it). A fact about "
        "a speech links to that speech in the collection of the Hebrew Bible Speaker Layer (`links`, `about`), "
        "and a fact about an introducing verb to the `frame` annotation. A line that comes back in its chapter "
        "is a structure of category `gilyon:structure/refrain`, one unit for each place. `source.basis` is the "
        "source's own: `b.source` (a source's value), `b.text` (read from the grammar by a fixed rule), `b.rule` "
        "(inferred by a published rule). `source.sources` and `source.licence` name the sources of the fact and "
        "its licence in the source; an annotation whose fact is CC BY 4.0 there says so in `license`, the "
        "collection as a whole is CC BY-SA 4.0. Anchoring is `authored` where the fact is stated on the Hebrew "
        "itself, and `derived` where its words were found from a translation (the speeches, a note's quoted "
        "words, a translation's poetry lines). Changes from the original: the `quote` facts are left out, since "
        "the Speaker Layer collection holds them; identifiers are made from the kind, the code and the first "
        "word, because the source's are running numbers; the printed lines of a layout are counted, not listed. "
        "Source: " + url)
    credits = "; ".join(sources[s]["attribution"] for s in sorted(used) if sources.get(s, {}).get("attribution"))
    attribution = (f"Passage Facts {a.version}, bcv-commons, CC BY-SA 4.0, {method}. Sources of the facts used here: "
                   f"{credits}. " + BY_US)
    write(a, a.name, "Passage facts", description, "CC-BY-SA-4.0", attribution,
          {"title": "Passage Facts " + a.version, "url": url, "date": a.source_date},
          "; " + ", ".join(f"{k}: {n}" for k, n in sorted(stats.items())) +
          f"; {linked} notes linked; {len(lost)} on a word the pinned text lacks", out)


def main():
    ap = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    ap.add_argument("kind", choices=["speakers", "addressees", "entities", "facts"])
    ap.add_argument("--source", required=True, help="folder with the dataset's files")
    ap.add_argument("--revision", required=True, help="the dataset's revision on Hugging Face")
    ap.add_argument("--version", required=True, help="the dataset's own version, e.g. v0.16")
    ap.add_argument("--source-date", required=True)
    ap.add_argument("--book", required=True)
    ap.add_argument("--words", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--name", help="folder name of the collection (default: by kind)")
    ap.add_argument("--quotations", help="addressees: quotations.tsv of the speaker layer")
    ap.add_argument("--mentions", help="addressees, speakers: folder of the entity-mentions dataset")
    ap.add_argument("--acai", help="addressees, entities, speakers: folder of the ACAI collection")
    ap.add_argument("--notes", help="facts: folder of the Translation Notes collection")
    ap.add_argument("--notes-name", default="eng_tn")
    ap.add_argument("--speakers", default="speakers", help="facts: folder name of the speaker collection")
    ap.add_argument("--date", default="2026-12-12")
    ap.add_argument("--edition", default="WLCM")
    ap.add_argument("--release", default="26.04.13")
    ap.add_argument("--text-revision", default="47db250bd55d0d8577f2a94fba114ef16c35b23c")
    a = ap.parse_args()
    a.name = a.name or {"speakers": "speakers", "addressees": "addressees", "entities": "entity_mentions",
                        "facts": "passage_facts"}[a.kind]
    {"speakers": speakers, "addressees": addressees, "entities": entities, "facts": facts}[a.kind](a)


if __name__ == "__main__":
    main()
