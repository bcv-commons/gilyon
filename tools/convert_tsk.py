#!/usr/bin/env python3
"""Convert one Old Testament book of the Treasury of Scripture Knowledge to a Gilyon collection.

The Treasury hangs its cross references on a few words of the King James
Version ("the death.", "Be strong."). This converter finds those words in a
printing of that version, follows a word alignment to the Hebrew words they
render, and writes the identifiers of the Hebrew words: anchoring method
`aligned-quote/1` (registries/methods.json). Nothing about the translation
is written to the output except the quoted words themselves, in `source`.

Output, in the folder --out (spec section 16):

    manifest.json
    jos000.gilyon.json            notes on the whole book (closing remarks)
    jos001.gilyon.json ...        one file per chapter: anchors and references
    eng/jos001.gilyon-bodies.json the wording, where the source has any

Usage:
    python3 tools/convert_tsk.py --book JOS --module import/tsk \\
        --align import/tsk/align --words heb.sqlite --out collections/eng_tsk \\
        [--strongs import/kjv]

Inputs, none of which is in this repository:
  --module   the unpacked CrossWire SWORD module "TSK" (version 1.4, Public
             Domain): https://www.crosswire.org/sword/modules/ModInfo.jsp?modName=TSK
  --align    files of bcv-commons/part-alignments (Hugging Face, CC BY 4.0) for
             the edition eng_cpb, a printing of the King James Version:
             <BOOK>_parts.json (from _index/), the edition's <BOOK>_<fp8>.json
             and _fingerprints.txt, and a folder eng_cpb/ with the chapters of
             the text as bible.helloao.org serves them (<BOOK>_<chapter>.json)
  --words    an SQLite file with a table `tokens` (key, book, ch, v, text,
             lexeme), one row per MACULA Hebrew word part
  --strongs  optional: the unpacked CrossWire SWORD module "KJV", which tags
             the words of the same version with Strong's numbers. It is a
             second, independent witness: where the Hebrew words found through
             the alignment have exactly the Strong's numbers of the quoted
             words, the anchor is graded "high".

What is changed from the source, and stated in the output:
  - the quoted words are replaced by word identifiers;
  - references are written out in full ("12:6" becomes JOS 12:6) and as
    structured links, one per verse or verse range;
  - the markers "See on" and "*marg." are dropped;
  - the summary at the head of each chapter becomes one annotation per item.
The wording of the notes is otherwise unchanged.
"""
import argparse
import hashlib
import json
import re
import sqlite3
import struct
import sys
import unicodedata
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "examples/code/python/verse_text"))
from bcv_tokenize import tokenize                       # noqa: E402
from helloao_to_usj import merge_book_usj               # noqa: E402
from verse_text import extract_usj                      # noqa: E402

BASE = "https://gilyon.org/collections/"
LICENSE = "CC-BY-4.0"                                    # the source is public domain; the anchors rest on CC BY data
ATTRIBUTION = ("Treasury of Scripture Knowledge (London: Samuel Bagster, about 1830), public domain; text of the "
               "CrossWire SWORD module TSK 1.4. Anchors found with bcv-commons/part-alignments (CC BY 4.0), which "
               "builds on MACULA Hebrew (Clear Bible, CC BY 4.0). Converted to Gilyon by the bcv-commons team; "
               "changes are listed in the description.")
METHOD = "aligned-quote/1"

OT = ("GEN EXO LEV NUM DEU JOS JDG RUT 1SA 2SA 1KI 2KI 1CH 2CH EZR NEH EST JOB PSA PRO ECC SNG ISA JER LAM "
      "EZK DAN HOS JOL AMO OBA JON MIC NAM HAB ZEP HAG ZEC MAL").split()
NT = "MAT MRK LUK JHN ACT ROM 1CO 2CO GAL EPH PHP COL 1TH 2TH 1TI 2TI TIT PHM HEB JAS 1PE 2PE 1JN 2JN 3JN JUD REV".split()
ABBR = dict(zip(("Ge Ex Le Nu De Jos Jud Ru 1Sa 2Sa 1Ki 2Ki 1Ch 2Ch Ezr Ne Es Job Ps Pr Ec So Isa Jer La Eze Da Ho "
                 "Joe Am Ob Jon Mic Na Hab Zep Hag Zec Mal Mt Mr Lu Joh Ac Ro 1Co 2Co Ga Eph Php Col 1Th 2Th 1Ti "
                 "2Ti Tit Phm Heb Jas 1Pe 2Pe 1Jo 2Jo 3Jo Jude Re").split(), OT + NT))
