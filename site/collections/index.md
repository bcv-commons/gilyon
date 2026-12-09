# Collections

The catalogue of annotation collections published in Gilyon.

It has five entries so far, all hosted on this site and all on the book of Joshua:

| Collection | Content | Licence |
|---|---|---|
| [The Swedish Core Bible: notes on Joshua](swe_svk/manifest.json) | 293 positions among the Hebrew words, one for each inline note of Svenska Kärnbibeln on Joshua. Computed by software from a word alignment of the Swedish text; not reviewed. With the Swedish wording of the notes and the Scripture references they name; the wording is published for Joshua only, by permission of the rights holder, as a trial, and may be withdrawn. Also in Danish, German and English, as machine translations from the Swedish that nobody has reviewed. | CC BY-NC-ND 4.0, Svenska Kärnbibeln (SKB), [karnbibeln.se](https://karnbibeln.se) |
| [Translation Notes on Joshua](eng_tn/manifest.json) | 1,030 notes for Bible translators, in English, with their wording: 1,005 anchored to the Hebrew words they explain and 25 introductions to the book and its chapters. Converted from the unfoldingWord Translation Notes; the anchors were found by software from the Hebrew quotation each note carries, and are not reviewed. | CC BY-SA 4.0. The original work by unfoldingWord is available from [unfoldingword.org/utn](https://www.unfoldingword.org/utn) |
| [Treasury of Scripture Knowledge on Joshua](eng_tsk/manifest.json) | 1,468 annotations with 5,181 cross references, and the notes that go with them, in English. The Treasury hangs each group of references on a few words of the King James Version; 1,156 of those 1,240 groups are anchored to the Hebrew words these render, found by software through a word alignment and not reviewed. 806 of them were confirmed by a second method. | CC BY 4.0. The Treasury (about 1830) is in the public domain; the anchors rest on [part-alignments](https://huggingface.co/datasets/bcv-commons/part-alignments) and MACULA Hebrew |
| [ACAI: people, places and other entities in Joshua](acai/manifest.json) | 3,292 places in the Hebrew text where one of 552 people, places, groups, deities, animals, plants or objects is named, referred to, the subject of a verb, or speaking. Taken over from the ACAI data, which already uses the same word identifiers. No wording: each annotation names its entity. | CC BY-SA 4.0, [ACAI Biblical Entity Data](https://github.com/BibleAquifer/ACAI), copyright 2025 Mission Mutual |
| [Berean Annotated Bible: annotations on Joshua](eng_bab/manifest.json) | 1,827 short annotations, in English: the meanings of names ("Rahab: wide"), the Hebrew word behind a rendering, literal and alternative renderings, other manuscript readings, measurements and cross references. The source writes them into the text of the Berean Standard Bible; here each is anchored to the Hebrew words rendered by the word it follows, 1,803 of them through the publisher's own interlinear tables. Not reviewed. | CC BY 4.0. The [Berean Annotated Bible](https://annotatedbible.com) is dedicated to the public domain; the anchors rest on MACULA Hebrew and bcv-commons alignment data |

The catalogue points to collections where their publishers host them, and to
translations of them published by others. The catalogue itself holds no annotations and
no note text. The machine-readable catalogue starts at
[`index.json`](index.json), which names one file per language and per
publisher; its format is section 16.4 of the
[specification](../../spec/gilyon-0.1.md).

How to use a collection in an application: [using the collections](../../docs/using.md).

How to get a collection or a translation listed, and what is verified:
[listing and verification](../../docs/catalogue.md).
