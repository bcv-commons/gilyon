# Collections

The catalogue of annotation collections published in Gilyon.

## Published in Gilyon

Five collections so far, all hosted on this site and all on the book of Joshua:

| Collection | Content | Licence |
|---|---|---|
| [The Swedish Core Bible: notes on Joshua](swe_svk/manifest.json) | 293 positions among the Hebrew words, one for each inline note of Svenska Kärnbibeln on Joshua. Computed by software from a word alignment of the Swedish text; not reviewed. With the Swedish wording of the notes and the Scripture references they name; the wording is published for Joshua only, by permission of the rights holder, as a trial, and may be withdrawn. Also in Danish, German, Indonesian and English, as machine translations from the Swedish that nobody has reviewed. | CC BY-NC-ND 4.0, Svenska Kärnbibeln (SKB), [karnbibeln.se](https://karnbibeln.se) |
| [Translation Notes on Joshua](eng_tn/manifest.json) | 1,030 notes for Bible translators, in English, with their wording: 1,005 anchored to the Hebrew words they explain and 25 introductions to the book and its chapters. Converted from the unfoldingWord Translation Notes; the anchors were found by software from the Hebrew quotation each note carries, and are not reviewed. | CC BY-SA 4.0. The original work by unfoldingWord is available from [unfoldingword.org/utn](https://www.unfoldingword.org/utn) |
| [Treasury of Scripture Knowledge on Joshua](eng_tsk/manifest.json) | 1,468 annotations with 5,181 cross references, and the notes that go with them, in English. The Treasury hangs each group of references on a few words of the King James Version; 1,156 of those 1,240 groups are anchored to the Hebrew words these render, found by software through a word alignment and not reviewed. 806 of them were confirmed by a second method. | CC BY 4.0. The Treasury (about 1830) is in the public domain; the anchors rest on [part-alignments](https://huggingface.co/datasets/bcv-commons/part-alignments) and MACULA Hebrew |
| [ACAI: people, places and other entities in Joshua](acai/manifest.json) | 3,292 places in the Hebrew text where one of 552 people, places, groups, deities, animals, plants or objects is named, referred to, the subject of a verb, or speaking. Taken over from the ACAI data, which already uses the same word identifiers. No wording: each annotation names its entity. | CC BY-SA 4.0, [ACAI Biblical Entity Data](https://github.com/BibleAquifer/ACAI), copyright 2025 Mission Mutual |
| [Berean Annotated Bible: annotations on Joshua](eng_bab/manifest.json) | 1,827 short annotations, in English: the meanings of names ("Rahab: wide"), the Hebrew word behind a rendering, literal and alternative renderings, other manuscript readings, measurements and cross references. The source writes them into the text of the Berean Standard Bible; here each is anchored to the Hebrew words rendered by the word it follows, 1,803 of them through the publisher's own interlinear tables. Not reviewed. | CC BY 4.0. The [Berean Annotated Bible](https://annotatedbible.com) is dedicated to the public domain; the anchors rest on MACULA Hebrew and bcv-commons alignment data |

## Read from where they are published

These sources are not published in Gilyon. An application reads them where
their publishers keep them, through an
[adapter](https://github.com/bcv-commons/gilyon/tree/main/adapters). They are
not limited to Joshua:

| Source | Content | Licence |
|---|---|---|
| Speakers and quotations (`bcv:speakers`) | 7,293 speeches in 61 books, with their speakers | CC BY 4.0, bcv-commons |
| Addressees of the speeches (`bcv:addressees`) | Who 3,930 of them are said to | CC BY-SA 4.0, bcv-commons |
| Entity mentions (`bcv:entities`) | 138,433 words with the person, place, group or thing each refers to | CC BY-SA 4.0, bcv-commons |
| Passage facts (`bcv:facts`) | 64,019 facts about passages: narrator, introducing verbs, commands and questions, sections | CC BY-SA 4.0, bcv-commons |
| Passage facts, CC BY only (`bcv:facts-cc-by`) | The 39,842 of them whose sources are not share-alike | CC BY 4.0, bcv-commons |
| Aquifer Open Study Notes (`aquifer:AquiferOpenStudyNotes`) | 16,923 study notes in English, and all or part of them in nine other languages | CC BY-SA 4.0, Mission Mutual; an adaptation of the Tyndale Open Study Notes |
| unfoldingWord Translation Notes (`aquifer:UWTranslationNotes`) | 94,186 notes for translators on 62 books in English, and part of them in nine other languages | CC BY-SA 4.0, unfoldingWord; as published by [Bible Aquifer](https://github.com/BibleAquifer) |
| unfoldingWord Translation Notes (`unfoldingword:en_tn`) | The same notes in English from unfoldingWord itself, at its latest release, placed on the Hebrew or Greek words they quote: 91,507 of the 92,845 notes that quote words. Found by software and not reviewed | CC BY-SA 4.0. The original work by unfoldingWord is available from [unfoldingword.org/utn](https://www.unfoldingword.org/utn) |
| ACAI entities (`acai:entities`) | 124,979 places in the Bible where a person, place, group, deity, animal, plant or object is named, referred to, the subject of a verb, or speaking. New Testament: on the words of SBLGNT | CC BY-SA 4.0, [ACAI Biblical Entity Data](https://github.com/BibleAquifer/ACAI), Mission Mutual |
| Cross references (`helloao:cross-references`) | The cross references of 29,321 verses, each with its score by votes | CC BY 4.0, [OpenBible.info](https://www.openbible.info/labs/cross-references/); served by the [Free Use Bible API](https://bible.helloao.org) |
| 24 commentaries (`helloao:commentary:…`) | 215,033 notes: 21 commentaries in English, two in German, one in Dutch; some on the whole Bible, some on a few books | Public domain; the Tyndale notes CC BY-SA 4.0, Tyndale House Publishers. Served by the Free Use Bible API |

Bible Aquifer, unfoldingWord and AO Lab, which runs the Free Use Bible API, did
not ask to be listed; we listed their openly licensed data.

Four collections of bcv-commons data on Joshua (speakers, addressees, entity
mentions, passage facts) were withdrawn and removed on 2026-12-15: the first
four sources above replace them.

The catalogue points to collections where their publishers host them, and to
translations of them published by others. The catalogue itself holds no annotations and
no note text. The machine-readable catalogue starts at
[`index.json`](index.json), which names one file per language and per
publisher; its format is section 16.4 of the
[specification](../../spec/gilyon-0.1.md).

How to use a collection in an application: [using the collections](../../docs/using.md).

How to get a collection or a translation listed, and what is verified:
[listing and verification](../../docs/catalogue.md).
