#!/usr/bin/env python3
"""Build the label table for the bcv-commons adapter: one JSON file per book of the Hebrew Bible.

The adapter (adapters/js/bcv.mjs) converts the bcv-commons datasets to Gilyon where they are read.
Two things cannot be found while a page loads, because they need the whole word table and the ACAI
data: the English label of a speaker or hearer, and the ACAI identifier of an entity. This tool
prepares them, by the same rules as tools/convert_bcv_layers.py, so that the adapter gives the same
links and labels as the converted collections:

    entities     entity code -> ACAI identifier and name (where the words both link agree on one
                 ACAI entity), and the entity's most frequent name or noun in English (MACULA glosses,
                 in this book first, else in the Hebrew Bible)
    characters   the speaker layer's character id -> entity code (where entity-mentions joins it to one)
    quotations   quotation id -> the English of the words that name the speaker (`speaker`), and of the
                 words that name the hearer (`hearer`, with `hearerBasis`: `acai` or `gloss`)

Usage (the sources are the same pinned downloads as for convert_bcv_layers.py; ACAI is a copy of
github.com/BibleAquifer/ACAI; --words is the MACULA Hebrew word table, not part of this repository):

    uv run --with pyarrow tools/build_bcv_labels.py --speakers import/speaker-layer \\
        --addressees import/addressees --mentions import/entity-mentions --acai import/acai/ACAI-main \\
        --words heb.sqlite --out collections/labels_bcv [--books JOS,JDG]
"""
import argparse
import json
import re
import sqlite3
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from convert_bcv_layers import BOOKS, English, Words, parquet, tsv   # noqa: E402

ACAI_TYPES = ("people", "places", "groups", "deities", "fauna", "flora", "realia")
ACAI_FIELDS = ("explicit_instances", "pronominal_referents", "subject_referents")
LICENSE = "CC-BY-SA-4.0"


def acai_words(root, db):
    """word id ('o' + key) -> ACAI identifiers that name it, and ACAI identifier -> English name.
    The same words convert_acai.py puts in `Words` selectors: instances of at most three words, all in
    the pinned text (acai_names() in convert_bcv_layers.py reads only those)."""
    known = {"o" + k for k, t in sqlite3.connect(db).execute("select key, text from tokens")
             if re.fullmatch(r"\d{12}", k) and re.search("[א-ת]", t)}
    word, label = defaultdict(set), {}
    for folder in ACAI_TYPES:
        for path in sorted((Path(root) / folder / "json").glob("*.json")):
            rec = json.loads(path.read_text(encoding="utf-8"))
            if rec["id"] != rec["primary_id"]:
                continue
            e = "acai:" + rec["id"]
            label[e] = rec.get("localizations", {}).get("eng", {}).get("preferred_label")
            for field in ACAI_FIELDS:
                for ids in (rec.get(field) or {}).get("wlc", []):
                    if ids and all(i in known for i in ids) and len(set(ids)) <= 3:
                        for i in ids:
                            word[i].add(e)
    return word, label


def acai_names(word, label, mentions, prefix):
    """entity code -> (ACAI identifier, name), as convert_bcv_layers.acai_names() for one book."""
    votes = defaultdict(Counter)
    for m in mentions:
        if m["key"].startswith(prefix) and "acai" in m["route"]:
            for e in word.get("o" + m["key"], ()):
                votes[m["entity"]][e] += 1
    one = {code: next(iter(c)) for code, c in votes.items() if len(c) == 1}
    back = Counter(one.values())
    return {code: (e, label.get(e)) for code, e in one.items() if back[e] == 1}


