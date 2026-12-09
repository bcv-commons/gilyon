#!/usr/bin/env python3
"""Convert one Old Testament book of the Berean Annotated Bible to a Gilyon collection.

The Berean Annotated Bible is the text of the Berean Standard Bible with
short annotations written into it: `(…)` an emphasis or the meaning of a
name, `{…}` the Hebrew word, `[…]` another manuscript reading, `\\…/` a
literal rendering, `<…>` a measurement or a cross reference. This converter
takes the annotations out of the text, finds the word each one follows, and
follows that word through a word alignment to the Hebrew words it renders:
anchoring method `aligned-word/1` (registries/methods.json). No text of the
translation and no position in it is written to the output.

Output, in the folder --out (spec section 16):

    manifest.json
    jos001.gilyon.json ...        one file per chapter: anchors, references
    eng/jos001.gilyon-bodies.json the wording of the annotations

Usage:
    python3 tools/convert_bab.py import/bab/bab.txt --book JOS --book-name Joshua \\
        --align import/bab/align --words heb.sqlite --out collections/eng_bab \\
        --alignment-revision <sha> --source-date 2026-12-09

Inputs, none of which is in this repository:
  the source   bab.txt from https://annotatedbible.com (dedicated to the public domain)
  --align      a folder with
               BSB/<BOOK>_<chapter>.json   the chapters of the Berean Standard Bible as
                                           bible.helloao.org serves them
               _fingerprints.txt           of bcv-commons/part-alignments, edition eng_BSB
               manual_<BOOK>_<fp8>.json and .meta.json
                                           the layer eng_BSB+manual+bsb-tables of
                                           bcv-commons/full-alignments-manual: the publisher's own
                                           interlinear tables, made by people (CC0)
               compact_<BOOK>_keys.json, compact_<BOOK>_fn_keys.json
                                           the word index those files count by (from
                                           bcv-commons/compact-alignments, _index/)
               <BOOK>_<fp8>.json, <BOOK>_parts.json
                                           bcv-commons/part-alignments, edition eng_BSB: a machine
                                           alignment (CC BY 4.0), used where the tables link nothing
  --words      an SQLite file with a table `tokens` (key, book, ch, v, text, lexeme), one row per
               MACULA Hebrew word part

What is changed from the source, and stated in the output:
  - the annotations are taken out of the Bible text and anchored to Hebrew words;
  - a `<…>` that holds Scripture references becomes structured links, without wording;
  - the mark for a plural "you" (⁺) is left out: the Hebrew word says as much.
The wording of the annotations is otherwise unchanged.
"""
import argparse
import hashlib
import json
import re
import sqlite3
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "examples/code/python/verse_text"))
from bcv_tokenize import tokenize                       # noqa: E402
from helloao_to_usj import merge_book_usj               # noqa: E402
from verse_text import extract_usj                      # noqa: E402

BASE = "https://gilyon.org/collections/"
LICENSE = "CC-BY-4.0"                                    # the source is public domain; the anchors rest on CC BY data
ATTRIBUTION = ("Berean Annotated Bible (draft), annotatedbible.com, dedicated to the public domain. Anchors found "
               "with the Berean Standard Bible translation tables as converted in bcv-commons/full-alignments-manual, "
               "and with bcv-commons/part-alignments (CC BY 4.0); both build on MACULA Hebrew (Clear Bible, "
               "CC BY 4.0). Converted to Gilyon by the bcv-commons team; changes are listed in the description.")
METHOD = "aligned-word/1"
BOOKS = ("GEN EXO LEV NUM DEU JOS JDG RUT 1SA 2SA 1KI 2KI 1CH 2CH EZR NEH EST JOB PSA PRO ECC SNG ISA JER LAM EZK DAN "
         "HOS JOL AMO OBA JON MIC NAM HAB ZEP HAG ZEC MAL MAT MRK LUK JHN ACT ROM 1CO 2CO GAL EPH PHP COL 1TH 2TH 1TI "
         "2TI TIT PHM HEB JAS 1PE 2PE 1JN 2JN 3JN JUD REV").split()
KINDS = {"(": "()", "{": "{}", "[": "[]", "\\": "\\/", "<": "<>"}
ATOM = re.compile(r"\{[^}]*\}|\[[^\]]*\]|\\[^/\\]*/|<[^>]*>|\(|\)|[^{}\[\]\\<>()]+")


