#!/usr/bin/env python3
"""Convert the ACAI entity data for one Old Testament book to a Gilyon collection.

ACAI names the people, places, groups and other entities of the Bible and
says, by MACULA word identifier, where each one is named, referred to by a
pronoun, the subject of a verb, or speaking. The identifiers are the ones
Gilyon uses, so nothing is derived here: each instance becomes one
annotation that points at the same words.

Output, in the folder --out (spec section 16):

    manifest.json
    jos001.gilyon.json ...        one file per chapter

There are no body documents: an entity is named by its ACAI identifier in
`links`, with its English label.

Usage:
    python3 tools/convert_acai.py import/acai/ACAI-main --book JOS \\
        --words heb.sqlite --out collections/acai --source-commit <sha> --source-date 2026-12-08

The source is https://github.com/BibleAquifer/ACAI (CC BY-SA 4.0). `--words`
is an SQLite file with a table `tokens` (key, book, ch, v, text, lexeme), one
row per MACULA Hebrew word part; it is not part of this repository.

What is taken, and what is not:
  - the records of people, places, groups, deities, fauna, flora and realia;
    not the key terms, which the source says rest on data used by permission;
  - of each entity only its primary record, which holds the instances of all
    its names;
  - the instances (`explicit_instances`, `pronominal_referents`,
    `subject_referents`, `speeches`); not the descriptions, relations between
    entities, coordinates or translated labels, for which Gilyon 0.1 has no
    place (docs/open-issues.md).
"""
import argparse
import hashlib
import json
import re
import sqlite3
import sys
import unicodedata
from pathlib import Path
from urllib.parse import quote

BASE = "https://gilyon.org/collections/"
LICENSE = "CC-BY-SA-4.0"
ATTRIBUTION = ("ACAI Biblical Entity Data, copyright 2025 Mission Mutual, CC BY-SA 4.0, "
               "github.com/BibleAquifer/ACAI. Converted to Gilyon by the bcv-commons team; changes are listed "
               "in the description.")
BOOKS = ("GEN EXO LEV NUM DEU JOS JDG RUT 1SA 2SA 1KI 2KI 1CH 2CH EZR NEH EST JOB PSA PRO ECC SNG ISA JER LAM "
         "EZK DAN HOS JOL AMO OBA JON MIC NAM HAB ZEP HAG ZEC MAL").split()
TYPES = {"people": "gilyon:entity/person", "places": "gilyon:entity/place", "groups": "gilyon:entity/group",
         "deities": "acai:deity", "fauna": "acai:fauna", "flora": "acai:flora", "realia": "acai:realia"}
FIELDS = {"explicit_instances": "e", "pronominal_referents": "p", "subject_referents": "s"}


def dump(path, obj):
    data = (json.dumps(obj, ensure_ascii=False, indent=1) + "\n").encode("utf-8")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return hashlib.sha256(data).hexdigest()