ONE_CHAPTER = {"OBA", "PHM", "2JN", "3JN", "JUD"}


class Module:
    """A SWORD module compressed by book (zCom, zText): the Old Testament half."""

    def __init__(self, folder, encoding):
        d = next(p.parent for p in Path(folder).rglob("ot.bzv"))
        bzs, self.bzz, bzv = ((d / f"ot.{x}").read_bytes() for x in ("bzs", "bzz", "bzv"))
        self.blocks = [struct.unpack("<III", bzs[i:i + 12]) for i in range(0, len(bzs), 12)]
        self.entries = [struct.unpack("<IIH", bzv[i:i + 10]) for i in range(0, len(bzv), 10)]
        self.encoding, self.cache = encoding, {}

    def first(self, number):
        """Index of the first entry stored in block `number`."""
        return next(k for k, e in enumerate(self.entries) if e[0] == number and e[2])

    def book(self, number, counts, i):
        """-> {(chapter, verse): text}. `number`: the block of the book; `counts`: verses per
        chapter; `i`: the index of the book's first verse. The index has one slot per verse
        and one before each chapter, the same in every module with this verse numbering.
        """
        out = {}
        for chapter in sorted(counts):
            for verse in range(1, counts[chapter] + 1):
                block, start, size = self.entries[i]
                if size:
                    if block != number:
                        sys.exit(f"module index does not fit the verse counts at {chapter}:{verse}")
                    if block not in self.cache:
                        offset, n, _ = self.blocks[block]
                        self.cache[block] = zlib.decompress(self.bzz[offset:offset + n])
                    out[chapter, verse] = self.cache[block][start:start + size].decode(self.encoding)
                i += 1
            i += 1
        return out


def words_of(text):
    return [t.lower() for t in tokenize(text)]


def occurrences(hay, needle):
    return [k for k in range(len(hay) - len(needle) + 1) if hay[k:k + len(needle)] == needle] if needle else []


# ---------------------------------------------------------------- reading an entry of the Treasury

MARGIN = re.compile(r"(or,?|Heb\.|Chal\.|Gr\.|that is,?) ", re.I)


def clean(s):
    s = re.sub(r"<\s*See definition[^>]*>", "", s)
    return re.sub(r"[ \t]*\n[ \t]*", " ", re.sub(r"<[^>]+>", "", s)).strip()


def groups(entry, found):
    """-> (outline items, [group], closing remarks).

    A group is one quoted phrase with what hangs on it:
    {"quote", "margin": [..], "comment": [..], "refs": [..]}. `found(phrase)` says
    whether the phrase stands in the verse.
    """
    outline, out, remarks = [], [], None
    if "CONCLUDING REMARKS" in entry:
        entry, _, rest = entry.partition("CONCLUDING REMARKS")
        remarks = re.sub(r"<[^>]+>", "", ("CONCLUDING REMARKS" + rest)).strip()
        remarks = re.sub(r"(?<!\n)\n(?!\n)", " ", remarks)
    current = None

    def start(quote):
        nonlocal current
        current = {"quote": quote.strip(), "margin": [], "comment": [], "refs": []}
        out.append(current)

    def text(chunk):
        head, dot, rest = chunk.partition(".")
        if not dot:
            head, rest = chunk, ""
        if rest and not rest[0].isspace():                    # "keyword.A longer remark ..."
            tail = rest.rstrip(". ")
            if not found(head) and found(tail) and len(tail.split()) <= 6 and current:
                current["margin"].append(head.strip() + ".")  # "Jesus.Moses' minister.": a name's other form, then a phrase
                start(tail)
            else:
                start(head)
                current["comment"].append(rest.strip())
            return
        start(head)
        rest = rest.strip()
        while rest:
            if MARGIN.match(rest):                            # "or, do wisely."  "Heb. melt."
                m = re.search(r"\.\s{2,}", rest)
                piece, rest = (rest[:m.start() + 1], rest[m.end():]) if m else (rest, "")
                current["margin"].append(piece.strip())
            else:
                text(rest)                                    # a further phrase in the same line
                return

    for chunk in entry.split("<br />"):
        chunk = chunk.strip()
        if not chunk or chunk.startswith("The Book of") or chunk.startswith("See on"):
            continue
        m = re.match(r'<scripRef passage="[^"]*">(\d+)</scripRef>\s*(.*)', chunk, re.S)
        if m:
            outline.append((int(m[1]), clean(m[2])))
            continue
        m = re.match(r"<scripRef>([^<]*)</scripRef>(.*)", chunk, re.S)
        if m:
            if current is None:
                start("")
            current["refs"].append(m[1])
            if clean(m[2]):
                current["comment"].append(clean(m[2]))
            continue
        text(clean(chunk))
    return outline, [g for g in out if g["refs"] or g["margin"] or g["comment"]], remarks


