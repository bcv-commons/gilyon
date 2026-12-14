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
| [`js/bcv.mjs`](js/bcv.mjs) | The bcv-commons datasets Hebrew Bible Speaker Layer, Addressees and Entity mentions on Hugging Face: any book of the Hebrew Bible; Entity mentions also the Greek New Testament | Speeches with their speakers, the hearers of speeches, and the entity each word refers to, on the Hebrew words |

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
Notes on Joshua: 990 of its 1,030 notes, with the anchors of the
[Translation Notes collection](../collections/README.md). It is in
`collections/anchors_aquifer_tn/` for now and may move to another host; its
address is an argument, not part of the adapter.

## bcv-commons datasets

```js
import { load } from './adapters/js/bcv.mjs';

const speakers = await load({ dataset: 'speakers', book: 'GEN' });
const hearers = await load({ dataset: 'addressees', book: 'GEN' });
const mentions = await load({ dataset: 'entities', book: 'GEN' });
```

| `dataset` | Reads from Hugging Face | Gives, per book |
|---|---|---|
| `speakers` | `hebrew-speaker-layer/quotations.tsv` (whole Hebrew Bible, 0.9 MB); `addressees/data/quotations/<BOOK>.jsonl` for the speaker's entity code and `entity-mentions/data/mentions/<BOOK>.jsonl` for the kind of the naming words, both optional | One annotation per quotation, on its Hebrew words, with the speaker by the words that name them, the words that give their proper name elsewhere in the book (`x-properName`), the layer's identifier and the entity code |
| `addressees` | `addressees/data/quotations/<BOOK>.jsonl`; `quotations.tsv` for the last word of each speech; `entity-mentions/data/entities.jsonl` (0.9 MB) for Hebrew lemmas and `data/mentions/<BOOK>.jsonl` for the kind of the hearer's words, both optional | One annotation per speech that has a hearer, with the hearer and the speaker |
| `entities` | `entity-mentions/data/mentions/<BOOK>.jsonl` (0.4 MB for Joshua); `data/entities.jsonl` | One annotation per word and the entity it refers to; also for the 27 books of the New Testament, on the Greek text (Nestle 1904) |

`revisions` (`{ 'entity-mentions': '<commit>' }`) pins what is read; the
default is `main`. A file that several books or datasets read
(`quotations.tsv`, `entities.jsonl`) is fetched once and kept in memory;
`clearCache()` lets it go. Speakers and addressees of the New Testament wait
for a table of the Greek speeches (asked of the datasets' maintainers). For Joshua the adapter gives the same annotations and
links as `tools/convert_bcv_layers.py` on the same revisions, with three
differences: a selector has no `check` or `lexemes` hints (they need the
word table; the specification makes them optional), a span of more than one
word is always a `Range`, and nothing in English or from ACAI is added. The
identifiers are `https://gilyon.org/adapted/bcv/<repository>/a/<id>`. The speakers dataset also links the words that give the
speaker's proper name (`speaker_name_ref`), marked `x-properName`, which the
converter in `tools/` does not.

The datasets carry no English, on purpose, and neither does the adapter. A
person is named by the Hebrew words that name them, by the datasets'
neutral entity code and by a Hebrew lemma. A reader finds the name in the
translation it shows, through that translation's word alignment: see
`speakers_in_edition` in `examples/code/`. Two marks help it choose a name:

- `x-named: true` on a speaker's identifier and entity code: the speaker
  layer gives the speaker a proper name, so the person's name is better
  than the words at the speech ("Rahab" rather than "the woman").
- `x-kind` on a link to words: how Entity mentions says they refer to the
  person, `explicit` (a name or noun), `pronominal` ("to her") or `subject`
  (a verb whose subject the person is). Only `explicit` words should be
  shown as a name.

The Entity mentions rows of route `acai` are ACAI's own word links. A
reader that shows both an ACAI collection and Entity mentions lists those
entities twice; show one of the two.

Try it (from `examples/code/js`):

```
node speakers_in_edition.mjs RUT 1 --helloao ind_ayt --alignment ind_ayt --iso ind --bcv
node fetch_chapter.mjs GEN 3 bcv:addressees
```

## What an adapter must do

- **Refuse what it does not know.** Input in another shape than the adapter
  was written for raises an error (`AquiferFormatError`). It is not converted
  in part.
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
on as `x-reviewLevel` and gives a translated body no `translation` status.

## Tests

```
node --test adapters/js/test/*.test.mjs
```

They run on a few notes kept in `js/test/fixtures/` (see the note on their
licence there) and need no network.
