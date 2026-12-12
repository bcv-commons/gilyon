#!/usr/bin/env python3
"""Make an anchor table: word anchors for the notes of an Aquifer resource.

The Aquifer adapter (adapters/js/aquifer.mjs) converts Aquifer's notes where
they are read and can place them at verses only, since that is all Aquifer
says. This tool prepares what the adapter cannot find while a page loads:
which Hebrew words each note is about. It writes a Gilyon collection
published as **anchors only** (spec 16.2 rule 5), whose annotations have the
identifiers the adapter makes. The adapter joins the two by identifier.

For Aquifer's copy of the unfoldingWord Translation Notes the anchors exist
already: the collection made by tools/convert_tn.py holds them for the same
notes. Aquifer gives a note another identifier, so the notes are matched by
their verse and their English wording.

    python3 tools/build_aquifer_anchors.py --aquifer eng-06.json --revision <commit> \\
        --notes collections/eng_tn --book JOS --out collections/anchors_aquifer_tn

`--aquifer` is <resource>/eng/json/<NN>.content.json of Bible Aquifer at the
commit given. Each anchor records the SHA-256 of the Aquifer wording it was
matched on (`x-anchoredOn`). When Aquifer rewords a note the digest no
longer fits, and the adapter puts the note back at its verse: run this tool
again then.
"""
import argparse
import hashlib
import html
import json
import re
import sys
import unicodedata
from pathlib import Path

HOME = "https://gilyon.org/adapted/aquifer"                # the identifiers the adapter makes
BASE = "https://gilyon.org/collections/"
BOOKS = ("GEN EXO LEV NUM DEU JOS JDG RUT 1SA 2SA 1KI 2KI 1CH 2CH EZR NEH EST JOB PSA PRO ECC SNG ISA JER LAM "
         "EZK DAN HOS JOL AMO OBA JON MIC NAM HAB ZEP HAG ZEC MAL").split()


def dump(path, obj):
    data = (json.dumps(obj, ensure_ascii=False, indent=1) + "\n").encode("utf-8")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return hashlib.sha256(data).hexdigest()


def letters(s):
    return re.sub(r"[^a-z0-9]", "", s.lower())


def verse(index_reference, book):
    """'06001002' -> 'JOS 1:2'; None for an introduction (chapter or verse 000)."""
    c, v = int(index_reference[2:5]), int(index_reference[5:8])
    return f"{book} {c}:{v}" if c and v and "-" not in index_reference else None


def consonants(s):
    return re.sub(r"[^א-ת]", "", unicodedata.normalize("NFD", s))


def quote_agrees(content, selector):
    """Aquifer prints the Hebrew words a note quotes. They must be the anchored words: all of them
    for a list of words, the first and the last for a range. True where Aquifer prints none."""
    m = re.search(r"<span style='direction: rtl;'>(.*?)</span>", content)
    if not m:
        return True
    quote = consonants(html.unescape(m.group(1)))
    if selector["type"] == "Words":
        return quote == consonants("".join(selector["check"].values()))
    parts = [selector] if selector["type"] == "Range" else selector["items"]
    first, last = list(parts[0]["check"].values())[0], list(parts[-1]["check"].values())[-1]
    return quote.startswith(consonants(first)) and quote.endswith(consonants(last))


def first_ref(selector):
    ref = selector.get("ref") or selector["items"][0]["ref"]
    return ref.split("-")[0]


