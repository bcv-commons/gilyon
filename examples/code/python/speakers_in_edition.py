#!/usr/bin/env python3
"""Name who speaks to whom in a chapter, in the words of a Bible translation.
No dependencies beyond the Python standard library (and the copy of verse-text beside this file).

The speaker and addressee collections name a speaker or hearer by the Hebrew
words of the text that name them, and by an entity. This example finds the
name in the translation being read,
through its word alignment, so the speaker is called what that translation
calls them (Yosua, Josua, Josué ...):

  1. the words that name the speaker in this speech, as the translation renders them;
  2. for a named person or group: how the translation renders the names of the
     same entity in the chapter (entity mention collection), so that a speaker
     or hearer named only by a pronoun ('to him') is still called by name;
  3. otherwise a label of the collection in the language asked for;
  4. otherwise the commonest rendering of the Hebrew lexeme in the Bibles of the
     translation's language (bcv-commons/lexeme-alignments, `iso=<iso>/top.json`):
     for a hearer that is a common noun, the noun the Addressees dataset names
     ('the men'), else the lexemes of the words that name them;
  5. otherwise the Hebrew word, marked as such. No English is used unless asked for.

Usage:
    python3 speakers_in_edition.py <BOOK> <chapter> [options]
    python3 speakers_in_edition.py JOS 9 --helloao ind_ayt --alignment ind_ayt --iso ind

Options: --helloao, --alignment, --iso, --scheme as in show_in_edition.py
(default: the Berean Standard Bible); --language TAG for labels where the
translation gives no name; --speakers, --addressees, --mentions to read the
collections from other addresses.
"""
import argparse
from collections import Counter

import gilyon
import show_in_edition as edition
from show_in_edition import tokenize_written

COLLECTIONS = "https://gilyon.org/collections/"
GLOSSES = "https://huggingface.co/datasets/bcv-commons/lexeme-alignments/resolve/main/iso={}/top.json"


def lexeme_glosses(iso):
    """Lexeme ('hbo:0376') -> the commonest rendering in the Bibles of this language; empty if there are none."""
    try:
        return {lx: r[0][0] for lx, r in gilyon.get_json(GLOSSES.format(iso))["lexemes"].items() if r}
    except Exception:                                      # no table for this language
        return {}


def gloss(lexemes, glosses):
    """The renderings of these lexemes, joined; None where one has none."""
    out = []
    for lx in lexemes:
        if lx not in glosses:
            return None
        if glosses[lx] not in out:
            out.append(glosses[lx])
    return " ".join(out) or None


def rendered(word_ids, aligned, verses, vmap, book):
    """The translation's words for these Hebrew words, or None where the alignment has none."""
    by_verse = {}
    for w in word_ids:
        where = gilyon.word_place(w)
        positions = aligned.get(where, ([], {}))[1].get(w[1:], [])
        by_verse.setdefault(where, set()).update(positions)
    out = []
    for where, positions in by_verse.items():
        c, v = edition.edition_place(vmap, book, *where)
        if not positions or v not in verses:
            continue
        spans = token_spans(verses[v])
        groups = []                                        # runs of positions at most 3 tokens apart
        for p in sorted(positions):
            if groups and p - groups[-1][1] <= 4:
                groups[-1][1] = p
            else:
                groups.append([p, p])
        for first, last in groups:                         # the text itself, so 'Orang-orang' keeps its hyphen
            if first in spans and last in spans:
                out.append(verses[v][spans[first][0]:spans[last][1]])
    return " ".join(out).strip(" ,.;:“”\"'") or None


def token_spans(text):
    """Token position -> (start, end) in the verse text, for the tokens the alignment counts."""
    spans, pos = {}, 0
    for i, token in enumerate(tokenize_written(text)):
        at = text.find(token, pos)
        if at < 0:
            break
        spans[i], pos = (at, at + len(token)), at + len(token)
    return spans


def label(link, language):
    """The collection's own label in the language asked for. -> (text, basis) or None."""
    labels = link.get("label", {})
    if language and language in labels:
        return labels[language], "label"
    return None


NEW_TESTAMENT = set("MAT MRK LUK JHN ACT ROM 1CO 2CO GAL EPH PHP COL 1TH 2TH 1TI 2TI TIT PHM HEB JAS 1PE 2PE 1JN 2JN 3JN JUD REV".split())


