#!/usr/bin/env python3
"""The words of a pinned base text: which identifiers exist, and their surface form.

A word identifier has meaning only in the release a document pins (spec §5.2).
This module fetches the artefact that registries/base-texts.json names for a
release, checks its SHA-256, and gives the words as a table. `validate.py
--words` and `build_catalogue.py discover` use it.

    table = words("WLCM", "26.04.13")        {"o010010010011": "בְּ", ...}

The artefacts are large (84 MB for Hebrew, 20 MB for Greek). Only a small
extract (identifier, surface form) is kept, in --cache, default .cache/words.

Usage:  python3 tools/base_text.py [--cache DIR] [EDITION ...]     fetch ahead of time
"""
import argparse
import csv
import hashlib
import json
import os
import sys
import tempfile
import unicodedata
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / ".cache" / "words"
EDITIONS = {e["edition"]: e for e in json.loads(
    (ROOT / "registries" / "base-texts.json").read_text(encoding="utf-8"))["entries"]}


class NoTable(Exception):
    """The words of this release cannot be had."""


def artefact(edition, release):
    """The registry's record of a release: {release, revisions, url, sha256}, or None."""
    return next((a for a in EDITIONS.get(edition, {}).get("artefacts", []) if a["release"] == release), None)


def bare(s):
    """A surface form without cantillation, as spec §7.3 compares them."""
    s = unicodedata.normalize("NFD", s)
    return unicodedata.normalize("NFC", "".join(c for c in s if not 0x591 <= ord(c) <= 0x5AF))


def extract(art, dest):
    """Fetch the artefact, check it, and write `identifier TAB surface` lines to dest."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        raw, digest = Path(tmp) / "artefact", hashlib.sha256()
        for attempt in (1, 2, 3):
            try:
                digest = hashlib.sha256()
                req = urllib.request.Request(art["url"], headers={"User-Agent": "gilyon-validator"})
                with urllib.request.urlopen(req, timeout=60) as r, open(raw, "wb") as f:   # noqa: S310
                    while chunk := r.read(1 << 20):
                        digest.update(chunk)
                        f.write(chunk)
                break
            except OSError as exc:
                if attempt == 3:
                    raise NoTable(f"{art['url']}: {exc}") from exc
        if digest.hexdigest() != art["sha256"]:
            raise NoTable(f"{art['url']}: SHA-256 is not the one in registries/base-texts.json")
        small = Path(tmp) / "words"
        write_extract(raw, small)
        os.replace(small, dest)


def write_extract(raw, small):
    with open(raw, encoding="utf-8", newline="") as f, open(small, "w", encoding="utf-8") as out:
        rows = csv.reader(f, delimiter="\t", quoting=csv.QUOTE_NONE)
        head = next(rows)
        i, t = head.index("xml:id"), head.index("text")
        for row in rows:
            out.write(f"{row[i]}\t{unicodedata.normalize('NFC', row[t])}\n")


_TABLES = {}


def words(edition, release, cache=CACHE, offline=False):
    """{identifier: surface form} of a release. Raises NoTable."""
    key = (edition, release)
    if key not in _TABLES:
        art = artefact(edition, release)
        if art is None:
            raise NoTable(f"no artefact is registered for {edition} {release}")
        f = Path(cache) / f"{edition}-{release}-{art['sha256'][:12]}.tsv"
        if not f.is_file():
            if offline:
                raise NoTable(f"the words of {edition} {release} are not in the cache")
            print(f"fetching the words of {edition} {release} ...", file=sys.stderr, flush=True)
            extract(art, f)
        with open(f, encoding="utf-8") as lines:
            _TABLES[key] = dict(ln.rstrip("\n").split("\t", 1) for ln in lines)
    return _TABLES[key]


def main():
    ap = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    ap.add_argument("--cache", default=str(CACHE))
    ap.add_argument("editions", nargs="*", help="default: the default base texts")
    a = ap.parse_args()
    for name in a.editions or [n for n, e in EDITIONS.items() if e["default"]]:
        for art in EDITIONS[name].get("artefacts", []):
            print(f"{name} {art['release']}: {len(words(name, art['release'], a.cache))} words")


if __name__ == "__main__":
    main()