def marks(annotated, plain):
    """-> [(kind, wording, number of words of the verse before the mark)], or None
    when the annotated verse without its marks is not the plain verse.

    A round bracket may be the translation's own. It is one of the source's
    marks when the word after it is not the next word of the plain verse.
    """
    atoms = ATOM.findall(annotated.replace("⁺", ""))

    def walk(k, j, found):
        while k < len(atoms):
            atom = atoms[k]
            if atom == ")":
                k += 1
            elif atom == "(":
                depth, e = 1, k + 1
                while e < len(atoms) and depth:
                    depth += {"(": 1, ")": -1}.get(atoms[e], 0)
                    e += 1
                gloss = (walk, e, j, found + [("()", "".join(atoms[k + 1:e - 1 if not depth else e]).strip(), j)])
                text = (walk, k + 1, j, found)
                first = tokenize(atoms[k + 1])[:1] if k + 1 < len(atoms) and atoms[k + 1][0] not in "{[\\<()" else []
                order = (text, gloss) if first and j < len(plain) and first[0] == plain[j] else (gloss, text)
                for f, *args in order:
                    result = f(*args)
                    if result is not None:
                        return result
                return None
            elif atom[0] in KINDS:
                found = found + [(KINDS[atom[0]], atom[1:-1].strip(), j)]
                k += 1
            else:
                words = tokenize(atom)
                if plain[j:j + len(words)] != words:
                    return None
                j += len(words)
                k += 1
        return found if j == len(plain) else None

    return walk(0, 0, [])


def references(wording):
    """'Mat 19:4, Mrk 10:6' -> ['MAT 19:4', 'MRK 10:6'], or None if it is something else."""
    out = []
    for part in re.split(r";|,| and ", wording):
        m = re.fullmatch(r"([1-3]?[A-Za-z]{2,3}) (\d+)(?::(\d+)(?:[–-](\d+))?)?", part.strip())
        if not m or m[1].upper() not in BOOKS:
            return None
        out.append(f"{m[1].upper()} {int(m[2])}" + (f":{int(m[3])}" if m[3] else "") + (f"-{int(m[4])}" if m[4] else ""))
    return out


def spans(text):
    for piece in text.split(","):
        lo, _, hi = piece.partition("-")
        yield from range(int(lo), int(hi or lo) + 1)


class Alignments:
    def __init__(self, folder, book):
        folder = Path(folder)
        line = next(ln.split() for ln in (folder / "_fingerprints.txt").read_text().splitlines()
                    if ln.startswith(book + " "))
        fp8, prints, n = line[1], {}, 0
        for item in line[3:]:
            if ":" in item:
                n, item = int(item.split(":")[0]) - 1, item.split(":")[1]
            n += 1
            prints[n] = item
        self.text = {}
        for chapter in sorted(prints):
            usj = merge_book_usj(book, [json.loads((folder / "BSB" / f"{book}_{chapter}.json").read_text())])
            verses = {int(v["verse"]): v["text"] for v in extract_usj(usj).get(str(chapter), [])}
            lines = [f"{v}:{' '.join(tokenize(verses[v]))}" for v in sorted(verses) if tokenize(verses[v])]
            if hashlib.sha256("\n".join(lines).encode()).hexdigest()[:5] != prints[chapter]:
                sys.exit(f"{book} {chapter}: the text is not the one the alignments were made on")
            for v, t in verses.items():
                self.text[chapter, v] = t

        def load(name):
            return json.loads((folder / name).read_text())

        # the tables, made by people: content words and function words are counted separately
        self.tables = {}
        content, function = load(f"compact_{book}_keys.json"), load(f"compact_{book}_fn_keys.json")
        main, meta = load(f"manual_{book}_{fp8}.json"), load(f"manual_{book}_{fp8}.meta.json")
        for n, ref in enumerate(content):
            c, v = (int(x) for x in ref.split(" ")[1].split(":"))
            by_position = {}
            for keys, line, kind in ((content[ref], main[n], "content"), (function[ref], meta["fn"][n], "function")):
                for item in (line or "").split():
                    m = re.fullmatch(r"(\d+):([\d,\-]+)", item)   # other items mark words left untranslated
                    if m:
                        for p in spans(m[2]):
                            by_position.setdefault(p, []).extend((kind, k) for k in keys[int(m[1])].split("+"))
            self.tables[c, v] = by_position
        # the machine alignment, by word parts
        self.machine = {}
        parts = load(f"{book}_parts.json")
        for (ref, entry), line in zip(parts.items(), load(f"{book}_{fp8}.json")):
            c, v = (int(x) for x in ref.split(" ")[1].split(":"))
            by_position = {}
            for item in line.split():
                unit, _, where = item.partition(":")
                if where == "_":
                    continue
                kind, token = entry["units"][int(unit)][1], entry["units"][int(unit)][3]
                for p in spans(where):
                    by_position.setdefault(p, []).extend(
                        ("content" if kind == "stem" else "function", k) for k in entry["tokens"][token][0].split("+"))
            self.machine[c, v] = by_position

    def hebrew(self, source, chapter, verse, position):
        """The word parts linked to this word of the translation: the content words, else any."""
        linked = source.get((chapter, verse), {}).get(position, [])
        return sorted({"o" + k for kind, k in linked if kind == "content"} or {"o" + k for _, k in linked})


