# Collections hosted on gilyon.org

Collections published at `https://gilyon.org/collections/<name>/`. Most
collections in the catalogue are hosted by their publishers and are not in
this folder (`docs/catalogue.md`).

The licence of each collection is stated in its `manifest.json`. The
licence of this repository (`LICENSE`) does not apply to them.

| Folder | Content | Licence |
|---|---|---|
| `swe_svk/` | The inline notes of Svenska Kärnbibeln (The Swedish Core Bible) on Joshua: 293 positions among the Hebrew words, computed by software and not reviewed. The Swedish wording is in `swe/`, machine translations into Danish, German, Indonesian and English in `dan/`, `deu/`, `ind/` and `eng/`; it is published for Joshua only, by permission of the rights holder, as a trial, and may be withdrawn. | CC BY-NC-ND 4.0, Svenska Kärnbibeln (SKB), karnbibeln.se |
| `eng_tn/` | The notes on Joshua of the unfoldingWord Translation Notes (English), with their wording: 1,030 notes, 1,005 of them anchored to the Hebrew words they explain. Made by `tools/convert_tn.py`; anchors found by software and not reviewed. The changes from the original are listed in the manifest's `description`. | CC BY-SA 4.0. The original work by unfoldingWord is available from unfoldingword.org/utn |
| `eng_tsk/` | The cross references and notes on Joshua of the Treasury of Scripture Knowledge: 1,468 annotations with 5,181 references. 1,156 of its 1,240 groups that hang on quoted words are anchored to the Hebrew words those words render. Made by `tools/convert_tsk.py`; anchors found by software through a word alignment and not reviewed. | CC BY 4.0. The source is in the public domain; the anchors rest on bcv-commons/part-alignments and MACULA Hebrew, both CC BY 4.0 |
| `acai/` | The people, places, groups and other entities in Joshua of the ACAI Biblical Entity Data: 3,292 instances of 552 entities, on the word identifiers of the source. No wording: each annotation names its entity by its ACAI identifier. Made by `tools/convert_acai.py`. | CC BY-SA 4.0, ACAI Biblical Entity Data, copyright 2025 Mission Mutual |
| `eng_bab/` | The annotations on Joshua of the Berean Annotated Bible, taken out of its Bible text: 1,827, mostly the meanings of names and Hebrew words. 1,803 are anchored to the Hebrew words through the publisher's own interlinear tables, 15 through a machine alignment, 9 to the verse. Made by `tools/convert_bab.py`; not reviewed. | CC BY 4.0. The source is dedicated to the public domain; the anchors rest on MACULA Hebrew and bcv-commons alignment data, CC BY 4.0 |
| `anchors_aquifer_tn/` | Not a collection of notes: an anchor table for the Aquifer adapter (`adapters/README.md`). The Hebrew words of 990 of the 1,030 Translation Notes on Joshua as Bible Aquifer publishes them, taken from `eng_tn/` and matched by verse, wording and Hebrew quotation. Anchors only; the adapter joins them to Aquifer's wording, in any language Aquifer has. Made by `tools/build_aquifer_anchors.py`. Not listed in the catalogue. | CC BY-SA 4.0, as `eng_tn/` |

These four are **withdrawn** from the catalogue since 2026-12-15: the same data,
for the whole Bible and up to date, is read from where it is published through
the adapter (`adapters/README.md`). The files stay for applications that still
read them, and are not updated:

| Folder | Content | Licence |
|---|---|---|
| `speakers/` | Who speaks which words in Joshua: the 122 quotations of the bcv-commons Hebrew Bible Speaker Layer, 26 of them inside another quotation, on the word identifiers of the source, with the speaker by the words that name them, by the layer's character id, and by entity code and ACAI identifier where known; every speaker link has an English label (ACAI's name, or the glosses of the naming words, marked `x-labelBasis`). Made by `tools/convert_bcv_layers.py speakers`. No wording. | CC BY 4.0, Hebrew Bible Speaker Layer, bcv-commons; it builds on MACULA Quotation and Speaker Data, Clear Bible |
| `addressees/` | Who 91 of those speeches are said to, from the bcv-commons Addressees dataset: the hearer and the speaker as entities, the word that names the hearer, number and relation; every hearer and speaker link has an English label (ACAI's name, or the glosses of the naming words, marked `x-labelBasis`). Made by `tools/convert_bcv_layers.py addressees`. No wording. | CC BY-SA 4.0, Addressees, bcv-commons |
| `entity_mentions/` | Who or what 3,631 words of Joshua refer to, from the bcv-commons Entity Mentions dataset: the names and nouns ACAI links, and pronouns, suffixes and implied subjects found through MACULA's references. Made by `tools/convert_bcv_layers.py entities`. No wording. | CC BY-SA 4.0, Entity Mentions, bcv-commons |
| `passage_facts/` | 955 facts about the passages of Joshua from the bcv-commons Passage Facts dataset: narrator, introducing verbs, commands and questions, paragraph marks, repeated lines, places of Translation Notes on speech and poetry. Each fact is a code of the source. Made by `tools/convert_bcv_layers.py facts`. No wording. | CC BY-SA 4.0 as a whole; facts that are CC BY 4.0 in the source say so |

`entity_mentions/` contains ACAI's own word links (route `acai`) besides
the ones it adds: a reader that shows `acai/` and `entity_mentions/` together
lists those entities twice, and should show one of the two.

The folder names `c`, `lang` and `publisher` are taken by the catalogue.