def references(strings, book, chapter, problems):
    """'12:6' / '1; Isa 42:1; Heb 3:5,6; 7:23,24' -> ['JOS 12:6', 'JOS 1:1', 'ISA 42:1', ...]"""
    out = []
    for s in strings:
        b, named = book, False
        for item in s.split(";"):
            item = re.sub(r"\*\S*", "", item).strip().rstrip(".,")      # '*marg.', '*Heb'
            if not item:
                continue
            m = re.match(r"((?:[123])?[A-Z][a-z]+)\s+(.*)", item)
            if m:
                if m[1] not in ABBR:
                    problems.append(item)
                    continue
                b, named, item = ABBR[m[1]], True, m[2]
            ch, colon, verses = item.partition(":")
            if not colon:
                if named and b not in ONE_CHAPTER:                    # 'Ps 23': a chapter, or chapters
                    if not re.fullmatch(r"\d+(-\d+)?(,\d+(-\d+)?)*", item):
                        problems.append(item)
                        continue
                    out += [f"{b} {part}" for part in item.split(",")]
                    continue
                ch, verses = ("1" if b in ONE_CHAPTER else str(chapter)), item
            if not re.fullmatch(r"\d+", ch) or not re.fullmatch(r"\d+(-\d+(:\d+)?)?(,\d+(-\d+)?)*", verses):
                problems.append(item)
                continue
            out += [f"{b} {int(ch)}:{part}" for part in verses.split(",")]
    seen = []
    for r in out:
        if r not in seen:
            seen.append(r)
    return seen


# ---------------------------------------------------------------- from the quoted words to Hebrew words

class Alignment:
    def __init__(self, folder, book):
        folder = Path(folder)
        line = next(ln.split() for ln in (folder / "_fingerprints.txt").read_text().splitlines()
                    if ln.startswith(book + " "))
        self.file, prints, n = f"{book}_{line[1]}.json", {}, 0
        for item in line[3:]:
            if ":" in item:
                n, item = int(item.split(":")[0]) - 1, item.split(":")[1]
            n += 1
            prints[n] = item
        parts = json.loads((folder / f"{book}_parts.json").read_text())
        links = json.loads((folder / self.file).read_text())
        self.text, self.verse, self.lexeme = {}, {}, {}
        for chapter in sorted(prints):
            usj = merge_book_usj(book, [json.loads((folder / "eng_cpb" / f"{book}_{chapter}.json").read_text())])
            verses = {int(v["verse"]): v["text"] for v in extract_usj(usj).get(str(chapter), [])}
            lines = [f"{v}:{' '.join(tokenize(verses[v]))}" for v in sorted(verses) if tokenize(verses[v])]
            if hashlib.sha256("\n".join(lines).encode()).hexdigest()[:5] != prints[chapter]:
                sys.exit(f"{book} {chapter}: the text is not the one the alignment was made on")
            for v, t in verses.items():
                self.text[chapter, v] = t
        for (ref, entry), compact in zip(parts.items(), links):
            c, v = ref.split(" ")[1].split(":")
            by_position = {}
            for part in compact.split():                      # '4:3-4' = unit 4 renders words 3 and 4
                unit, _, spans = part.partition(":")
                kind, token = entry["units"][int(unit)][1], entry["units"][int(unit)][3]
                for piece in spans.split(","):
                    if piece == "_":
                        continue
                    lo, _, hi = piece.partition("-")
                    for p in range(int(lo), int(hi or lo) + 1):
                        for key in entry["tokens"][token][0].split("+"):      # a name of two words is one unit
                            by_position.setdefault(p, []).append((kind, key))
                            self.lexeme["o" + key] = entry["tokens"][token][1]  # ... with one lexeme, the name's
            self.verse[int(c), int(v)] = by_position

    def hebrew(self, chapter, verse, positions):
        """The Hebrew word parts rendered by these words of the translation: the
        stems linked to them, or any part where no stem is."""
        linked = [x for p in positions for x in self.verse.get((chapter, verse), {}).get(p, [])]
        stems = [key for kind, key in linked if kind == "stem"]
        return sorted(set(stems or [key for _, key in linked]))


