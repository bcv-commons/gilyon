# Using the collections

For someone who wants to show the annotations of a Gilyon collection in an
application. It takes about ten minutes to read, and the scripts it points to
run without installing anything.

To write Gilyon documents, read the [guide](guide.md) instead.

## What there is

Nine collections, all on the book of Joshua, listed with their content and
licence on the [collections page](../site/collections/index.md):

| Collection | Manifest | Wording | Anchors |
|---|---|---|---|
| Swedish study notes | `https://gilyon.org/collections/swe_svk/manifest.json` | Swedish; Danish, German, Indonesian and English machine-translated | 293, derived by software |
| Translation Notes | `https://gilyon.org/collections/eng_tn/manifest.json` | English | 1,030, derived by software |
| Treasury of Scripture Knowledge | `https://gilyon.org/collections/eng_tsk/manifest.json` | English, and cross references | 1,468, derived by software |
| ACAI entities | `https://gilyon.org/collections/acai/manifest.json` | none: each names an entity | 3,292, by the source itself |
| Berean Annotated Bible | `https://gilyon.org/collections/eng_bab/manifest.json` | English | 1,827, derived by software |
| Speakers and quotations | `https://gilyon.org/collections/speakers/manifest.json` | none: each names its speaker | 122 speeches, by the source itself, derived there |
| Addressees | `https://gilyon.org/collections/addressees/manifest.json` | none: each names the hearer | 91 speeches, as above |
| Entity mentions | `https://gilyon.org/collections/entity_mentions/manifest.json` | none: each names an entity | 3,631 words, by the source itself |
| Passage facts | `https://gilyon.org/collections/passage_facts/manifest.json` | none: each is a code of the source | 955, by the source itself |

Every file is plain JSON over HTTPS and can be fetched from a browser on any
site.

## Try it first

The [code examples](https://github.com/bcv-commons/gilyon/tree/main/examples/code)
are three small scripts, each in Python and in JavaScript:

```
python3 list_collections.py                 # what the catalogue lists
python3 fetch_chapter.py JOS 2 https://gilyon.org/collections/eng_tn/manifest.json en
python3 show_in_edition.py JOS 2 --collection https://gilyon.org/collections/eng_tn/manifest.json
```

The last one prints a chapter of an English Bible with the notes placed at
the words they are about. The shared reader, `gilyon.py` or `gilyon.mjs`, is
about 150 lines and can be copied into an application.

## Notes that are not published in Gilyon

Some publishers keep their notes in their own format. For those of
[Bible Aquifer](https://github.com/BibleAquifer) there is an
[adapter](https://github.com/bcv-commons/gilyon/tree/main/adapters): a JavaScript module that fetches the
publisher's files and gives the application a Gilyon collection in memory,
to be read like any of the collections above.

```
node fetch_chapter.mjs JOS 1 aquifer:AquiferOpenStudyNotes fr
```

Such notes stand at their verses. For Aquifer's Translation Notes on Joshua
an anchor table gives 990 notes their Hebrew words, in every language
Aquifer has them in (Arabic, Hindi and Portuguese in full, French and
Chinese in part). The study notes on Joshua are in English, French, Arabic,
Indonesian, Portuguese, Spanish and Chinese.

Other adapters read the bcv-commons datasets (speakers, hearers, people and
places, facts about passages) and the
[Free Use Bible API](https://bible.helloao.org) (cross references,
commentaries, a brief Hebrew and Greek lexicon):

```
node fetch_chapter.mjs JHN 11 bcv:facts-cc-by
node fetch_chapter.mjs RUT 1 helloao:commentary:tyndale
node show_in_edition.mjs RUT 1 --collection helloao:cross-references
```

## The steps an application takes

1. **Find collections.** Fetch `https://gilyon.org/collections/index.json`,
   then the slice of one language, for example `lang/eng.json`. Each entry
   gives the address of a manifest, the licence, the languages and the books.
   An application that already knows which collection it wants starts at the
   manifest.
2. **Read the manifest.** It lists the files of the collection. Each entry
   has a `ref` (the chapters it covers), a `sha256`, and under `bodies` the
   file that holds the wording in each language.
3. **Fetch the files for the chapter shown**, and check them against their
   `sha256`.
4. **Join the wording to the annotations.** An annotation file holds the
   anchors; a body file holds the wording, matched by the annotation's `id`.
   Annotations without a body say what they are in `links` (a cross
   reference, an entity) or in `category`.
5. **Place each annotation.** Its `target.selector` names Hebrew words by
   their MACULA identifiers, such as `o060010010051`. With a Hebrew text that
   has these identifiers, the annotation can be shown directly. To show it in
   a translation, the application needs a word alignment between that
   translation and the Hebrew: it looks up which words of the translation
   render the anchored words. Gilyon holds no alignment;
   [Bible editions](bible-editions.md) says where to find them and how to
   check that an alignment fits the text in hand.
6. **Fall back to the verse** when an annotation has no place in the
   translation. A selector carries a verse reference in `ref`, and a target
   may give a `fallback` selector for this case.

The [guide](guide.md), part 2, gives the full list of what a reading
application is expected to do, and the [specification](../spec/gilyon-0.1.md)
the exact rules: section 7 for selectors, section 16 for manifests, body
files and the catalogue.

## What to know before relying on it

- **How sure an anchor is.** `target.anchoring.status` is `authored`,
  `reviewed`, `derived` or `unresolved`. Most anchors here are `derived`: a
  program found them and nobody has reviewed them. Derived anchors carry a
  `tier` (`high`, `medium`, `low`), and the description of each collection
  says what the tiers mean there. Show low-tier and unresolved annotations at
  the verse, or let the user tell them apart.
- **Licences differ.** Each manifest states its own, and the application has
  to show the `attribution`. The Swedish notes are CC BY-NC-ND 4.0, so no
  commercial use and no changed versions. Translation Notes and ACAI are CC
  BY-SA 4.0, and so are the addressees, the entity mentions and the passage
  facts; the others are CC BY 4.0.
- **The Swedish wording is a trial.** It is published for Joshua by
  permission of the rights holder and may be withdrawn, with its Danish,
  German, Indonesian and English translations. The anchors would stay.
- **Machine translations are marked.** A body document made by software has
  `translation.status` `machine`. Show that to the user (specification §9.1);
  the example scripts print "(machine translation)" before such a note.
- **Four collections have no wording.** The speakers, addressees, entity
  mentions and passage facts say what they say in `links` and `category`.
  The passage facts are codes of their source; the description of the
  collection links the English table of the codes.
- **It is a draft.** Gilyon is Working Draft 0.1 and has not been reviewed
  outside the bcv-commons team. Member names and file layout may change
  before 1.0, and the collections may move to another address. Read
  collections through the catalogue or a manifest address kept in one place
  in the code, and ignore members the application does not know.
- **Only Joshua so far.**
- **The examples read one alignment source**,
  [bcv-commons/compact-alignments](https://huggingface.co/datasets/bcv-commons/compact-alignments),
  which covers content words. Its successor,
  [bcv-commons/part-alignments](https://huggingface.co/datasets/bcv-commons/part-alignments),
  also covers function words; the examples have not moved to it yet.

Questions and problems: the
[issue tracker](https://github.com/bcv-commons/gilyon/issues).
