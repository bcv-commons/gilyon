# Collections hosted on gilyon.org

Collections published at `https://gilyon.org/collections/<name>/`. Most
collections in the catalogue are hosted by their publishers and are not in
this folder (`docs/catalogue.md`).

The licence of each collection is stated in its `manifest.json`. The
licence of this repository (`LICENSE`) does not apply to them.

| Folder | Content | Licence |
|---|---|---|
| `swe_svk/` | The inline notes of Svenska Kärnbibeln (The Swedish Core Bible) on Joshua: 293 positions among the Hebrew words, computed by software and not reviewed. The Swedish wording is in `swe/`, machine translations into Danish, German, Indonesian and English in `dan/`, `deu/`, `ind/` and `eng/`; it is published for Joshua only, by permission of the rights holder, as a trial, and may be withdrawn. | CC BY-NC-ND 4.0, Svenska Kärnbibeln (SKB), karnbibeln.se |
| `eng_tn/` | **Withdrawn 2026-12-15**, replaced by the adapter (`unfoldingword:en_tn`). The notes on Joshua of the unfoldingWord Translation Notes (English), with their wording: 1,030 notes, 1,005 of them anchored to the Hebrew words they explain. Made by `tools/convert_tn.py`; anchors found by software and not reviewed. The changes from the original are listed in the manifest's `description`. | CC BY-SA 4.0. The original work by unfoldingWord is available from unfoldingword.org/utn |
| `eng_tsk/` | The cross references and notes on Joshua of the Treasury of Scripture Knowledge: 1,468 annotations with 5,181 references. 1,156 of its 1,240 groups that hang on quoted words are anchored to the Hebrew words those words render. Made by `tools/convert_tsk.py`; anchors found by software through a word alignment and not reviewed. | CC BY 4.0. The source is in the public domain; the anchors rest on bcv-commons/part-alignments and MACULA Hebrew, both CC BY 4.0 |
| `acai/` | **Withdrawn 2026-12-15**, replaced by the adapter (`acai:entities`). The people, places, groups and other entities in Joshua of the ACAI Biblical Entity Data: 3,292 instances of 552 entities, on the word identifiers of the source. No wording: each annotation names its entity by its ACAI identifier. Made by `tools/convert_acai.py`. | CC BY-SA 4.0, ACAI Biblical Entity Data, copyright 2025 Mission Mutual |
| `eng_bab/` | The annotations on Joshua of the Berean Annotated Bible, taken out of its Bible text: 1,827, mostly the meanings of names and Hebrew words. 1,803 are anchored to the Hebrew words through the publisher's own interlinear tables, 15 through a machine alignment, 9 to the verse. Made by `tools/convert_bab.py`; not reviewed. | CC BY 4.0. The source is dedicated to the public domain; the anchors rest on MACULA Hebrew and bcv-commons alignment data, CC BY 4.0 |
| `anchors_aquifer_tn/` | Not a collection of notes: an anchor table for the Aquifer adapter (`adapters/README.md`). The Hebrew words of 990 of the 1,030 Translation Notes on Joshua as Bible Aquifer publishes them, taken from `eng_tn/` and matched by verse, wording and Hebrew quotation. Anchors only; the adapter joins them to Aquifer's wording, in any language Aquifer has. Made by `tools/build_aquifer_anchors.py`. The catalogue names it in the entry of that source. | CC BY-SA 4.0, as `eng_tn/` |

Four collections of bcv-commons data on Joshua (`speakers/`, `addressees/`,
`entity_mentions/`, `passage_facts/`) were withdrawn and removed on
2026-12-15. The same data, for the whole Bible, is read from where it is
published, through the adapter (`adapters/README.md`). These four names are not
used again.

The adapter's `entities` contain ACAI's own word links (route `acai`): a reader
that shows `acai/` and those together lists the same entities twice, and
should show one of the two.

The Translation Notes of every released book, and the ACAI entities of every
book, can also be read from their publishers through adapters. The identifiers
there differ from those of `eng_tn/` and `acai/`.

The folder names `c`, `lang` and `publisher` are taken by the catalogue.