def main():
    ap = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    ap.add_argument("source", help="folder of the ACAI repository")
    ap.add_argument("--book", required=True)
    ap.add_argument("--words", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--name", default="acai")
    ap.add_argument("--source-commit", required=True)
    ap.add_argument("--source-date", required=True)
    ap.add_argument("--date", default="2026-12-09")
    ap.add_argument("--edition", default="WLCM")
    ap.add_argument("--release", default="26.04.13")
    ap.add_argument("--revision", default="47db250bd55d0d8577f2a94fba114ef16c35b23c")
    a = ap.parse_args()

    book, low, home = a.book, a.book.lower(), BASE + a.name
    prefix = f"o{BOOKS.index(book) + 1:02d}"
    tokens, order = {}, {}
    for key, ch, v, text, lexeme in sqlite3.connect(a.words).execute(
            "select key, ch, v, text, lexeme from tokens where book=? order by key", (book,)):
        if re.fullmatch(r"\d{12}", key) and re.search("[א-ת]", text):
            order["o" + key] = len(order)                     # position among the words, marks left out
            tokens["o" + key] = dict(id="o" + key, ch=ch, v=v, text=unicodedata.normalize("NFC", text),
                                     lexeme=lexeme)

    def ref(ts):
        (c1, v1), (c2, v2) = (ts[0]["ch"], ts[0]["v"]), (ts[-1]["ch"], ts[-1]["v"])
        if (c1, v1) == (c2, v2):
            return f"{book} {c1}:{v1}"
        return f"{book} {c1}:{v1}-{v2}" if c1 == c2 else f"{book} {c1}:{v1}-{c2}:{v2}"

    def hints(ts):
        return {"check": {t["id"]: t["text"] for t in ts},
                "lexemes": {t["id"]: "hbo:" + t["lexeme"] for t in ts if t["lexeme"]}}

    def one(ts):
        if len(ts) > 3:                                       # spec 7.4: a Range for more than three words
            return dict(type="Range", ref=ref(ts), first=ts[0]["id"], last=ts[-1]["id"], **hints([ts[0], ts[-1]]))
        return dict(type="Words", ref=ref(ts), words=[t["id"] for t in ts], **hints(ts))

    def selector(ts):
        runs = [[ts[0]]]                                      # stretches of neighbouring words
        for t in ts[1:]:
            if order[t["id"]] == order[runs[-1][-1]["id"]] + 1:
                runs[-1].append(t)
            else:
                runs.append([t])
        if len(runs) == 1:
            return one(ts)
        if len(ts) <= 3:
            return dict(type="Words", ref=ref(ts), words=[t["id"] for t in ts], **hints(ts))
        return dict(type="Composite", items=[one(r) for r in runs])

    texts = {"heb": {"role": "base", "edition": a.edition, "release": a.release, "revision": a.revision}}
    source_url = f"https://github.com/BibleAquifer/ACAI/tree/{a.source_commit}"
    description = (
        f"The people, places, groups, deities, animals, plants and objects of {book} as the ACAI Biblical Entity "
        "Data identifies them, converted to Gilyon. Each annotation is one instance in the source and points at "
        "the same Hebrew words, by the same MACULA identifiers; nothing was derived. `source.field` names the "
        "list of the ACAI record the instance comes from: `explicit_instances` (the entity is named), "
        "`pronominal_referents` (a pronoun refers to it), `subject_referents` (it is the subject of this verb) or "
        "`speeches` (it speaks these words). The entity is in `links`, by its ACAI identifier, with its English "
        "label. Changes from the original: only the primary record of each entity is used; the key terms are "
        "left out; descriptions, relations between entities, coordinates and labels in other languages are not "
        "included; a word identifier that the pinned Hebrew text does not have is left out, and its instance is "
        "then anchored to the verse. Source: " + source_url)

    chapters, stats, unknown, entities = {}, {}, [], set()
    for folder, category in TYPES.items():
        for path in sorted((Path(a.source) / folder / "json").glob("*.json")):
            rec = json.loads(path.read_text(encoding="utf-8"))
            if rec["id"] != rec["primary_id"]:
                continue
            label = rec.get("localizations", {}).get("eng", {}).get("preferred_label")
            kind, _, name = rec["id"].partition(":")
            instances = [(field, code, inst, None) for field, code in FIELDS.items()
                         for inst in (rec.get(field) or {}).get("wlc", [])]
            instances += [("speeches", "q", sp["words"], sp.get("quote_type"))
                          for sp in (rec.get("speeches") or {}).get("wlc", [])]
            for field, code, ids, quote_type in instances:
                if not ids or not ids[0].startswith(prefix):
                    continue
                ts = sorted((tokens[i] for i in ids if i in tokens), key=lambda t: order[t["id"]])
                missing = [i for i in ids if i not in tokens]
                link = {"rel": "speaker" if code == "q" else "denotes", "entity": "acai:" + rec["id"]}
                if label:
                    link["label"] = {"en": label}
                if code == "q":
                    motivation, cats = "classifying", ["gilyon:discourse/quotation"]
                else:
                    motivation, cats = "identifying", [category]
                if missing and not (code == "q" and ts):
                    unknown.append((rec["id"], field, missing))
                if ts and not (missing and code != "q"):
                    target = {"text": "heb", "selector": selector(ts), "anchoring": {"status": "authored"}}
                    chapter, first = ts[0]["ch"], ts[0]["id"]
                else:                                         # a word the pinned text does not have
                    c, v = int(ids[0][3:6]), int(ids[0][6:9])
                    target = {"text": "heb", "selector": {"type": "Passage", "ref": f"{book} {c}:{v}"},
                              "anchoring": {"status": "unresolved", "detail": "UNKNOWN_WORD"}}
                    chapter, first = c, ids[0]
                ann = {"id": f"{home}/a/{kind}.{quote(name, safe='')}.{code}.{first}", "motivation": motivation,
                       "category": cats, "target": target, "links": [link], "source": {"field": field}}
                if quote_type:
                    ann["source"]["quoteType"] = quote_type
                chapters.setdefault(chapter, []).append((first, ann))
                stats[folder, field] = stats.get((folder, field), 0) + 1
                entities.add(rec["id"])

    out, files, total = Path(a.out), [], 0
    credit = {"license": LICENSE, "attribution": ATTRIBUTION}
    for chapter in sorted(chapters):
        stem, place = f"{low}{chapter:03d}", f"{book} {chapter}"
        doc_id = f"{home}/{stem}.gilyon.json"
        anns = [ann for _, ann in sorted(chapters[chapter], key=lambda x: (x[0], x[1]["id"]))]
        if len({x["id"] for x in anns}) != len(anns):
            sys.exit(f"{place}: two annotations with one identifier")
        doc = {"gilyon": "0.1", "conformsTo": 1, "id": doc_id, "bodies": "separate",
               "meta": {"title": f"ACAI entities in {place}", "description": description, **credit,
                        "status": "draft",
                        "source": {"title": "ACAI Biblical Entity Data", "url": source_url, "date": a.source_date},
                        "generator": {"name": "tools/convert_acai.py (bcv-commons/gilyon)", "type": "Software",
                                      "version": "0.1"},
                        "created": a.date + "T00:00:00Z"},
               "texts": texts, "annotations": anns}
        total += len(anns)
        files.append({"path": f"{stem}.gilyon.json", "id": doc_id, "books": [book], "ref": place,
                      "annotations": len(anns), "sha256": dump(out / f"{stem}.gilyon.json", doc)})
    dump(out / "manifest.json", {
        "gilyon": "0.1", "id": home, "title": {"en": "ACAI: people, places and other entities in Joshua"},
        "description": description, **credit, "texts": texts, "created": a.date + "T00:00:00Z", "files": files})
    print(f"{total} annotations of {len(entities)} entities in {len(files)} files")
    for (folder, field), n in sorted(stats.items()):
        print(f"  {folder:8} {field:22} {n}")
    for row in unknown:
        print("word not in the pinned text:", *row, file=sys.stderr)


if __name__ == "__main__":
    main()