def main():
    ap = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    ap.add_argument("--aquifer", required=True, help="Aquifer's English content file of the book")
    ap.add_argument("--resource", default="UWTranslationNotes")
    ap.add_argument("--revision", required=True, help="commit of the Aquifer repository the file was read at")
    ap.add_argument("--notes", required=True, help="folder of the Gilyon collection that has the anchors")
    ap.add_argument("--notes-name", default="eng_tn")
    ap.add_argument("--book", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--name", default="anchors_aquifer_tn")
    ap.add_argument("--date", default="2026-12-12")
    a = ap.parse_args()

    book, low, home = a.book, a.book.lower(), BASE + a.name
    notes = Path(a.notes)
    manifest = json.loads((notes / "manifest.json").read_text(encoding="utf-8"))
    by_verse, wording = {}, {}
    for entry in manifest["files"]:
        doc = json.loads((notes / entry["path"]).read_text(encoding="utf-8"))
        bodies = json.loads((notes / entry["bodies"]["en"]["path"]).read_text(encoding="utf-8"))
        for e in bodies["entries"]:                           # Markdown: drop link addresses, keep the words
            wording[e["annotation"]] = letters(re.sub(r"\]\([^)]*\)", "", e["body"][0]["value"]))
        for ann in doc["annotations"]:
            if ann["target"]["selector"]["type"] != "Passage":
                by_verse.setdefault(first_ref(ann["target"]["selector"]), []).append(ann)

    items = json.loads(Path(a.aquifer).read_text(encoding="utf-8"))
    number = f"{BOOKS.index(book) + 1:02d}"
    chapters, used, stats = {}, set(), {"verse notes": 0, "matched": 0, "no match": 0, "two matches": 0, "Hebrew quote differs": 0}
    for x in items:
        if not x["index_reference"].startswith(number):
            sys.exit(f"a note of another book: {x['index_reference']}")
        ref = verse(x["index_reference"], book)
        if not ref:
            continue
        stats["verse notes"] += 1
        text = letters(html.unescape(re.sub(r"<[^>]+>", "", x["content"])))
        found = [ann for ann in by_verse.get(ref, [])
                 if ann["id"] not in used and len(wording[ann["id"]]) >= 30 and wording[ann["id"]][:80] in text]
        if len(found) != 1:
            stats["no match" if not found else "two matches"] += 1
            continue
        ann = found[0]
        if not quote_agrees(x["content"], ann["target"]["selector"]):
            stats["Hebrew quote differs"] += 1
            continue
        used.add(ann["id"])
        stats["matched"] += 1
        chapters.setdefault(int(x["index_reference"][2:5]), []).append({
            "id": f"{HOME}/{a.resource}/a/{x['reference_id']}", "motivation": "commenting",
            "category": ann["category"], "target": ann["target"],
            "links": [{"rel": "about", "url": ann["id"]}],
            "source": {"noteId": str(x["reference_id"])},
            "x-anchoredOn": {"sha256": hashlib.sha256(x["content"].encode("utf-8")).hexdigest(), "language": "en"}})

    source_url = f"https://github.com/BibleAquifer/{a.resource}/tree/{a.revision}"
    description = (
        f"Word anchors for the notes on {book} of Bible Aquifer's copy of the unfoldingWord Translation Notes "
        f"({source_url}): for each note, the Hebrew words it is about. It holds anchors only, no wording. It is "
        "made to be joined, by annotation identifier, with the notes as the Aquifer adapter of bcv-commons/gilyon "
        "(adapters/js/aquifer.mjs) converts them where they are read, in any language Aquifer has; the "
        "identifiers are the ones that adapter makes, ending in Aquifer's `reference_id`. The anchors are those "
        f"of the collection {BASE}{a.notes_name} , which holds the same notes from their first source; each "
        "annotation links to its note there (`links`, `about`). A note of Aquifer was matched to a note there "
        "by its verse and the first words of its English wording, and kept only where the Hebrew words Aquifer prints with the note are the anchored words. `x-anchoredOn.sha256` is the SHA-256 of the "
        "Aquifer wording (English, the `content` member as published) the match was made on: an anchor is to be "
        "used only for a note whose wording still has that digest. Notes that were not matched, and the "
        "introductions to the book and its chapters, are not in this table.")
    texts = manifest["texts"]
    credit = {"license": manifest["license"],
              "attribution": manifest["attribution"] + " Matched to Bible Aquifer's notes by the bcv-commons team."}
    out, files, total = Path(a.out), [], 0
    for chapter in sorted(chapters):
        stem, place = f"{low}{chapter:03d}", f"{book} {chapter}"
        doc_id = f"{home}/{stem}.gilyon.json"
        anns = chapters[chapter]
        doc = {"gilyon": "0.1", "conformsTo": 1, "id": doc_id, "bodies": "separate",
               "meta": {"title": f"Word anchors for Aquifer's Translation Notes on {place}", "description": description,
                        **credit, "status": "draft",
                        "source": {"title": "unfoldingWord Translation Notes, as published by Bible Aquifer",
                                   "url": source_url},
                        "generator": {"name": "tools/build_aquifer_anchors.py (bcv-commons/gilyon)",
                                      "type": "Software", "version": "0.1"},
                        "created": a.date + "T00:00:00Z"},
               "texts": texts, "annotations": anns}
        total += len(anns)
        files.append({"path": f"{stem}.gilyon.json", "id": doc_id, "books": [book], "ref": place,
                      "annotations": len(anns), "sha256": dump(out / f"{stem}.gilyon.json", doc)})
    dump(out / "manifest.json", {
        "gilyon": "0.1", "id": home,
        "title": {"en": f"Word anchors for Aquifer's Translation Notes on {book}"},
        "description": description, **credit, "texts": texts, "created": a.date + "T00:00:00Z", "files": files})
    print(f"{total} anchors in {len(files)} files; " + ", ".join(f"{k}: {v}" for k, v in stats.items()))


if __name__ == "__main__":
    main()