def strongs_tokens(osis):
    """A verse of the tagged King James Version -> [(word, {Strong's numbers})]."""
    out, pos = [], 0
    for m in re.finditer(r'<w\b([^>]*)>(.*?)</w>', osis, re.S):
        out += [(w, set()) for w in words_of(re.sub(r"<[^>]+>", "", re.sub(r"<note.*?</note>", "", osis[pos:m.start()], flags=re.S)))]
        numbers = {int(n) for n in re.findall(r"strong:H0*(\d+)", m[1])}
        out += [(w, numbers) for w in words_of(re.sub(r"<[^>]+>", "", m[2]))]
        pos = m.end()
    return out


def selector(tokens, order, ref):
    """tokens: the chosen word parts, in text order; order: {id: position in the verses' word list}."""
    def hints(ts):
        return {"check": {t["id"]: unicodedata.normalize("NFC", t["text"]) for t in ts},
                "lexemes": {t["id"]: "hbo:" + t["lexeme"] for t in ts if t["lexeme"]}}

    def one(ts):
        if len(ts) > 3:
            return dict(type="Range", ref=ref, first=ts[0]["id"], last=ts[-1]["id"], **hints([ts[0], ts[-1]]))
        return dict(type="Words", ref=ref, words=[t["id"] for t in ts], **hints(ts))

    runs = [[tokens[0]]]                                      # stretches of neighbouring words
    for t in tokens[1:]:
        if order[t["id"]] == order[runs[-1][-1]["id"]] + 1:
            runs[-1].append(t)
        else:
            runs.append([t])
    if len(runs) == 1:
        return one(tokens)
    if len(tokens) <= 3:
        return dict(type="Words", ref=ref, words=[t["id"] for t in tokens], **hints(tokens))
    return dict(type="Composite", items=[one(r) for r in runs])


def dump(path, obj):
    data = (json.dumps(obj, ensure_ascii=False, indent=1) + "\n").encode("utf-8")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return hashlib.sha256(data).hexdigest()


