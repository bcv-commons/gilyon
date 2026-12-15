#!/usr/bin/env python3
"""Make the index the ACAI adapter needs: which entities each chapter has.

ACAI (github.com/BibleAquifer/ACAI) has one file per entity and none per
passage, so a reader of one chapter cannot tell which of some 5,000 files to
fetch. The index answers that: ACAI's identifiers and chapter numbers, nothing
else. The adapter (adapters/js/acai.mjs) reads the records themselves from ACAI.

Usage:
    git clone --depth 1 https://github.com/BibleAquifer/ACAI
    python3 tools/build_acai_index.py ACAI --revision <commit>

Output: adapters/acai-index.json. Make it again when ACAI publishes a release.
"""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FOLDERS = ("people", "places", "groups", "deities", "fauna", "flora", "realia")      # not the key terms
FIELDS = ("explicit_instances", "pronominal_referents", "subject_referents", "speeches")


def main():
    ap = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    ap.add_argument("source", help="folder of the ACAI repository")
    ap.add_argument("--revision", required=True, help="the commit it is at")
    ap.add_argument("--out", default=str(ROOT / "adapters" / "acai-index.json"))
    a = ap.parse_args()
    numbers = json.loads((ROOT / "registries" / "base-texts.json").read_text(encoding="utf-8"))["bookNumbers"]
    book_of = {n: b for b, n in numbers.items()}
    books = {b: {} for b in numbers}
    for folder in FOLDERS:
        for path in sorted((Path(a.source) / folder / "json").glob("*.json")):
            rec = json.loads(path.read_text(encoding="utf-8"))
            if rec["id"] != rec["primary_id"]:
                continue
            if rec["id"].partition(":")[2] != path.stem:
                raise SystemExit(f"{path}: the file is not named by the identifier {rec['id']}")
            for field in FIELDS:
                for instances in (rec.get(field) or {}).values():
                    for x in instances:
                        words = x["words"] if field == "speeches" else x
                        if words:
                            first = min(words)
                            books[book_of[first[1:3]]].setdefault(rec["id"], set()).add(int(first[3:6]))
    lines = [f' "{b}": {{\n' + ",\n".join(
        f"  {json.dumps(i, ensure_ascii=False)}: {json.dumps(sorted(c), separators=(',', ':'))}" for i, c in sorted(e.items())) + "\n }"
        for b, e in books.items()]
    head = {"title": "Which ACAI entities each chapter of the Bible has",
            "description": "Identifiers and chapter numbers only, for adapters/js/acai.mjs. Chapters in the numbering of the base text. "
                           "Made by tools/build_acai_index.py.",
            "source": "https://github.com/BibleAquifer/ACAI", "revision": a.revision, "license": "CC-BY-SA-4.0",
            "attribution": "ACAI Biblical Entity Data, copyright 2025 Mission Mutual, CC BY-SA 4.0"}
    text = json.dumps(head, ensure_ascii=False, indent=1)[:-2] + ',\n "books": {\n' + ",\n".join(lines) + "\n}}\n"
    json.loads(text)
    Path(a.out).write_text(text, encoding="utf-8")
    print(f"{sum(len(e) for e in books.values())} entities in {sum(bool(e) for e in books.values())} books, "
          f"{len(text.encode()) // 1000} kB")


if __name__ == "__main__":
    main()
