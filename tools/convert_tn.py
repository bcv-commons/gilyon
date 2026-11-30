#!/usr/bin/env python3
"""Convert one book of unfoldingWord Translation Notes (TSV) to a Gilyon collection.

The notes point at the Hebrew text with a quotation and an occurrence number
(columns Quote and Occurrence). This converter finds the quoted words in a
MACULA Hebrew word table and writes their word identifiers: anchoring method
`quote-occurrence/1` (registries/methods.json).

Output, in the folder --out (spec section 16):

    manifest.json
    jos000.gilyon.json            the introduction to the book
    jos001.gilyon.json ...        one file per chapter: anchors only
    eng/jos001.gilyon-bodies.json the wording of the notes, in English

Usage:
    python3 tools/convert_tn.py tn_JOS.tsv --book JOS --words heb.sqlite \\
        --out collections/eng_tn --source-commit <sha> --source-date 2026-11-13

`--words` is an SQLite file with a table `tokens` (key, book, ch, v, text,
lexeme), one row per MACULA Hebrew word part; it is not part of this
repository. The source file is at
https://git.door43.org/unfoldingWord/en_tn (CC BY-SA 4.0).

What is changed from the source, and stated in the output:
  - Quote and Occurrence are replaced by word identifiers;
  - links between notes ("../01/06.md") are rewritten as Scripture links
    ("bible:JOS.1:6") and repeated as structured `links`;
  - the literal "\\n" of the TSV becomes a line break.
The wording of the notes is otherwise unchanged.
"""
import argparse
import csv
import hashlib
import json
import re
import sqlite3
import sys
import unicodedata
from pathlib import Path

BASE = "https://gilyon.org/collections/"
LICENSE = "CC-BY-SA-4.0"
ATTRIBUTION = ("The original work by unfoldingWord is available from unfoldingword.org/utn. "
               "Converted to Gilyon by the bcv-commons team; changes are listed in the description.")
METHOD = "quote-occurrence/1"
SUPPORT = "rc://*/ta/man/translate/"


def letters(s):
    return "".join(c for c in s if "א" <= c <= "ת")


def pointed(s):
    """Letters and vowel points, without cantillation: what two editions of the text agree on."""
    return "".join(c for c in unicodedata.normalize("NFD", s)
                   if "א" <= c <= "ת" or "ְ" <= c <= "ּ" or c in "ׇׁׂ")


def nfc(s):
    return unicodedata.normalize("NFC", s)


class Words:
    def __init__(self, path, book):
        self.db = sqlite3.connect(path)
        self.book = book

    def verses(self, chapter, first, last):
        """The word parts of the verses, in order. Parts without an identifier of
        their own (the article hidden in a preposition) are left out."""
        rows = self.db.execute(
            "select key, v, text, lexeme from tokens where book=? and ch=? and v between ? and ? order by key",
            (self.book, chapter, first, last))
        return [dict(id="o" + key, verse=v, text=text, lexeme=lexeme)
                for key, v, text, lexeme in rows if re.fullmatch(r"\d{12}", key) and letters(text)]


def find(tokens, parts, start, nth, loose):
    """Index of the nth place at or after `start` where `parts` match consecutive tokens.

    `loose`: a quoted part written without vowels (a ketiv, where the base text
    has the form that is read) matches any token.
    """
    def same(part, token):
        if loose and pointed(part) == letters(part):
            return True
        return pointed(part) == pointed(token["text"])
    hits = [i for i in range(start, len(tokens) - len(parts) + 1)
            if all(same(p, tokens[i + j]) for j, p in enumerate(parts))]
    return hits[nth - 1] if len(hits) >= nth else None


def resolve(tokens, quote, occurrence):
    """-> ([[(token, quoted part), ...] per piece of the quote], tier, detail) or None."""
    for loose in (False, True):
        pieces, start = [], 0
        for k, piece in enumerate(quote.split("&")):          # '&' joins the pieces of a discontinuous quote
            parts = [p for p in re.split("[ ⁠־]", piece) if letters(p)]
            i = find(tokens, parts, start, occurrence if k == 0 else 1, loose)
            if i is None or not parts:
                pieces = None
                break
            pieces.append(list(zip(tokens[i:i + len(parts)], parts)))
            start = i + len(parts)
        if pieces:
            return pieces, ("medium", "KETIV") if loose else ("high", None)
    return None