def book_table(book, quotations, hearers, mentions, joined, word, label, words_db):
    prefix = f"{BOOKS.index(book) + 1:02d}"
    words = Words(words_db, book)
    names = acai_names(word, label, mentions, prefix)
    english = English(words_db, mentions, prefix)
    glosses = english.entity
    used, characters, table = set(), {}, {}
    for m in mentions:
        if m["key"].startswith(prefix):
            used.add(m["entity"])
    for r in quotations:
        if not r["first"].startswith(prefix):
            continue
        row = {}
        refs = r["speaker_ref"].split()
        said = words.english(refs) if refs else None
        if said:
            row["speaker"] = said
        if r["speaker_id"] in joined:
            characters[r["speaker_id"]] = joined[r["speaker_id"]]
            used.add(joined[r["speaker_id"]])
        if row:
            table[r["id"]] = row
    for r in hearers:
        if r["corpus"] != "hbo" or not r["first"].startswith(prefix) or not r["addressee"]:
            continue
        for code in (r["addressee"], r["speaker"]):
            if code and not code.startswith("lemma:"):
                used.add(code)
        keys = r["addressee_words"].split()
        heard = words.english(keys) if keys and words.these(keys) else None
        if heard and words.pronoun(keys):
            lemma = r["addressee"][len("lemma:"):] if r["addressee"].startswith("lemma:") else None
            heard = (english.lexeme.get(lemma) if lemma else None) or \
                (names[r["addressee"]][1] if r["addressee"] in names else glosses.get(r["addressee"])) or heard
        if heard:
            basis = "acai" if r["addressee"] in names and heard == names[r["addressee"]][1] else "gloss"
            table.setdefault(r["quote"], {}).update(hearer=heard, hearerBasis=basis)
    entities = {}
    for code in sorted(used):
        e = {}
        if code in names:
            e["acai"] = names[code][0]
            if names[code][1]:
                e["name"] = names[code][1]
        if glosses.get(code):
            e["gloss"] = glosses[code]
        if e:
            entities[code] = e
    return {"entities": entities, "characters": dict(sorted(characters.items())),
            "quotations": dict(sorted(table.items()))}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--speakers", required=True, help="folder of hebrew-speaker-layer (quotations.tsv)")
    ap.add_argument("--addressees", required=True, help="folder of addressees (data/quotations.parquet)")
    ap.add_argument("--mentions", required=True, help="folder of entity-mentions (data/*.parquet)")
    ap.add_argument("--acai", required=True, help="folder of the ACAI repository")
    ap.add_argument("--words", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--books", default=",".join(BOOKS))
    ap.add_argument("--speakers-revision", default="15ae891cd061bc7ce7b122b81bbd0509e643aa62")
    ap.add_argument("--addressees-revision", default="66845a6e6e36e14eb7ae0f8dc7895b14df58ce26")
    ap.add_argument("--mentions-revision", default="b020c13c68015aadc92beefedebda764217df2a8")
    ap.add_argument("--acai-commit", default="c505654")
    ap.add_argument("--date", default="2026-12-14")
    a = ap.parse_args()

    quotations = tsv(Path(a.speakers) / "quotations.tsv")
    hearers = parquet(Path(a.addressees) / "data" / "quotations.parquet")
    mentions = [m for m in parquet(Path(a.mentions) / "data" / "mentions.parquet") if m["lang"] == "hbo"]
    joined = defaultdict(set)
    for e in parquet(Path(a.mentions) / "data" / "entities.parquet"):
        for c in e["characters"] or ():
            joined[c].add(e["entity"])
    joined = {c: next(iter(es)) for c, es in joined.items() if len(es) == 1}
    word, label = acai_words(a.acai, a.words)
    hf = "https://huggingface.co/datasets/bcv-commons/"
    head = {
        "license": LICENSE,
        "attribution": (
            "Made by the bcv-commons team (tools/build_bcv_labels.py, bcv-commons/gilyon) from: Hebrew Bible "
            "Speaker Layer, bcv-commons, CC BY 4.0; Addressees and Entity mentions, bcv-commons, CC BY-SA 4.0; "
            "ACAI Biblical Entity Data, copyright 2025 Mission Mutual, CC BY-SA 4.0, github.com/BibleAquifer/ACAI; "
            "MACULA Hebrew (Clear Bible / Biblica), CC BY 4.0."),
        "sources": {
            "hebrew-speaker-layer": f"{hf}hebrew-speaker-layer/tree/{a.speakers_revision}",
            "addressees": f"{hf}addressees/tree/{a.addressees_revision}",
            "entity-mentions": f"{hf}entity-mentions/tree/{a.mentions_revision}",
            "acai": f"https://github.com/BibleAquifer/ACAI/tree/{a.acai_commit}"},
        "created": a.date,
    }
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    for book in a.books.split(","):
        t = book_table(book, quotations, hearers, mentions, joined, word, label, a.words)
        doc = {"labels": "bcv/0.1", "book": book, **head, **t}
        (out / f"{book}.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"{book}: {len(t['entities'])} entities ({sum('acai' in e for e in t['entities'].values())} with ACAI), "
              f"{len(t['characters'])} characters, {len(t['quotations'])} quotations")


if __name__ == "__main__":
    main()
