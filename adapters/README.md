# Adapters: other formats read as Gilyon

Some publishers keep their notes in a format of their own, on a server of
their own. An adapter reads such files where the publisher keeps them and
gives the application a Gilyon collection in memory: a manifest, annotation
documents and body documents, as the [specification](../spec/gilyon-0.1.md)
describes them. Nothing is copied to another server, and the application
shows the publisher's current wording.

The adapters are JavaScript modules without dependencies, for a browser or
Node 20 and later. They are kept here. When a publisher changes its format,
the adapter is changed here, and an application takes the new version.

| Adapter | Reads | Gives |
|---|---|---|
| [`js/aquifer.mjs`](js/aquifer.mjs) | The resources of [Bible Aquifer](https://github.com/BibleAquifer) that are ordered by Bible passage (study notes, translation notes), one JSON file per language and book | One annotation per note, at its verses, with the wording of each language asked for |
| [`js/bcv.mjs`](js/bcv.mjs) | The bcv-commons datasets Hebrew Bible Speaker Layer, Greek New Testament Clause Layout (its speeches), Addressees, Entity mentions and Passage facts on Hugging Face: any book of the Bible | Speeches with their speakers, the hearers of speeches, the entity each word refers to, and facts about passages (voice, force, sections, forms, notes), on the Hebrew and Greek words |
| [`js/helloao.mjs`](js/helloao.mjs) | The [Free Use Bible API](https://bible.helloao.org) of AO Lab: OpenBible.info's cross references, 24 commentaries, the STEPBible brief lexicons | Cross references and notes at their verses, and dictionary notes on lexemes |
| [`js/acai.mjs`](js/acai.mjs) | The [ACAI Biblical Entity Data](https://github.com/BibleAquifer/ACAI): one JSON record per person, place, group or other entity | The entity each Hebrew or Greek word refers to, and the speeches ACAI gives to a speaker |
| [`js/unfoldingword.mjs`](js/unfoldingword.mjs) | The [Translation Notes](https://git.door43.org/unfoldingWord/en_tn) of unfoldingWord, one table per book | One annotation per note, on the Hebrew or Greek words it quotes, with its wording |

## Use

```js
import { load, reader } from './adapters/js/aquifer.mjs';

const collection = await load({ resource: 'AquiferOpenStudyNotes', book: 'JOS', languages: ['fra'] });
collection.manifest;                  // a Gilyon manifest
collection.files;                     // Map: path -> annotation document or body document
collection.report;                    // what was converted, left out, anchored
```

`reader(collection)` gives a function that answers the collection's addresses
from memory. The example reader takes it as its last argument, so an adapted
collection is read like a published one:

```js
import { chapter } from './examples/code/js/gilyon.mjs';
const { annotations } = await chapter(collection.manifestUrl, 'JOS', [1], 'fr', reader(collection));
```

Try it (from `examples/code/js`):

```
node fetch_chapter.mjs JOS 1 aquifer:AquiferOpenStudyNotes fr
node show_in_edition.mjs JOS 1 --collection aquifer:AquiferOpenStudyNotes --language es
```

`node adapters/js/cli.mjs <resource> <BOOK> <folder>` writes a converted
collection to a folder, to look at it or to check it with
`tools/validate.py`.

`revision` is `main` by default, the publisher's latest. Give a commit to
read a fixed state.

## Word anchors: an anchor table

Aquifer ties a note to verses. Which Hebrew or Greek words a note is about
cannot be found while a page loads: it takes an alignment or the source's own
quotations, and the result should be checked before it is relied on. That
part is prepared ahead and published as an **anchor table**: a Gilyon
collection with anchors only and no wording (specification §16.2), whose
annotations have the identifiers the adapter makes.

```js
const collection = await load({ resource: 'UWTranslationNotes', book: 'JOS', languages: ['arb'],
  anchors: 'https://gilyon.org/collections/anchors_aquifer_tn/manifest.json' });
```

The adapter joins the two by identifier. A note that has a row in the table
is placed at its words; a note without one stays at its verses.

Each row carries `x-anchoredOn.sha256`, the SHA-256 of the wording (in the
resource's own language, as the publisher serves it) the anchor was made on.
When the publisher has reworded the note since, the digest no longer fits:
the adapter then leaves the note at its verses and names it in
`report.stale`. The table is made again from time to time
([`tools/build_aquifer_anchors.py`](../tools/build_aquifer_anchors.py)).

One table exists so far, for Aquifer's copy of the unfoldingWord Translation
Notes on Joshua: 990 of its 1,030 notes, with the anchors of a
collection of the same notes that has been removed since. It is in
`collections/anchors_aquifer_tn/` for now and may move to another host; its
address is an argument, not part of the adapter.

`load` keeps the book files and anchor tables it read last (12 of them) in
memory, so the next chapter of a book needs no request. `clearCache()` lets
them go: call it to read a publisher's newer files in a page that stays open.

## bcv-commons datasets

```js
import { load } from './adapters/js/bcv.mjs';

const speakers = await load({ dataset: 'speakers', book: 'GEN' });
const hearers = await load({ dataset: 'addressees', book: 'GEN' });
const mentions = await load({ dataset: 'entities', book: 'GEN' });
```

| `dataset` | Reads from Hugging Face | Gives, per book |
|---|---|---|
| `speakers` | the book's speeches: `hebrew-speaker-layer/quotations/<BOOK>.jsonl`, for the New Testament `greek-nt-clause-layout/data/quotations/<BOOK>.jsonl`; `addressees/data/quotations/<BOOK>.jsonl` for the speaker's entity code and `entity-mentions/data/mentions/<BOOK>.jsonl` for the kind of the naming words, both optional | One annotation per quotation, on its Hebrew or Greek words, with the speaker by the words that name them (with their lexemes), the words that give their proper name elsewhere in the book (`x-properName`), the layer's identifier and the entity code |
| `addressees` | `addressees/data/quotations/<BOOK>.jsonl`; the book's speeches for the last word of each; `entity-mentions/data/entities.jsonl` (0.9 MB) for lemmas and names, optional | One annotation per speech that has a hearer, with the hearer and the speaker |
| `entities` | `entity-mentions/data/mentions/<BOOK>.jsonl` (0.4 MB for Joshua); `data/entities.jsonl` | One annotation per word and the entity it refers to |
| `facts` | `passage-facts/data/<BOOK>.jsonl` (CC BY-SA 4.0); `sources.tsv` for the attribution | One annotation per fact, its kind and code as category (`pf:<kind>/<code>`) |
| `facts-cc-by` | `passage-facts/data-cc-by/<BOOK>.jsonl`: only the facts of sources that are not share-alike (CC BY 4.0); `sources.tsv` | The same, for a reader that must not be share-alike; a fact has the same identifier in both |

All cover the 39 books of the Hebrew Bible and the 27 of the New
Testament (Greek text: Nestle 1904). `revisions` (`{ 'entity-mentions':
'<commit>' }`) pins what is read; the default is `main`; `repositoryOf(dataset,
book)` names the repository whose revision pins a dataset (for speakers it
differs between the testaments). Each file is fetched once and kept in
memory (`entities.jsonl`, and the files of the last books read);
`clearCache()` lets them go. A book without speeches has no file in the
datasets (Philemon, 2 and 3 John …): the adapter gives an empty collection
and names the file in `report.empty`. A selector has
no `check` hint (it needs the word table; the specification makes it
optional), and a span of more than one word is always a `Range`.
The identifiers are `https://gilyon.org/adapted/bcv/<repository>/a/<id>`. The
speakers dataset also links the words that give the speaker's proper name
(`speaker_name_ref`), marked `x-properName`.

Passage facts: the `quote` facts are left out (the speakers dataset gives
the speeches); a fact about a speech links to it there (`about`), a fact
about an introducing verb to its `frame` fact, a psalm's cited passage is a
`related` link (into the other testament too). The source's identifiers of
Hebrew facts are running numbers, so the adapter makes its own from the kind,
the code, the first word and the sources. A `note` fact names the Translation
Note it is about in `source.noteId`.

The datasets carry no English, on purpose, and neither does the adapter. A
person is named by the Hebrew words that name them, by the datasets'
neutral entity code and by a Hebrew lemma. A reader finds the name in the
translation it shows, through that translation's word alignment: see
`speakers_in_edition` in `examples/code/`. Two marks help it choose a name:

- `x-named: true` on a person's identifier or entity code: the speaker
  layer gives the speaker a proper name, or (for a hearer) Entity mentions
  counts proper nouns among the entity's mentions (`proper`), so the
  person's name is better than the words at the speech ("Rahab" rather than
  "the woman").
- `x-kind` on a link to words: how they refer to the person, `explicit` (a
  name or noun), `pronominal` ("to her") or `subject` (a verb whose subject
  the person is); for a hearer the Addressees dataset's own
  `addressee_words_kind`, for a speaker Entity mentions. Only `explicit`
  words should be shown as a name.

The words that name a speaker carry their lexemes (`lexemes`, from the
speaker layers' `speaker_lexemes`), the identifiers of lexeme-alignments'
`top.json`: a reader without a name in the translation can still give the
commonest rendering of the word in the translation's language.

The Entity mentions rows of route `acai` are ACAI's own word links. A
reader that shows both an ACAI collection and Entity mentions lists those
entities twice; show one of the two.

Try it (from `examples/code/js`):

```
node speakers_in_edition.mjs RUT 1 --helloao ind_ayt --alignment ind_ayt --iso ind
node speakers_in_edition.mjs JHN 4 --helloao ind_ayt --alignment ind_ayt --iso ind
node fetch_chapter.mjs GEN 3 bcv:addressees
node fetch_chapter.mjs JHN 11 bcv:facts-cc-by
```

## ACAI entities

```js
import { load } from './adapters/js/acai.mjs';

const entities = await load({ book: 'JOS', chapters: [2], languages: ['eng', 'fra'] });
```

One annotation per instance, on the word identifiers ACAI itself states
(status `authored`), with a `denotes` link to the entity (`speaker` for a
speech) and its name in the languages asked for. Key terms are left out:
their source is used by permission. The New Testament is on the SBLGNT
edition, which numbers some words otherwise than Nestle 1904; a reader that
joins both has to notice the `edition` of the text.

ACAI has one file per entity and no list of the entities of a book. The
adapter therefore looks them up in an index,
[`acai-index.json`](acai-index.json) (80 kB compressed), served at
`https://gilyon.org/adapters/acai-index.json`: ACAI's identifiers with the
chapters they occur in, nothing else. `tools/build_acai_index.py` makes it
again when ACAI changes; `report.indexRevision` says which state it is of. An
entity that ACAI has added since is missing until then. Give `chapters`: a
chapter takes some tens of records, a long book many hundreds.

## unfoldingWord Translation Notes

```js
import { load } from './adapters/js/unfoldingword.mjs';

const notes = await load({ book: 'RUT', chapters: [1] });
notes.report;                         // how many notes were placed, and how surely
```

A note quotes the Hebrew or Greek words it explains and says which occurrence
in the verse it means. The adapter looks the quotation up in the words of the
pinned base text (method `quote-occurrence/1`), read for the chapters needed:
Hebrew from MACULA Hebrew, Greek from the bcv-commons clause dataset. No
table is prepared ahead.

| `tier` | `detail` | The quotation |
|---|---|---|
| `high` | | agrees with the base text; in Greek apart from case and the accents of pitch |
| `medium` | `KETIV` | has a Hebrew word without vowels, the written form, where the base text has the form that is read |
| `medium` | `DIACRITICS` | has the same Greek letters with other breathings or marks |
| `medium` | `SPELLING` | has a Greek word in another edition's spelling (Ἰωάννης, Ἰωάνης) |

A note whose quotation is not found stays at its verse (`unresolved`). In
release 93, 91,507 of the 92,845 notes that quote words were placed, 1,056 of
them with `medium`; of the 1,338 others, 1,110 are in the New Testament, where
unfoldingWord's Greek text differs from Nestle 1904. No person has reviewed
the result.

`revision` is the latest release by default. Books that unfoldingWord has not
released yet (1 Chronicles, Isaiah, Jeremiah and Ezekiel in release 93) raise
an error; `revision: 'master'` reads its working state.

## Free Use Bible API (HelloAO)

```js
import { load, lexicon } from './adapters/js/helloao.mjs';

const refs = await load({ source: 'cross-references', book: 'JOS', chapters: [1], top: 10 });
const notes = await load({ source: 'commentary:tyndale', book: 'JOS', chapters: [1] });
const words = await lexicon({ lexemes: ['hbo:3068', 'grc:3056'] });
words.annotations;                    // one per lexeme, on a Lexeme selector (specification §7.6)
```

| Source | Gives |
|---|---|
| `cross-references` | One annotation per verse, its references as `crossReference` links, the best first. `x-score` is OpenBible.info's balance of votes. References under `minScore` (default 1) are left out; `top` limits how many a verse gets. CC BY 4.0 |
| `commentary:<id>` | One annotation per note, with its wording in the commentary's language. `COMMENTARIES` lists the 24: 23 are stated to be in the public domain, the Tyndale Open Study Notes (`tyndale`) are CC BY-SA 4.0 |
| `lexicon()` | One dictionary note per lexeme, with the lemma and gloss of each sense. Not a collection: the notes are on words, not on places. CC BY 4.0 |

The API has one file per chapter. Give `chapters` the ones you show; without
it the whole book is fetched. A chapter the source has nothing on is named in
`report.missing`. A note that starts in an earlier chapter and runs into the
one shown is only found if that earlier chapter is fetched too. The API has
no fixed revisions, so a reader always gets its current state; it does state a
SHA-256 for each source, which changes when the source does.

Verse references are in the English numbering, and the collections say so
(`versification: "eng"`). A reader that shows Hebrew numbering has to convert
them.

What is left out, and why:

- the commentaries `family` and `geneva`: no licence is stated for them;
- chapter introductions, except in four commentaries: in several of the
  others the introduction to a book's first chapter is text from the end of
  another book;
- the definitions of Hebrew words: STEPBible asks that Online Bible's
  permission be gained before they are used. `hebrewDefinitions: true` gives
  them to an application that has it;
- lexemes whose number is not Strong's. MACULA numbers Hebrew prefixes,
  suffixes and a few names in a way of its own (`hbo:0871a` is the
  preposition "in", Strong's 871 the place Atharim). They are named in
  `report.noEntry`.

Try it (from `examples/code/js`):

```
node fetch_chapter.mjs RUT 1 helloao:commentary:tyndale
node show_in_edition.mjs RUT 1 --collection helloao:cross-references
```

## In the catalogue

`registries/adapters.json` registers the adapters: name, version, address and
SHA-256 of the code, and the argument of `load()` that says what to read. The
[catalogue](../docs/catalogue.md) lists a source read through one of them by
that name (specification §16.4), and names the anchor table that goes with
it, where there is one. Listed are the five bcv-commons datasets, both Bible
Aquifer resources, the ACAI entities, the unfoldingWord Translation Notes, and
the cross references and commentaries of the Free Use Bible API; the lexicon
is not a collection and is not listed.

The modules are also served at `https://gilyon.org/adapters/js/<name>.mjs`, always
in their current version. An application should keep a copy of its own.

After a change to an adapter, raise its `VERSION` and update `version` and
`sha256` in the registry; a test compares them. `js/run_all.mjs` runs an
adapter over every book, as the catalogue does.

## What an adapter must do

- **Refuse what it does not know.** Input in another shape than the adapter
  was written for raises an error (`AquiferFormatError`,
  `BcvFormatError`, `HelloaoFormatError`, `AcaiFormatError`,
  `UnfoldingwordFormatError`). It is not converted in part.
- **Make identifiers from the publisher's own.** An annotation is named by
  the publisher's identifier of the note (`reference_id` in Aquifer, the
  same in every language), never by its position.
- **State licence and attribution.** They are taken from a table in the
  adapter (`RESOURCES`), copied from the publisher's metadata on the date
  given there. A resource that is not in the table needs its `info` passed
  in.
- **Say what was changed.** The `description` of the converted collection
  lists the changes, as a share-alike licence asks.
- **Leave the checksums honest.** The manifest's SHA-256 values are those of
  the converted files in memory. They show that a file is the one the
  manifest of this conversion lists; they do not pin the publisher's data.
  `revision` does that.

What the Aquifer adapter does not know: how the translations of a resource
were made. Aquifer gives a review level per note (`Professional` for the
English study notes, `None` for the other languages). The adapter passes it
on as `x-reviewLevel` and marks the translations `unstated` (specification
§9.1), so that a reader does not take them for reviewed.

## Tests

```
node --test adapters/js/test/*.test.mjs
```

They run on a few notes kept in `js/test/fixtures/` (see the note on their
licence there) and need no network.