def selector(pieces, ref):
    def hints(pairs):
        out = {"check": {}, "lexemes": {}}
        for token, part in pairs:
            if pointed(part) == pointed(token["text"]):       # not for a ketiv: the base text has the qere
                out["check"][token["id"]] = nfc(part)
            if token["lexeme"]:
                out["lexemes"][token["id"]] = "hbo:" + token["lexeme"]
        return {k: v for k, v in out.items() if v}

    def one(pairs):
        if len(pairs) > 3:                                    # spec 7.4: Range for more than three words
            return dict(type="Range", ref=ref, first=pairs[0][0]["id"], last=pairs[-1][0]["id"],
                        **hints([pairs[0], pairs[-1]]))
        return dict(type="Words", ref=ref, words=[t["id"] for t, _ in pairs], **hints(pairs))

    if len(pieces) == 1:
        return one(pieces[0])
    if all(len(p) <= 3 for p in pieces):                      # short pieces: one list of words
        pairs = [pair for p in pieces for pair in p]
        return dict(type="Words", ref=ref, words=[t["id"] for t, _ in pairs], **hints(pairs))
    return dict(type="Composite", items=[one(p) for p in pieces])


LINK = re.compile(r"\[([^\]]*)\]\((?:\.\./\.\./([0-9a-z]{3})|\.\.)/(\d+|front)/(\d+|intro)\.md\)")
RANGE = re.compile(r"(\d+):(\d+)[–-](?:(\d+):)?(\d+)$")


def wording(note, book):
    """-> (Markdown, [Scripture references linked from it])"""
    refs = []

    def link(m):
        label, other, chapter, verse = m.groups()
        b = (other or book).upper()
        if chapter == "front":
            ref = b
        elif verse == "intro":
            ref = f"{b} {int(chapter)}"
        else:
            ref = f"{b} {int(chapter)}:{int(verse)}"
            r = RANGE.search(label)                           # the label may name a range, the address only its start
            if r and (int(r[1]), int(r[2])) == (int(chapter), int(verse)):
                ref += f"-{int(r[3])}:{int(r[4])}" if r[3] and r[3] != r[1] else f"-{int(r[4])}"
        if ref not in refs:
            refs.append(ref)
        return f"[{label}](bible:{ref.replace(' ', '.')})"

    return LINK.sub(link, note.replace("\\n", "\n")), refs


def dump(path, obj):
    data = (json.dumps(obj, ensure_ascii=False, indent=1) + "\n").encode("utf-8")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return hashlib.sha256(data).hexdigest()