def name(links, rel, mentions, aligned, verses, vmap, book, language, glosses, noun=None):
    """-> (name, where it comes from) for the speaker or hearer of one speech."""
    greek = book in NEW_TESTAMENT
    original = "Greek" if greek else "Hebrew"
    links = [ln for ln in links if ln["rel"] == rel]
    words = next((ln for ln in links if ln.get("target", {}).get("selector", {}).get("type") == "Words"), None)
    entity = next((ln["entity"] for ln in links if ln.get("entity", "").startswith("bcv-entity:")), None)
    named = any(ln.get("x-labelBasis") == "acai" or ln.get("x-named") for ln in links)   # a person or group with a name
    pronoun = words and words.get("x-kind") in ("pronominal", "subject")  # 'to her': not a name
    here = words and not pronoun and rendered(words["target"]["selector"]["words"], aligned, verses, vmap, book)
    if entity in mentions and (named or not here):
        seen = Counter(r for w in mentions[entity] if (r := rendered([w], aligned, verses, vmap, book)))
        if seen:
            return seen.most_common(1)[0][0], "edition, the entity's name in this chapter"
    if here:
        return here, "edition, the words that name them here"
    for ln in links:
        found = label(ln, language)
        if found:
            return found
    candidates = []
    if noun and (noun[6:7].isdigit() if greek else noun[6:10].isdigit()):   # 'lemma:0376': the noun the hearer is
        candidates.append([f"{'grc' if greek else 'hbo'}:{noun[6:]}"])
    if words:
        candidates.append(list(words["target"]["selector"].get("lexemes", {}).values()))
    for lexemes in candidates:
        found = lexemes and gloss(lexemes, glosses)
        if found:
            return found, f"commonest rendering of the {original} word in this language"
    for ln in links:
        for tag in ("hbo", "arc", "grc"):
            if tag in ln.get("label", {}):
                return ln["label"][tag], original
    if words and words["target"]["selector"].get("check"):            # the Hebrew or Greek words themselves
        return " ".join(words["target"]["selector"]["check"].values()), original
    return "?", "no name"


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("book")
    ap.add_argument("chapter", type=int)
    ap.add_argument("--helloao", default="BSB")
    ap.add_argument("--alignment", default="eng_BSB")
    ap.add_argument("--iso", default="eng")
    ap.add_argument("--scheme", default="eng")
    ap.add_argument("--language")
    ap.add_argument("--speakers", default=COLLECTIONS + "speakers/manifest.json")
    ap.add_argument("--addressees", default=COLLECTIONS + "addressees/manifest.json")
    ap.add_argument("--mentions", default=COLLECTIONS + "entity_mentions/manifest.json")
    a = ap.parse_args()

    verses = edition.chapter_text(a.helloao, a.book, a.chapter)
    aligned, message = edition.alignment(a.iso, a.alignment, a.book, a.chapter, edition.chapter_fingerprint(verses))
    vmap = edition.verse_map(a.scheme)
    chapters = edition.base_chapters(vmap, a.book, a.chapter)
    _, speeches = gilyon.chapter(a.speakers, a.book, chapters)
    _, heard = gilyon.chapter(a.addressees, a.book, chapters)
    _, named = gilyon.chapter(a.mentions, a.book, chapters)
    hearers = {ann["source"]["quotation"]: (ann["links"], ann["source"].get("addressee")) for ann in heard}
    glosses = lexeme_glosses(a.iso)
    mentions = {}                                          # entity -> the words that name it (not pronouns)
    for ann in named:
        if ann.get("source", {}).get("kind") == "explicit":
            for ln in ann["links"]:
                if ln["entity"].startswith("bcv-entity:"):
                    mentions.setdefault(ln["entity"], []).extend(ann["target"]["selector"]["words"])

    print(f"{a.book} {a.chapter} in {a.helloao}: who speaks to whom")
    print(f"Alignment: bcv-commons/compact-alignments ({a.alignment}); {message}\n")
    sources = Counter()
    for ann in speeches:
        q = ann["source"]["quotation"]
        args = (mentions, aligned, verses, vmap, a.book, a.language, glosses)
        speaker, s_from = name(ann.get("links", []), "speaker", *args)
        hearer, h_from = name(hearers[q][0], "addressee", *args, hearers[q][1]) if q in hearers else ("", "")
        sources[s_from] += 1
        if h_from:
            sources[h_from] += 1
        indent = "  " * (ann["source"].get("level", 1) - 1)
        arrow = f"{speaker} → {hearer}" if hearer else speaker
        print(f"{ann['target']['selector']['ref']:<14} {indent}{arrow}")
        print(f"{'':<14} {indent}   [{s_from}{'; ' + h_from if h_from else ''}]")
    print("\nNames from: " + "; ".join(f"{k} {n}" for k, n in sources.most_common()))


if __name__ == "__main__":
    main()