def main():
    ap = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    ap.add_argument("--book", required=True)
    ap.add_argument("--module", required=True)
    ap.add_argument("--align", required=True)
    ap.add_argument("--words", required=True)
    ap.add_argument("--strongs")
    ap.add_argument("--out", required=True)
    ap.add_argument("--name", default="eng_tsk")
    ap.add_argument("--alignment-revision", required=True, help="revision of bcv-commons/part-alignments")
    ap.add_argument("--date", default="2026-12-09")
    ap.add_argument("--edition", default="WLCM")
    ap.add_argument("--release", default="26.04.13")
    ap.add_argument("--revision", default="47db250bd55d0d8577f2a94fba114ef16c35b23c")
    a = ap.parse_args()

    book, low, home = a.book, a.book.lower(), BASE + a.name
    if book not in OT:
        sys.exit("only books of the Hebrew Bible are supported")
    db = sqlite3.connect(a.words)
    counts = dict(db.execute("select ch, max(v) from tokens where book=? group by ch", (book,)))
    hebrew = {}
    for key, ch, v, text, lexeme in db.execute(
            "select key, ch, v, text, lexeme from tokens where book=? order by key", (book,)):
        if re.fullmatch(r"\d{12}", key):
            hebrew.setdefault((ch, v), []).append(dict(id="o" + key, text=text, lexeme=lexeme))
    treasury = Module(a.module, "cp1252")                     # block 0 is its first book; a Bible has one more before it
    start = treasury.first(OT.index(book))                    # the Treasury has an entry for every book's first verse
    entries = treasury.book(OT.index(book), counts, start)
    tagged = Module(a.strongs, "utf-8").book(OT.index(book) + 1, counts, start) if a.strongs else {}
    align = Alignment(a.align, book)

    texts = {"heb": {"role": "base", "edition": a.edition, "release": a.release, "revision": a.revision},
             "ref": {"role": "reference", "versification": "eng"}}
    source_url = "https://www.crosswire.org/sword/modules/ModInfo.jsp?modName=TSK"
    description = (
        f"The cross references and notes on {book} of the Treasury of Scripture Knowledge, converted to Gilyon. "
        "The Treasury hangs each group of references on a few words of the King James Version. Changes from "
        "the original: those words are replaced by the identifiers of the Hebrew words they render in the MACULA "
        f"Hebrew text, found by software and not reviewed (method {METHOD}: the words are located in a printing "
        "of the King James Version and followed through the word alignment of bcv-commons/part-alignments, "
        f"edition eng_cpb, revision {a.alignment_revision[:12]}); the quoted words are kept in `source.quote`; "
        "references are written out in full and given as structured links, one per verse or verse range, in the "
        "verse numbering of the King James Version; the markers \"See on\" and \"*marg.\" are dropped; the summary "
        "at the head of each chapter is given as one annotation per item. The wording of the notes is otherwise "
        "unchanged. An anchor graded \"high\" was also confirmed by the Strong's numbers of the quoted words. "
        "Source: " + source_url)

    chapters, bad_refs = {}, []
    stats = dict(high=0, medium=0, low=0, unresolved=0, verse=0, outline=0, links=0, bodies=0)
    why = {}

    def add(chapter, ann, body):
        chapters.setdefault(chapter, []).append((ann, body))
        stats["links"] += len(ann.get("links", []))
        stats["bodies"] += bool(body)

    def links(refs):
        return [{"rel": "crossReference", "target": {"text": "ref", "selector": {"type": "Passage", "ref": r}}}
                for r in refs]

    for (chapter, verse), entry in sorted(entries.items()):
        english = words_of(align.text[chapter, verse])
        outline, found, remarks = groups(entry, lambda phrase: bool(occurrences(english, phrase_words(phrase))))
        passage = f"{book} {chapter}:{verse}"
        for k, (start, title) in enumerate(outline):
            end = outline[k + 1][0] - 1 if k + 1 < len(outline) else counts[chapter]
            ref = f"{book} {chapter}:{start}" + (f"-{end}" if end > start else "")
            add(chapter, {"id": f"{home}/a/{book}.{chapter}.outline.{start}", "motivation": "describing",
                          "category": ["gilyon:note/introduction"],
                          "target": {"text": "heb", "selector": {"type": "Passage", "ref": ref},
                                     "anchoring": {"status": "authored"}}}, title)
            stats["outline"] += 1
        if remarks:
            add(0, {"id": f"{home}/a/{book}.remarks", "motivation": "commenting",
                    "category": ["gilyon:note/introduction"],
                    "target": {"text": "heb", "selector": {"type": "Passage", "ref": book},
                               "anchoring": {"status": "authored"}}}, remarks)
        after = 0
        order = {t["id"]: i for i, t in enumerate(hebrew[chapter, verse])}
        by_id = {t["id"]: t for t in hebrew[chapter, verse]}
        kjv = strongs_tokens(tagged[chapter, verse]) if (chapter, verse) in tagged else []
        for n, g in enumerate(found, 1):
            refs = references(g["refs"], book, chapter, bad_refs)
            category = ["gilyon:crossref/see-also"] if refs else []
            if any(m.lower().startswith(("heb", "chal", "gr")) for m in g["margin"]):
                category.append("gilyon:note/literal")
            if any(m.lower().startswith(("or", "that is")) for m in g["margin"]):
                category.append("gilyon:note/alternative")
            if g["comment"]:
                category.append("gilyon:note/study")
            target = {"text": "heb", "selector": {"type": "Passage", "ref": passage}}
            needle = phrase_words(g["quote"])
            hits = occurrences(english, needle)
            if not g["quote"]:
                target["anchoring"] = {"status": "authored"}       # references on the verse as a whole
                stats["verse"] += 1
            else:
                detail, tokens = None, []
                if not hits:
                    detail = "NOT_IN_TEXT"
                else:
                    at = next((h for h in hits if h >= after), hits[0])
                    after = at + len(needle)
                    ids = ["o" + key for key in align.hebrew(chapter, verse, range(at, at + len(needle)))]
                    tokens = [by_id[i] for i in ids if i in by_id and re.search("[א-ת]", by_id[i]["text"])]
                    if not tokens:
                        detail = "NOT_ALIGNED"
                if detail:
                    target["anchoring"] = {"status": "unresolved", "detail": detail}
                    stats["unresolved"] += 1
                else:
                    tier, detail = "medium", ("REPEATED" if len(hits) > 1 else None)
                    if kjv:
                        seq = [w for w, _ in kjv]
                        spots = occurrences(seq, needle)
                        if spots:
                            spot = spots[min(hits.index(at), len(spots) - 1)] if len(spots) == len(hits) else spots[0]
                            wanted = set().union(*(s for _, s in kjv[spot:spot + len(needle)]))
                            got = {int(re.sub(r"\D", "", align.lexeme[t["id"]])) for t in tokens}
                            if wanted and got == wanted and len(hits) == 1:
                                tier = "high"
                            elif wanted and not (got & wanted):
                                tier, detail = "low", "STRONGS_DIFFER"
                            elif wanted and got != wanted and not detail:
                                detail = "STRONGS_PARTLY"
                    anchoring = {"status": "derived", "method": METHOD, "tier": tier}
                    if detail:
                        anchoring["detail"] = detail
                    target = {"text": "heb", "selector": selector(tokens, order, passage), "anchoring": anchoring,
                              "fallback": {"type": "Passage", "ref": passage}}
                    stats[tier] += 1
                why[detail] = why.get(detail, 0) + 1
            ann = {"id": f"{home}/a/{book}.{chapter}.{verse}.{n}",
                   "motivation": "linking" if refs else "commenting", "category": category, "target": target}
            if refs:
                ann["links"] = links(refs)
            if g["quote"]:
                ann["source"] = {"quote": g["quote"]}
            add(chapter, ann, "\n\n".join(g["margin"] + g["comment"]))

    out, files, total = Path(a.out), [], 0
    credit = {"license": LICENSE, "attribution": ATTRIBUTION}
    for chapter in sorted(chapters):
        stem = f"{low}{chapter:03d}"
        place = book if chapter == 0 else f"{book} {chapter}"
        doc_id = f"{home}/{stem}.gilyon.json"
        doc = {"gilyon": "0.1", "conformsTo": 1, "id": doc_id, "bodies": "separate",
               "meta": {"title": f"Treasury of Scripture Knowledge on {place}", "description": description, **credit,
                        "status": "draft",
                        "source": {"title": "Treasury of Scripture Knowledge (CrossWire SWORD module TSK 1.4)",
                                   "url": source_url, "date": "2001-12-15"},
                        "generator": {"name": "tools/convert_tsk.py (bcv-commons/gilyon)", "type": "Software",
                                      "version": "0.1"},
                        "created": a.date + "T00:00:00Z"},
               "texts": texts, "annotations": [ann for ann, _ in chapters[chapter]]}
        bodies_id = f"{home}/eng/{stem}.gilyon-bodies.json"
        worded = [(ann, body) for ann, body in chapters[chapter] if body]
        bodies = {"gilyon": "0.1", "id": bodies_id, "of": doc_id, "meta": {"language": "en", **credit},
                  "entries": [{"annotation": ann["id"], "body": [{"value": body}]} for ann, body in worded]}
        n = len(chapters[chapter])
        total += n
        files.append({"path": f"{stem}.gilyon.json", "id": doc_id, "books": [book], "ref": place,
                      "annotations": n, "sha256": dump(out / f"{stem}.gilyon.json", doc),
                      "bodies": {"en": {"path": f"eng/{stem}.gilyon-bodies.json", "id": bodies_id,
                                        "entries": len(worded),
                                        "sha256": dump(out / "eng" / f"{stem}.gilyon-bodies.json", bodies)}}})
    dump(out / "manifest.json", {
        "gilyon": "0.1", "id": home, "title": {"en": "Treasury of Scripture Knowledge on Joshua"},
        "description": description, **credit, "texts": texts, "created": a.date + "T00:00:00Z",
        "sourceLanguage": "en", "languages": {"en": {"dir": "eng"}}, "files": files})
    print(f"{total} annotations in {len(files)} files: {stats}")
    print("details:", why)
    if bad_refs:
        print(f"{len(bad_refs)} references not understood:", bad_refs[:40], file=sys.stderr)


def phrase_words(phrase):
    return words_of(re.sub(r",?\s*(etc|&c)\.?$", "", phrase.strip()))


if __name__ == "__main__":
    main()