def main():
    ap = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    ap.add_argument("tsv")
    ap.add_argument("--book", required=True)
    ap.add_argument("--words", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--name", default="eng_tn")
    ap.add_argument("--source-commit", required=True)
    ap.add_argument("--source-date", required=True)
    ap.add_argument("--date", default="2026-11-30")
    ap.add_argument("--edition", default="WLCM")
    ap.add_argument("--release", default="26.04.13")
    ap.add_argument("--revision", default="47db250bd55d0d8577f2a94fba114ef16c35b23c")
    a = ap.parse_args()

    book, low = a.book, a.book.lower()
    home = BASE + a.name
    words = Words(a.words, book)
    rows = list(csv.reader(open(a.tsv, encoding="utf-8"), delimiter="\t", quoting=csv.QUOTE_NONE))[1:]
    texts = {"heb": {"role": "base", "edition": a.edition, "release": a.release, "revision": a.revision},
             "ref": {"role": "reference", "versification": "eng"}}
    source_url = f"https://git.door43.org/unfoldingWord/en_tn/src/commit/{a.source_commit}/{Path(a.tsv).name}"
    description = (
        f"The notes on {book} of the unfoldingWord Translation Notes (English), converted to Gilyon. "
        "Changes from the original: each note's Hebrew quotation and occurrence number are replaced by the "
        "identifiers of the quoted words in the MACULA Hebrew text, found by software and not reviewed "
        f"(method {METHOD}); links between notes are rewritten as Scripture links (bible:) and repeated as "
        "structured links; the wording of the notes is otherwise unchanged, in Markdown. "
        "`source.noteId` is the ID column of the original. The notes quote the unfoldingWord Literal Text "
        "in bold. Source: " + source_url)

    chapters, stats = {}, {"high": 0, "medium": 0, "passage": 0, "unresolved": 0}
    for ref, note_id, _tags, support, quote, occurrence, note in rows:
        m = re.fullmatch(r"(front|\d+):(intro|\d+)(?:-(\d+))?", ref)
        if not m:
            sys.exit(f"unexpected reference {ref!r}")
        chapter = 0 if m[1] == "front" else int(m[1])
        category = ["gilyon:note/introduction" if m[2] == "intro" else "gilyon:note/translation"]
        if support.startswith(SUPPORT):
            category.append("uw:" + support[len(SUPPORT):])
        if m[2] == "intro":
            passage = book if chapter == 0 else f"{book} {chapter}"
            target = {"text": "heb", "selector": {"type": "Passage", "ref": passage},
                      "anchoring": {"status": "authored"}}
            stats["passage"] += 1
        else:
            first, last = int(m[2]), int(m[3] or m[2])
            passage = f"{book} {chapter}:{first}" + (f"-{last}" if last != first else "")
            found = resolve(words.verses(chapter, first, last), quote, int(occurrence)) if quote else None
            if found:
                pieces, (tier, detail) = found
                anchoring = {"status": "derived", "method": METHOD, "tier": tier}
                if detail:
                    anchoring["detail"] = detail
                target = {"text": "heb", "selector": selector(pieces, passage), "anchoring": anchoring,
                          "fallback": {"type": "Passage", "ref": passage}}
                stats[tier] += 1
            else:
                target = {"text": "heb", "selector": {"type": "Passage", "ref": passage},
                          "anchoring": {"status": "unresolved"}}
                stats["unresolved"] += 1
                print(f"not resolved: {ref} {note_id}", file=sys.stderr)
        text, refs = wording(note, book)
        ann = {"id": f"{home}/a/{book}.{note_id}", "motivation": "commenting", "category": category,
               "target": target}
        if refs:
            ann["links"] = [{"rel": "crossReference",
                             "target": {"text": "ref", "selector": {"type": "Passage", "ref": r}}} for r in refs]
        ann["source"] = {"noteId": note_id}
        chapters.setdefault(chapter, []).append((ann, text))

    out, files, total = Path(a.out), [], 0
    credit = {"license": LICENSE, "attribution": ATTRIBUTION}
    for chapter in sorted(chapters):
        stem = f"{low}{chapter:03d}"
        place = book if chapter == 0 else f"{book} {chapter}"
        doc_id = f"{home}/{stem}.gilyon.json"
        doc = {"gilyon": "0.1", "conformsTo": 1, "id": doc_id, "bodies": "separate",
               "meta": {"title": f"Translation Notes on {place}", "description": description, **credit,
                        "status": "draft",
                        "source": {"title": "unfoldingWord Translation Notes", "url": source_url,
                                   "date": a.source_date},
                        "generator": {"name": "tools/convert_tn.py (bcv-commons/gilyon)", "type": "Software",
                                      "version": "0.1"},
                        "created": a.date + "T00:00:00Z"},
               "texts": texts, "annotations": [ann for ann, _ in chapters[chapter]]}
        bodies_id = f"{home}/eng/{stem}.gilyon-bodies.json"
        bodies = {"gilyon": "0.1", "id": bodies_id, "of": doc_id, "meta": {"language": "en", **credit},
                  "entries": [{"annotation": ann["id"], "body": [{"value": text, "format": "text/markdown"}]}
                              for ann, text in chapters[chapter]]}
        n = len(chapters[chapter])
        total += n
        files.append({"path": f"{stem}.gilyon.json", "id": doc_id, "books": [book], "ref": place,
                      "annotations": n, "sha256": dump(out / f"{stem}.gilyon.json", doc),
                      "bodies": {"en": {"path": f"eng/{stem}.gilyon-bodies.json", "id": bodies_id, "entries": n,
                                        "sha256": dump(out / "eng" / f"{stem}.gilyon-bodies.json", bodies)}}})
    dump(out / "manifest.json", {
        "gilyon": "0.1", "id": home, "title": {"en": "Translation Notes on Joshua"},
        "description": description, **credit, "texts": texts, "created": a.date + "T00:00:00Z",
        "sourceLanguage": "en", "languages": {"en": {"dir": "eng"}}, "files": files})
    print(f"{total} annotations in {len(files)} files: {stats}")


if __name__ == "__main__":
    main()
