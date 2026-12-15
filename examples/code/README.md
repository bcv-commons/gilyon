# Code examples

Small, runnable scripts that read Gilyon collections and show their
annotations in a Bible translation. Each exists in Python and in JavaScript
and gives the same output. Nothing needs to be installed: Python uses the
standard library, JavaScript the built-in `fetch()` (Node 20 or later, or a
browser).

They continue the examples of
[bcv-commons/bibles](https://github.com/bcv-commons/bibles/tree/main/doc/examples),
which show how to read the text of a Bible edition. These add the
annotations.

```
cd python                      # or: cd js
python3 show_in_edition.py JOS 1          # node show_in_edition.mjs JOS 1
```

| Script | What it does |
|---|---|
| `list_collections` | Lists the collections in the Gilyon catalogue, all of them or those readable in one language. |
| `fetch_chapter` | Fetches the annotations of one chapter of a collection: the manifest, then only the files for that chapter, each checked against its SHA-256. |
| `show_in_edition` | Shows a chapter of a translation with the annotations placed in its text. |
| `speakers_in_edition` | Lists who speaks to whom in a chapter, with the names as a translation spells them. |
| `gilyon.py`, `gilyon.mjs` | The shared reader the scripts use: catalogue, manifest (also in parts), choosing files by their coverage, joining the wording to the anchors. About 150 lines. |

## Annotations in a translation

A Gilyon annotation points at Hebrew or Greek words, not at a translation.
`show_in_edition` puts it into a translation with three things it fetches
when asked, none of which is in the Gilyon collection:

| Step | From |
|---|---|
| The chapter's text | [helloAO](https://bible.helloao.org), read with the verse-text tools of bcv-commons/bibles |
| Which word of the translation renders which Hebrew or Greek word | [bcv-commons/compact-alignments](https://huggingface.co/datasets/bcv-commons/compact-alignments) (CC0) |
| The annotations for the chapter | The Gilyon collection |

```
$ python3 show_in_edition.py JOS 1
JOS 1 in BSB, with: The Swedish Core Bible: notes on Joshua
Alignment: bcv-commons/compact-alignments (eng_BSB); text fingerprint da348 matches the aligned text

  1 Now after the death of His servant⁽¹⁾ Moses, the LORD spoke to Joshua son of Nun, …
```

The same notes in a French Bible, with no change to the collection:

```
python3 show_in_edition.py JOS 1 --helloao fra_lsg --alignment fra_lsg --iso fra --scheme orgw
  1 Après la mort de Moïse, serviteur⁽¹⁾ de l’Éternel, l’Éternel dit à Josué, …
```

A collection that has its wording, in the language asked for:

```
python3 show_in_edition.py GEN 1 --language en \
    --collection https://gilyon.org/0.1/examples/collection-parts/manifest.json
```

A whole book of notes with their wording, converted from the unfoldingWord
Translation Notes (1,030 notes on Joshua):

```
python3 show_in_edition.py JOS 1 --collection https://gilyon.org/collections/eng_tn/manifest.json
  1 Now⁽¹⁾ after the death of His servant Moses, the LORD spoke to Joshua son of Nun⁽²⁾, …
⁽²⁾ eka2: The word **Nun** is the name of a man, Joshua’s father.
```

Cross references and entities have no wording of their own; the script
prints what they link to:

```
python3 show_in_edition.py JOS 2 --collection https://gilyon.org/collections/acai/manifest.json
  1 Then Joshua⁽¹⁾ son of Nun⁽²⁾ secretly sent two spies from Shittim⁽³⁾, …
⁽¹⁾ identifying: denotes: Joshua (Son of Nun) (acai:person:Joshua.2)
```

The default collection, the Swedish notes on Joshua, has its wording in
Swedish, with machine translations into Danish, German, Indonesian and
English; add `--language sv`, `da`, `de`, `id` or `en` to see it. A machine translation is marked as
such.

### What the script takes care of

- **The alignment must fit the text.** An alignment names words by their
  position in a verse, so it is only valid for the exact wording it was made
  on. The script computes the fingerprint of the chapter it fetched and uses
  the alignment only when the two agree. Otherwise every note is shown at
  the end of its verse.
- **Only the needed files are fetched.** The manifest says which chapters
  each file covers (specification §16.5).
- **Verse numbering.** Annotations use the numbering of the Hebrew and Greek
  text. Where a translation numbers verses differently, the verse map of its
  scheme (`--scheme`) is applied.
- **A note with no exact place** falls back to its verse: when its anchor
  words are not aligned in this translation, or come in an order that leaves
  no place between them.

### What it does not do

- It reads translations from helloAO only. The catalogue of bcv-commons/bibles
  describes other routes.
- The four options that describe a translation (`--helloao`, `--alignment`,
  `--iso`, `--scheme`) are typed by hand. They are in the `manifest.json` of
  compact-alignments; the script does not look them up.
- It uses the content-word alignment. An anchor on a function word (an
  article, a preposition) is placed by the nearest content word.
- Structures (a chiasm, an outline) are not drawn. A `Lexeme` note and a
  note on a whole chapter or book are listed under the chapter.
- Only the first line of a note is printed, and Markdown is not rendered.
- Psalms from helloAO have their titles inside verse 1, so their fingerprint
  does not match and their notes fall back to the verse.

## Speakers named in a translation

The speaker and addressee collections name each speaker and hearer by the
Hebrew words that name them in the text, and by an entity. `speakers_in_edition` uses those words to find the name
in the translation being read, through the same alignment, so no list of
names per language is needed:

```
$ python3 speakers_in_edition.py JOS 9 --helloao ind_ayt --alignment ind_ayt --iso ind
JOS 9:7        Orang-orang Israel → Hewi
JOS 9:8        Hewi → Yosua
```

The same speeches in German (`deu_l12`): `Israel → Heviter`, `Heviter → Josua`;
in French (`fra_lsg`): `hommes d’Israël → Héviens`, `Héviens → Josué`.

A name is taken, in this order:

1. for a person or group that has a name: how the translation renders the
   names of the same entity in the chapter (from the entity mention
   collection), so a hearer named only by a pronoun ("said to him") is still
   called by name;
2. the translation's words for the Hebrew or Greek words that name the
   speaker in this speech ("the officers of the people");
3. the collection's label in the language asked for (`--language`);
4. the commonest rendering of the Hebrew or Greek word in the Bibles of the
   translation's language, from `iso=<iso>/top.json` of
   [bcv-commons/lexeme-alignments](https://huggingface.co/datasets/bcv-commons/lexeme-alignments)
   (CC0): for a hearer that is a common noun, the noun the Addressees dataset
   names, else the word's own lexeme;
5. the Hebrew or Greek word, marked as such. English is used only when
   asked for.

Each line says which of these it used. In the Indonesian edition above, 191
of the 213 speaker and hearer names in Joshua come from the translation.
19 others come from the language's commonest renderings (`orang`, `imam`,
`umat`, `mereka`): hearers named only by a pronoun or a common noun, whose
words the content-word alignment does not cover. These renderings are in
lower case (`gemeinde` in German). Three have no name: entities the book
never names (open issues §27).

The three Joshua collections this example reads by default are withdrawn from
the catalogue and no longer updated; they are still served.
`--bcv` reads the three bcv-commons datasets themselves from Hugging Face
instead of the Joshua collections, for any book of the Hebrew Bible or the
New Testament (`adapters/js/bcv.mjs`, JavaScript only; `--speakers
bcv:speakers` and so on one at a time). The adapter marks a person with a
proper name (`x-named`) and naming words that are only a pronoun or a verb
(`x-kind`); the example prefers the entity's name for the first and does not
show the second as a name. The speaker's words carry their lexemes, so step
4 also names a speaker. In Joshua 2 the names are then the same as from the
collections; in Joshua 9:11 the hearer is `orang` (the Addressees dataset
now names a noun where the collections' older revision had a pronoun's
verb). In John 4 (`JHN 4`) Jesus and the Samaritan woman are named from the
translation throughout.

## Licence

The scripts are under the MIT licence, like `tools/`. The files in
`python/verse_text/` and `js/verse_text/` are unchanged copies from
bcv-commons/bibles, version 2.0.0, CC0 1.0. The annotations, the translations
and the alignments each keep their own licence; the scripts print the
licence of the collection they show.