def dump(path, obj):
    data = (json.dumps(obj, ensure_ascii=False, indent=1) + "\n").encode("utf-8")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return hashlib.sha256(data).hexdigest()


def main():
    ap = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    ap.add_argument("source")
    ap.add_argument("--book", required=True)
    ap.add_argument("--book-name", required=True, help="the book's name in the source, e.g. Joshua")
    ap.add_argument("--align", required=True)
    ap.add_argument("--words", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--name", default="eng_bab")
    ap.add_argument("--alignment-revision", required=True, help="revision of bcv-commons/full-alignments-manual")
    ap.add_argument("--source-date", required=True)
    ap.add_argument("--date", default="2026-12-09")
    ap.add_argument("--edition", default="WLCM")
    ap.add_argument("--release", default="26.04.13")
    ap.add_argument("--revision", default="47db250bd55d0d8577f2a94fba114ef16c35b23c")
    a = ap.parse_args()

    book, low, home = a.book, a.book.lower(), BASE + a.name
    hebrew, order = {}, {}
    for key, text, lexeme in sqlite3.connect(a.words).execute(
            "select key, text, lexeme from tokens where book=? order by key", (book,)):
        if re.fullmatch(r"\d{12}", key) and re.search("[א-ת]", text):
            order["o" + key] = len(order)
            hebrew["o" + key] = dict(id="o" + key, text=unicodedata.normalize("NFC", text), lexeme=lexeme)
    align = Alignments(a.align, book)
    raw = Path(a.source).read_bytes()
    digest = hashlib.sha256(raw).hexdigest()

    texts = {"heb": {"role": "base", "edition": a.edition, "release": a.release, "revision": a.revision},
             "ref": {"role": "reference", "versification": "eng"}}
    source_url = "https://annotatedbible.com/bab.txt"
    description = (
        f"The annotations on {book} of the Berean Annotated Bible, converted to Gilyon. The source is the text of "
        "the Berean Standard Bible with annotations written into it. `source.mark` names the kind of each: `()` an "
        "emphasis or the meaning of a name, `{}` the Hebrew word, `[]` another manuscript reading, `\\/` a literal "
        "rendering, `<>` a measurement or a cross reference. Changes from the original: the annotations are taken "
        "out of the Bible text; each is anchored to the Hebrew words rendered by the word it follows, found by "
        f"software and not reviewed (method {METHOD}: through the publisher's own translation tables as converted "
        f"in bcv-commons/full-alignments-manual, revision {a.alignment_revision[:12]}, and, where they link "
        "nothing, through the machine alignment of bcv-commons/part-alignments); a `<>` that holds Scripture "
        "references is given as structured links, without wording; the mark for a plural \"you\" is left out. An "
        "annotation may be about more words than the one it follows; the anchor covers that one. The wording is "
        f"otherwise unchanged. The source calls itself an early draft; this is the file of {a.source_date} "
        f"(sha256 {digest[:16]}). Source: {source_url}")

    chapters = {}
    stats = dict(high=0, low=0, unresolved=0, links=0)
    why, by_mark, agree = {}, {}, [0, 0]
    for line in raw.decode("utf-8-sig").splitlines():
        m = re.match(re.escape(a.book_name) + r" (\d+):(\d+)\t(.*)", line)
        if not m:
            continue
        chapter, verse, annotated = int(m[1]), int(m[2]), m[3]
        plain = tokenize(align.text[chapter, verse])
        found = marks(annotated, plain) or []
        differs = not found and tokenize(re.sub(r"[(){}\[\]\\/<>⁺]", " ", annotated)) != plain
        if differs:                                           # the two texts differ here: keep the marks, at the verse
            found = [(KINDS[x[0]], x[1:-1].strip(), None) for x in
                     re.findall(r"\{[^}]*\}|\[[^\]]*\]|\\[^/\\]*/|<[^>]*>|\([^()]*\)", annotated)]
        passage = f"{book} {chapter}:{verse}"
        for n, (mark, wording, position) in enumerate(found, 1):
            refs = references(wording) if mark == "<>" else None
            if refs:
                motivation, category = "linking", ["gilyon:crossref/see-also"]
            elif mark == "<>":
                motivation, category = "commenting", ["gilyon:note/background"]
            elif mark == "[]":
                motivation, category = "commenting", ["gilyon:note/textual"]
            elif mark == "()" and not (position and plain[position - 1][:1].isupper()):
                motivation, category = "describing", ["gilyon:note/alternative"]
            else:                                             # the Hebrew word, a literal rendering, a name's meaning
                motivation, category = "describing", ["gilyon:note/literal"]
            detail, ids, tier = None, [], "high"
            if differs:
                detail = "TEXT_DIFFERS"
            elif not position:
                detail = "NO_WORD_BEFORE"
            else:
                ids = [i for i in align.hebrew(align.tables, chapter, verse, position - 1) if i in hebrew]
                other = [i for i in align.hebrew(align.machine, chapter, verse, position - 1) if i in hebrew]
                if ids and other:
                    agree[0] += 1
                    agree[1] += bool(set(ids) & set(other))
                if not ids:                                   # often a word the translators supplied
                    ids, tier = other, "low"
                if not ids:
                    detail = "NOT_ALIGNED"
            if detail:
                target = {"text": "heb", "selector": {"type": "Passage", "ref": passage},
                          "anchoring": {"status": "unresolved", "detail": detail}}
                stats["unresolved"] += 1
            else:
                ts = sorted((hebrew[i] for i in ids), key=lambda t: order[t["id"]])
                neighbours = all(order[y["id"]] == order[x["id"]] + 1 for x, y in zip(ts, ts[1:]))
                pick = [ts[0], ts[-1]] if len(ts) > 3 and neighbours else ts
                hints = {"check": {t["id"]: t["text"] for t in pick},
                         "lexemes": {t["id"]: "hbo:" + t["lexeme"] for t in pick if t["lexeme"]}}
                if len(ts) > 3 and neighbours:
                    sel = dict(type="Range", ref=passage, first=ts[0]["id"], last=ts[-1]["id"], **hints)
                else:
                    sel = dict(type="Words", ref=passage, words=[t["id"] for t in ts], **hints)
                anchoring = {"status": "derived", "method": METHOD, "tier": tier}
                if tier == "low":
                    anchoring["detail"] = detail = "MACHINE_ALIGNMENT"
                target = {"text": "heb", "selector": sel, "anchoring": anchoring,
                          "fallback": {"type": "Passage", "ref": passage}}
                stats[tier] += 1
            why[detail] = why.get(detail, 0) + 1
            by_mark[mark] = by_mark.get(mark, 0) + 1
            ann = {"id": f"{home}/a/{book}.{chapter}.{verse}.{n}", "motivation": motivation, "category": category,
                   "target": target}
            if refs:
                ann["links"] = [{"rel": "crossReference",
                                 "target": {"text": "ref", "selector": {"type": "Passage", "ref": r}}} for r in refs]
                stats["links"] += len(refs)
            ann["source"] = {"mark": mark}
            chapters.setdefault(chapter, []).append((ann, None if refs else wording))

    out, files, total = Path(a.out), [], 0
    credit = {"license": LICENSE, "attribution": ATTRIBUTION}
    for chapter in sorted(chapters):
        stem, place = f"{low}{chapter:03d}", f"{book} {chapter}"
        doc_id = f"{home}/{stem}.gilyon.json"
        doc = {"gilyon": "0.1", "conformsTo": 1, "id": doc_id, "bodies": "separate",
               "meta": {"title": f"Berean Annotated Bible: annotations on {place}", "description": description,
                        **credit, "status": "draft",
                        "source": {"title": "Berean Annotated Bible", "url": source_url, "date": a.source_date},
                        "generator": {"name": "tools/convert_bab.py (bcv-commons/gilyon)", "type": "Software",
                                      "version": "0.1"},
                        "created": a.date + "T00:00:00Z"},
               "texts": texts, "annotations": [ann for ann, _ in chapters[chapter]]}
        bodies_id = f"{home}/eng/{stem}.gilyon-bodies.json"
        worded = [(ann, body) for ann, body in chapters[chapter] if body]
        bodies = {"gilyon": "0.1", "id": bodies_id, "of": doc_id, "meta": {"language": "en", **credit},
                  "entries": [{"annotation": ann["id"], "body": [{"value": body}]} for ann, body in worded]}
        total += len(chapters[chapter])
        files.append({"path": f"{stem}.gilyon.json", "id": doc_id, "books": [book], "ref": place,
                      "annotations": len(chapters[chapter]), "sha256": dump(out / f"{stem}.gilyon.json", doc),
                      "bodies": {"en": {"path": f"eng/{stem}.gilyon-bodies.json", "id": bodies_id,
                                        "entries": len(worded),
                                        "sha256": dump(out / "eng" / f"{stem}.gilyon-bodies.json", bodies)}}})
    dump(out / "manifest.json", {
        "gilyon": "0.1", "id": home, "title": {"en": f"Berean Annotated Bible: annotations on {a.book_name}"},
        "description": description, **credit, "texts": texts, "created": a.date + "T00:00:00Z",
        "sourceLanguage": "en", "languages": {"en": {"dir": "eng"}}, "files": files})
    print(f"{total} annotations in {len(files)} files: {stats}")
    print("by mark:", by_mark, "details:", why)
    print(f"where both alignments link the word, they share a Hebrew word in {agree[1]} of {agree[0]} cases")


if __name__ == "__main__":
    main()
