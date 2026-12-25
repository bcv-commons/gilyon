# Open issues

What Working Draft 0.1 decides provisionally or leaves open. Each point has a
recommendation where there is one. Comments are welcome as issues on the
repository.

Sections 1 to 12 keep their numbers, because the specification refers to
some of them.

## 1. Name

The standard is called **Gilyon** (גִּלָּיוֹן, "margin; marginal note").

Checked 2026-11-27: no Bible software, standard or company of this name was
found, and the package name `gilyon` is free on PyPI, npm, crates.io and
RubyGems. Trademark registers were not searched.

## 2. Greek base text

The draft makes Nestle 1904 (MACULA) the default and registers SBLGNT as an
alternative.

*Recommendation:* keep Nestle 1904 as the single default (public-domain
text, CC BY identifiers), and publish the N1904↔SBLGNT word map as a
registered mapping. NA28 cannot be a default: it is under copyright.

## 3. Canonical spelling of word identifiers

The draft requires the MACULA form with its prefix (`o…`, `n…`). Several
systems store the bare digits, and the `BCVWP` scheme of the Scripture
Burrito alignment format has no prefix either.

*Recommendation:* keep the prefix (it is the upstream identifier, and it
separates the Hebrew and Greek spaces); Consumers accept bare digits on
input.

## 4. Identifier stability across MACULA releases

Gilyon depends on word identifiers that MACULA does not formally promise to
keep. Not established at the time of writing: which version of the
Westminster Leningrad Codex underlies MACULA Hebrew, and how ketiv/qere pairs
are identified. The stability policies in `registries/base-texts.json` are
placeholders.

*Needed:* a stability statement and migration maps from the maintainers, or a
pinned mirror with frozen identifiers. Without one of these, version 1.0
should not be declared.

## 5. Texts outside the 66 books; the Septuagint

No open word-identifier dataset of the MACULA kind was found for the
Septuagint or the deuterocanonical books. In 0.1 they can be annotated only
with `Passage` selectors.

**A candidate, looked at 2026-12-25:** bcv-commons/septuagint-numbered-trees
(v0.4, on Hugging Face) gives an identifier to every word of the Septuagint
as the GLAUx corpus has it: 602,157 words in 54 books, among them the books
the Septuagint has beyond the Hebrew Bible, and Daniel in both Greek
versions. An identifier is `3` followed by GLAUx's own number of the word.
What follows is from the dataset's card; the data was not examined here.

- **An identifier does not say where the word stands**, and the numbers do
  not rise with the text everywhere. The canonical order of Appendix A.4 and
  a `Range` (§7.4) rest on the order of the digits, so neither works on
  these identifiers as they are. Book, chapter, verse and place in the verse
  are fields of the dataset.
- Words and sentences have identifiers. There are no word parts and no
  groups inside a sentence.
- Chapters and verses are the Septuagint's own, as GLAUx has them. Ezra and
  Nehemiah are one book. Of Tobit, Susanna and Bel one of GLAUx's two
  versions is there.
- The text is el.wikisource's, which is not a critical edition. Most of the
  grammatical analysis was made by a parser; an anchor does not depend on
  it.
- Licence: CC BY-SA 4.0 (GLAUx's). Whether a share-alike text meets the
  condition for a default base text (§5.2 rule 4) is to be decided.
- The publisher promises never to give an identifier to another word, and
  to publish a table of changes if one must change. How stable GLAUx's own
  numbers are between its releases was not looked into.

Open: whether to register it as a base text, as default or not; a prefix and
an identifier form for Appendix A; the book numbers beyond 66 (A.3) with
their USFM codes; and a rule of order for a text whose identifiers carry
none.

## 6. Textual variants

A textual note is body text in 0.1. A structured form (readings, witnesses by
Gregory-Aland number, relation to the base text) is deferred.

## 7. Figure-of-speech taxonomy

`registries/categories.json` has a short starter list. A full classification
could be built from Bullinger's *Figures of Speech Used in the Bible* (1898,
public domain). No open machine-readable taxonomy of it was found. This is a
content project in its own right; the format only needs the prefix
mechanism.

## 8. Permanent addresses

The namespace is `https://gilyon.org/`. The draft assigns these addresses,
and `tools/build_site.py` lays the files out at them:

| Address | Content |
|---|---|
| `https://gilyon.org/0.1/` | The specification (`/0.1/spec.md` as written) |
| `https://gilyon.org/0.1/schema.json` | Document schema |
| `https://gilyon.org/0.1/manifest.schema.json` | Manifest schema |
| `https://gilyon.org/0.1/bodies.schema.json` | Body-document schema |
| `https://gilyon.org/0.1/catalogue.schema.json` | Catalogue schema |
| `https://gilyon.org/collections/index.json` | The catalogue: its index. Slices are under `lang/`, `publisher/` and `c/` |
| `https://gilyon.org/0.1/context.jsonld` | JSON-LD context |
| `https://gilyon.org/0.1/examples/…` | The examples |
| `https://gilyon.org/registries/<name>.json` | The registries |
| `https://gilyon.org/ns#` | Vocabulary namespace of Gilyon's own terms |
| `https://gilyon.org/collections/` | The catalogue |

Addresses under `/0.1/` belong to this version. The registries are not
versioned by address: entries are added and deprecated, never removed
(§17.3). Whether the site is live is not stated here; check the address.

*Still to decide:* a commitment that the content at a versioned address
never changes once a version is final. Before 1.0 the files under `/0.1/`
change with the draft.

The JSON-LD context is a first draft. The three examples expand to RDF with
it (tested with one processor, PyLD). Its known limits:

- An annotation has no `type` member, so the context alone does not state
  that it is an `oa:Annotation`.
- `target.text` is a local name and stays a string. The mapping to
  `oa:hasSource` with the IRI of the base-text edition (Appendix D) needs
  IRIs for editions, which the registry does not assign yet.
- Category terms, entity identifiers, word identifiers and lexeme
  identifiers stay strings; they are not yet IRIs.
- `check` and `lexemes` are carried as JSON literals.

## 9. Scripture Burrito flavor

The Scripture Burrito specification reserves the flavor types
`parascriptural` and `peripheral` without defining a notes flavor.

*Recommendation:* propose an annotations flavor once two implementations
exist.

## 10. Aramaic

Gilyon allows the prefix `arc:` for Aramaic lexemes beside `hbo:` for Hebrew.
Existing lexeme inventories often tag the whole Hebrew Bible as Hebrew.

*Needed:* a list of which lexeme identifiers are Aramaic, or a decision to
keep one prefix for the whole Hebrew Bible.

## 11. Sub-word anchors in Greek, and characters

Hebrew identifiers reach prefixes and suffixes. Greek identifiers stop at the
word (a crasis form is one word). Character-level anchors are not in 0.1.

## 12. Clause- and phrase-level targets

Gilyon 0.1 expresses a clause as a `Range`. A `Clause` selector would need a
pinned clause layout; deferred.

**A candidate layout, looked at 2026-12-25:** bcv-commons/numbered-trees
(v0.6) and bcv-commons/shared-ids (v0.5), on Hugging Face, both CC BY 4.0,
give an identifier to every sentence and word group of MACULA's trees:
343,650 in the Hebrew Bible and 109,474 in the Greek New Testament.

- **The word identifiers are Gilyon's.** A shared id is one digit for the
  text (`1` for `WLCM`, `2` for `N1904`) and MACULA's own identifier. Every
  word row of both tables was compared with the texts used here: all
  137,779 Greek words and all 469,476 Hebrew word parts have the digits of a
  Gilyon word identifier. Nothing changes for words.
- **A group identifier** is the group's first word in the tree's order, a
  size of three digits and a level of one digit: 16 digits with the text
  digit for Greek, 17 for Hebrew. In the Hebrew Bible every group has
  MACULA's own node identifier. In Greek 101,136 have; 8,338 have an
  identifier made by the publisher with MACULA's rule, which MACULA's would
  replace if it gives these groups one.
- **The words of a group cannot be computed from its identifier.** The first
  word is the first in the tree's order, not always in the text's, and the
  size is a count, not a span. The tables give the first and the last word.
- An identifier is as stable as the tree. The publisher promises never to
  give one to another group, and a table of changes if one must change. The
  trees were made by rules and not checked by a person.
- The Hebrew trees are of the revision pinned here (`47db250b`). The Greek
  are of macula-greek `8423afe4` (2026-07-07), later than release 24.06.17,
  which is registered here. The word identifiers are the same; what else
  differs between the two was not established.

**Proposal.** Keep the target a `Range` or `Words` selector, which every
Consumer can resolve, and let it name the group it stands for:

```json
{ "type": "Range", "ref": "MAT 1:1", "first": "n40001001001", "last": "n40001001008",
  "group": { "layout": "<registered name>", "id": "2400010010010080" } }
```

A sketch, not valid in 0.1; the identifiers are real, and the layout has no
registered name yet. The words govern, as
identifiers govern over `check` (§7.3). A Consumer that has the layout can
tell that the note is about that clause or phrase, show its class and role,
and report a mismatch between the group and the words. One without it loses
nothing.

Open: a registry of layouts with pinned artefacts, as for base texts; whether
a group that is not contiguous needs `Words`; whether a selector of the group
alone, without words, should ever be allowed; and what a new release of the
trees does to the identifiers that documents hold.

## 13. Original languages only (decided)

Gilyon links exclusively to Hebrew, Aramaic and Greek words. A document holds
no position in a translation (spec §1.4). Earlier drafts had selectors for
translation tokens and quoted text, a record of the place where a note
originally stood, alignment declarations and a projection algorithm. All were
removed on 2026-11-27.

Consequences to be aware of:

- A wrong derived anchor cannot be corrected from the document alone. The
  party that derives anchors checks them against the translation before
  publishing.
- An application that only knows a place in a translation (a highlight made
  in a reading app) must find the original-language words before it can
  export to Gilyon.

## 14. Gaps that hold only function words

A method that anchors between content words produces points whose `after` and
`before` are separated by an article or a preposition. In the sense of §7.5
these are gaps, although the position is known as well as it can be. In a
first conversion of 292 notes on Joshua, 16 of 163 two-sided points were
exact.

*To decide:* whether §7.5 should distinguish a gap that holds only function
words.

## 15. Method-specific evidence

`anchoring.detail` is one string. A method may report more: which words it
skipped and why, or a second candidate. Today this goes into an `x-` member.

*To decide:* a registered, method-specific `evidence` member, once two
implementations exchange one (§17.2).

## 16. Pinning a base text between releases

A tool chain may be built from a state of a MACULA dataset that lies between
two tagged releases. §5.2 rule 5 says that `revision` then governs and that
`release` names the latest release the revision contains. The validator
cannot check this.

## 17. Versification of references inside a note

A Scripture reference written in a note follows the numbering of the edition
the note was written for. A converter must know that numbering to produce
correct `links`. Where it is assumed and not verified, the collection's
description should say so.

## 18. A file of a split collection cannot name its collection

Each file is a complete document with its own `id`; only the manifest says
that the files belong together.

*To decide:* an optional `meta.partOf` holding the collection's `id`,
following the collection-and-page pattern of the W3C Web Annotation model.
The header (`meta`, `texts`) is repeated in every file, which is noticeable
for small chapters.

## 19. Note identity in the source

Many publications give their notes no identifier. A converter then has to
make one, and the obvious scheme (book, chapter, verse, ordinal within the
verse) breaks when a later edition inserts or removes a note: identifiers
would be reused for different notes, which §14.2 forbids.

*Needed:* guidance on matching notes across editions by their text, or a
recommendation that publishers assign note identifiers at the source.

## 20. Bodies by language: what is not settled

Version 0.1 keeps the wording in body documents per language (§16.2) and
records the state of each translation (§9.1). Open points:

- **Folder names are not checked against ISO 639-3.** The validator checks
  the form of a folder name, not that `swe` is the code for `sv`. A table of
  codes would be needed.
- **Macrolanguages.** For Chinese, Arabic, Norwegian and others there is a
  macrolanguage code and codes for individual languages. Which one names the
  folder is left to the publisher. *Recommendation:* follow the choice of the
  `bcv-commons/bibles` catalogue for the same language.
- **Comments on relations** of a structure have no address in a body
  document (§16.2 rule 7).
- **Language maps elsewhere.** Titles and link labels stay language maps in
  the annotation document and the manifest. They are short; whether they
  should move to the language folders is open.
- **Partial review.** `languages.<tag>.translation.status` in the manifest is
  a summary (`mixed` when bodies differ). A count per status would tell a
  reader more.
- **Who may review.** "Competent in both languages" is not defined, and the
  format does not record more than one reviewer.
- **The JSON-LD context** does not cover body documents.

## 21. The catalogue

The format is in the draft (§16.4): an index and slices by language,
publisher and collection, with translations published by other parties
listed under the collection they translate (§16.3). The catalogue is kept as
one file per registered publisher, and its entries are read from the
publishers' manifests. The process is proposed in `docs/catalogue.md`. Open:

- The checks have run against local test servers only. Word
  identifiers are looked up only for releases whose file is in
  `registries/base-texts.json` (`artefacts`); for another release the check is
  not made, and the entry does not claim it.
- The cross-origin check covers the manifest, not every file.
- A collection published as anchors only (§16.2 rule 5) declares no
  language, so it appears in no language slice and its source language is
  stated only in its description.
- A collection whose manifest was never reachable has no entry, since its
  identifier is unknown; it appears only in the publisher's state file.
- Who the catalogue admins are, and proof that a delegate acts for a
  publisher (`docs/catalogue.md`).
- The ownership check and the workflows have not run on GitHub yet.
- Whether a third-party translation is listed without the consent of the
  collection's publisher.
- Whether `gilyon.org` should host collections for publishers without a
  server, and what that obliges the operator to do.
- A body document does not record which state of the annotation document it
  was written against. Stale wording is detected per body; a removed
  annotation is only noticed as an entry that matches nothing.

## 22. Reading part of a collection

Added to the draft: a manifest in parts, one part per book or group of books
(§16.1), and rules for placing annotations in chapter files and for finding
the files a passage needs (§16.5). Open:

- No application has been built on these rules. The claim that an
  application following them shows the same annotations as one that loads
  everything is by argument, not by test.
- The validator checks that a file's `ref` contains its targets. It does not
  check that an annotation sits in the file of the chapter where it begins,
  nor that long annotations are kept apart.
- A structure whose units lie in several chapters is fetched whole with the
  chapter where it begins; whether its units should be reachable one at a
  time has not been considered.
- A translation manifest (§16.3) cannot be split into parts yet, so the
  translation of a whole-Bible collection still has one large manifest.
- Parts are one level deep. Whether a part per book is small enough for the
  longest books in many languages has not been measured.
- Body documents follow the files of the annotation documents. A long
  comment on a chapter is fetched with every other note of that chapter.
- Collection files are served to be revalidated on every use. Since the
  manifest states each file's checksum, they could be cached for long
  periods; no rule says so.

## 23. Findings from converting a second source

The notes on Joshua of the unfoldingWord Translation Notes were converted
with `tools/convert_tn.py` (collection `collections/eng_tn/`, removed since): 1,030 notes,
of which 1,005 carry a Hebrew quotation. All 1,005 were resolved to word
identifiers: 998 by comparing letters and vowel points, 7 through a
written/read variant. Nothing below is decided.

- **Written and read forms (ketiv, qere).** The source quotes the written
  form, without vowels; the MACULA text has the form that is read. The seven
  cases were matched by their place among the other quoted words and marked
  `tier` `medium`, `detail` `KETIV`. The specification says nothing about
  which form a word identifier stands for (see also §4).
- **Word parts without an identifier.** Where a preposition hides the
  article, the word table used has a part with no text and a key that is not
  a word identifier of Appendix A. Such a part cannot be anchored. A `Range`
  passes over it without naming it.
- **The anchors are derived, not authored.** The authors of the notes chose
  the Hebrew words themselves, on another edition of the Hebrew text. The
  identifiers were found by software, so the status is `derived`. Whether an
  exact match of a quotation deserves a status of its own between `authored`
  and `derived` is open.
- **`check` on a `Range`** is given for the first and last word only. The
  specification does not say whether it may cover the words in between.
- **The wording quotes a translation.** The notes quote the literal
  translation they were written for, in bold. That is wording inside a body,
  not a position in a translation, so §1.4 is kept; but the notes read best
  beside that translation.
- **Links that are not Scripture references.** The notes link to articles of
  a translation manual and a dictionary with addresses of the form
  `rc://…`. They are left in the wording as they are. The manual article of
  each note is also given as a `category` (`uw:figs-metonymy`). No `links`
  relation was written for them, because the address is not one a browser
  can open.
- **Licence of a conversion.** The source is under CC BY-SA 4.0 with a
  trademark condition for changed copies. The conversion is published as a
  changed copy: under the same licence, with the attribution the source asks
  for, with its changes listed, and without the source's trademark in its
  title. Whether a change of format alone makes a changed copy was not
  settled, and the rights holder has not been asked.
- **Shown in a translation.** With `examples/code/show_in_edition`, Joshua 1,
  6 and 10 placed 176 of 177 notes at words of the Berean Standard Bible.
  This was looked at, not measured against a reference. A note on a
  conjunction or an article lands on the nearest content word (§14).

## 24. Findings from converting cross references and entity data

Two more sources were converted for Joshua: the Treasury of Scripture
Knowledge (`tools/convert_tsk.py`, collection `collections/eng_tsk/`) and the
ACAI entity data (`tools/convert_acai.py`, collection `collections/acai/`, removed since).
One rule of the specification was changed for them; the rest is not decided.

- **An annotation whose content is its links needed a body.** §6.1 required
  a body of everything but a highlight and a structure, while §10.1 says
  that the entity of an `identifying` annotation and the other end of a
  `linking` one are in `links`, and that the category of a `classifying` one
  is in `category`. §6.1 now exempts those three when the links, or the
  category, are present. This is a change to a requirement, made in the
  drafting session and not reviewed. A collection can now have wording for
  some of its annotations only.
- **Words quoted from a translation.** The Treasury hangs its references on
  words of the King James Version. Of 1,240 such groups in Joshua, 1,156 were
  anchored through a machine word alignment of a printing of that version.
  66 quotations are not in the verse of the printing used, and for 18 the
  alignment links nothing. A second witness, the same version tagged with
  Strong's numbers, agrees exactly for 806 anchors, in part for 169 and not
  at all for 139. None of this was measured against anchors chosen by a
  person.
- **A quotation that is only a catchword.** Many groups quote the opening
  words of a clause ("There shall", "I will not") and mean the clause. The
  anchor covers the quoted words only. Most of the 139 disagreements are of
  this kind.
- **The quoted words are kept** in `source.quote`. They are words of a
  translation, without a position in it, so §1.4 is kept; but they are what
  a reader of the Treasury looks for, and the specification has no member
  for them.
- **Licence of anchors found through an alignment.** The Treasury is in the
  public domain. Its anchors here rest on an alignment under CC BY 4.0, so
  the collection is published under CC BY 4.0 with that credit. Whether an
  anchor found through licensed data carries that licence is the same
  question as for the first collection, and is open. The second witness is
  distributed under the GPL; it decided grades, not anchors.
- **One link per reference.** A list such as "Heb 3:5,6; 7:23,24" becomes
  four links, since a reference names one verse or one range (Appendix B).
  Joshua has 5,181. The references follow the verse numbering of the King
  James Version; each link names a reference text with that numbering.
- **Chapter summaries.** The Treasury opens each chapter with a list of its
  sections. Each item is given as an annotation on its verses with the
  section's title as wording. There is no category for a heading or an
  outline, and the structures of §12 have none either.
- **Nothing can be said about an entity itself.** ACAI describes each
  entity, relates entities to each other, gives coordinates, and has labels
  in twenty languages. An annotation needs a target in the text, and an
  entity is not one. The conversion therefore holds the instances only, each
  with the entity's identifier and English label, repeated on every
  instance. A selector for an entity, as `Lexeme` is for a word of the
  dictionary, would give descriptions a place and let them be translated as
  bodies are.
- **Kinds of entity.** `gilyon:entity` has person, place, group and event.
  The source also has deities, animals, plants and objects; they are given
  with a vocabulary of their own (`acai:deity`).
- **Status of anchors taken over.** The instances are marked `authored`,
  because the source names these very words. How the source came to name
  them, by hand or by software, is not known here, and the status does not
  say.
- **Identifiers the pinned text lacks.** Two word identifiers of the source
  are not in the word table used (the hidden article of §23). Their instance
  is anchored to the verse.
- **Greek.** ACAI names New Testament words by the identifiers of MACULA
  Greek SBLGNT; the default Greek base text here is Nestle 1904 (§2). No New
  Testament book was converted.
- **The example script uses a frozen alignment.** `show_in_edition` reads
  bcv-commons/compact-alignments, which gets no further updates. Its
  successor, part-alignments, also links function words, which would remove
  the nearest-content-word step (§14).

## 25. Findings from converting annotations written into a translation

The annotations on Joshua of the Berean Annotated Bible were converted with
`tools/convert_bab.py` (collection `collections/eng_bab/`). The source is the
text of the Berean Standard Bible with 1,827 short annotations written into
it. Nothing below is decided.

- **An alignment made by people.** The publisher of the translation also
  publishes interlinear tables that link its words to the Hebrew. Through
  them 1,803 annotations were anchored. All 658 verses of the annotated
  text, without their marks, were the text the tables were made on. The
  anchors are still `derived`: people made the links, software followed
  them. Where a machine alignment also links the word, the two share a
  Hebrew word in 1,623 of 1,739 cases.
- **Words the translators supplied.** For 24 annotations the tables link
  nothing to the word, often because the translation supplies it (the name
  of a tribe where the Hebrew has a pronoun). A machine alignment gave an
  anchor for 15 of them, graded `low`; of those looked at, more were wrong
  than right. Nine stay at the verse.
- **The extent of an annotation is not stated.** The source puts a mark
  after a word. It may be about that word (the meaning of a name) or about a
  phrase (another rendering of a clause). The anchor covers the word before
  the mark. A `Point` after that word would claim less; `Words` was chosen
  because most marks are about one word.
- **A mark put after the wrong word.** In "Joshua also (YHWH saves)" the
  meaning of the name follows "also". The anchor follows the source.
- **Kinds of note without a category.** The meaning of a name and the
  Hebrew word behind a rendering are both given as `gilyon:note/literal`,
  an emphasis as `gilyon:note/alternative`, a measurement as
  `gilyon:note/background`. `source.mark` keeps the source's own five
  kinds. Which of them was meant for a round bracket was decided by whether
  the word before it is capitalised.
- **Identifiers follow the order in the source.** An annotation is named by
  its verse and its number in the verse. The source calls itself an early
  draft; when it adds an annotation, the later ones of that verse change
  their identifier (see §19).
- **A mark derivable from the base text was left out.** The source marks
  every plural "you". The Hebrew word says as much, so these 250 marks were
  not converted.

## 26. Findings from converting datasets stated on the Hebrew words

Four bcv-commons datasets were converted for Joshua with
a converter: who speaks which words, who a speech is said to, who or what a
word refers to, and facts about passages. All four give MACULA word
identifiers themselves. These collections were withdrawn and removed on
2026-12-15, when the adapter (§27) could read the datasets for the whole Bible;
the findings stand. Nothing below is decided.

- **A quotation inside a quotation has no relation in the format.** The
  inner quotation names the outer one in `source.parent`, which no Consumer
  is told to read. `links` has no relation for "inside this annotation", and
  a structure (§12 of the specification) needs a category of
  `gilyon:structure`. In one of the 26 nested quotations of Joshua (20:2-6)
  the source lets the inner one end one word part after the outer one.
- **A link from one collection to an annotation of another.** A passage fact
  about a speech links to that speech in the speaker collection by `about`
  and the annotation's identifier as `url`. Nothing says that such an
  address is an annotation identifier, or in which collection to look for
  it. The two collections must be read together and can go out of step.
- **The same speeches in three collections.** The ACAI collection already
  holds speeches with their speakers, from the same first source. The
  speaker collection has later corrections and the nesting; the addressee
  collection repeats its spans. Whether one collection should hold the spans
  and the others refer to them is open (see the point above).
- **Status of an anchor that a source derived.** The speeches come from the
  quotation marks of translations, carried to the Hebrew through an
  alignment and then corrected by rule. They are given as `derived`, with
  the dataset's address as `method`, though the conversion itself derived
  nothing. For the ACAI collection the same kind of data was given as
  `authored`. The two should agree.
- **A label that is a description, not a name.** At a reader's request,
  every speaker and hearer link in the speaker and addressee collections
  has an English label: ACAI's name of the entity where it has one,
  otherwise the MACULA glosses of the words that name the speaker or hearer
  ('the officers of the people', 'the half of the tribe of Manasseh').
  Which kind a label is goes in an extension member, `x-labelBasis`
  (`acai` or `gloss`), so a reader can show a gloss differently. The format
  has no member for it. Some glosses are poor labels where the source's
  naming words are odd ('land', 'our', 'are the names his daughters').
- **Names in other languages.** An application can find a speaker's or
  hearer's name in the translation it shows, through the words that name
  them and the alignment (`examples/code/js/speakers_in_edition.mjs`): 189 of
  211 names in Joshua in an Indonesian edition. The rest, and applications
  without an alignment, would need labels per language. The format has
  language maps for labels but no way to publish them apart from the
  annotations, as it does for bodies (§16.2), nor a translation status for
  a label.
- **One identity for a speaker in both collections.** The speaker collection
  now also names the speaker by entity code and ACAI identifier, as the
  addressee collection does, where the Entity mentions dataset joins the
  speaker layer's character to one entity. Of the 84 speeches with a
  speaker entity in both, all 84 agree. ACAI's names are added to a
  collection licensed CC BY 4.0, while ACAI is CC BY-SA 4.0. Names of
  persons are taken to be facts, not a substantial part of ACAI's data; not
  checked with anyone.
- **A fact whose content is a code.** A passage fact is `classifying`, and
  its category is the source's own kind and code (`pf:force/fc.imp`). The
  English meaning is in a table of the source, outside the collection. A
  Consumer that does not know the vocabulary can show nothing. Whether a
  vocabulary should be publishable with its labels, as a file of the
  collection, is open.
- **Values that have no member.** The number of a hearer, the relation of
  speaker to hearer, the lemma of an introducing verb, the words a grammar
  rule read and the route by which an entity was found are all in `source`,
  as with earlier conversions. `source` was meant for a citation.
- **Licence per annotation.** The passage facts are CC BY-SA 4.0 as a whole,
  and two thirds of them are CC BY 4.0 on their own. Those say so in their
  own `license`. Nothing says whether a Consumer may take such annotations
  out of a share-alike collection under the wider licence.
- **Entities named by codes only.** Two of the sources name entities by
  neutral codes without labels, on purpose. The conversion adds the ACAI
  identifier and English label where the words both sources link agree on
  one entity (483 of 524 entities in Joshua). For the others, and for the
  common nouns that stand for a hearer, there is at most a Hebrew lemma. The
  lemma list of some much-named entities (Moses, Joshua) is empty in the
  source.
- **Identifiers made from position.** The passage facts' own identifiers are
  running numbers, so the conversion names a fact by its kind, its code and
  its first word. A fact whose first word changes in a later release gets a
  new identifier (see §19).
- **A doubtful fact was converted as it stands.** The one `cue` fact in
  Joshua marks the name Evi (13:21) as a cry of woe, by its lemma.

## 27. Findings from converting notes where they are read

An adapter (`adapters/js/aquifer.mjs`) converts the notes of Bible Aquifer
in the application, and an anchor table gives some of them word anchors
(`adapters/README.md`). Nothing below is decided.

- **A translation whose making is not stated.** Aquifer gives a review
  level per note and does not say whether a translation was made by a
  person or by software. Since 2026-12-15 `translation.status` has the value
  `unstated` for that (§9.1), and the adapter uses it, without a
  `sourceDigest`: which state of the English was translated is not known
  either, so such a translation is never found stale. Not reviewed.
- **The join of an anchor table is a convention.** The table is a collection
  with anchors only, and the adapter makes annotations with the same
  identifiers. The digest of the wording an anchor was made on is in an
  extension member, `x-anchoredOn`. The specification knows wording
  published apart from anchors (§16.2) but not anchors made for wording
  that another party serves in another format, nor a digest on an anchor.
- **Checksums of a conversion.** The manifest of an adapted collection has
  the SHA-256 of files that exist only in memory. Nothing in it pins the
  publisher's data; the revision asked for is in `meta.source.url`.
- **Identifiers under a name nobody serves.** Adapted annotations are named
  `https://gilyon.org/adapted/aquifer/<resource>/a/<id>`, so that two
  applications give a note the same identifier. Nothing is published at
  that address.
- **An adapted source in the catalogue.** Since 2026-12-15 the catalogue lists
  such sources apart from collections, by the name of a registered adapter
  (§16.4). An entry can name the anchor tables that go with its source
  (`anchors`). Open: the numbers are for all books together; and the adapters registered
  are in JavaScript, so a reader in another language has to write its own.
- **Verse numbering.** Aquifer's references are taken to be in the English
  numbering, for both resources tried. The source does not say.
- **What was matched.** Of the 1,004 verse notes of Aquifer's Translation
  Notes on Joshua, 990 were matched to the note of the same wording in the
  collection that has the anchors; 8 have a twin in their verse, 3 have no
  counterpart and 3 were dropped because the Hebrew words Aquifer prints
  are not the anchored ones. Besides English, Aquifer has the notes of Joshua
  in five languages: Arabic, Hindi and Portuguese (1,002 notes each), and
  in part French (168) and Chinese (25).
- **The study notes have no word anchors.** Each opens with words quoted
  from a translation that is not open, so there is no alignment to follow.

- **An index for a source that has none.** ACAI keeps one file per entity and
  no list by book. `adapters/acai-index.json` (identifiers and chapter
  numbers) is made here so that a reader can find the files it needs. It is
  the one piece of generated data an adapter depends on; a list kept by ACAI
  itself would make it unnecessary. Not yet proposed to ACAI.
- **Two Greek editions.** ACAI's New Testament words are those of SBLGNT,
  while the other collections are on Nestle 1904. Of ACAI's 84,208 word
  identifiers, 8,796 name another word in Nestle 1904, so the two cannot be
  joined by identifier. No mapping between the editions is registered.
- **The same notes twice.** `collections/eng_tn/` and `collections/acai/` held
  for Joshua what the adapters read for every book, under other identifiers.
  Both were withdrawn and removed on 2026-12-15 in favour of the
  adapters. The links of `collections/anchors_aquifer_tn/` to the notes of the
  first lead nowhere now. An application that stored an identifier of either finds nothing
  under it in the adapted collection.
- **A quotation in another edition's spelling.** 1,110 New Testament notes of
  unfoldingWord quote Greek that Nestle 1904 does not have in that form. They
  stay at their verses.

- **Two identifiers for one quotation.** The bcv-commons adapter
  (`adapters/js/bcv.mjs`) names a quotation under
  `https://gilyon.org/adapted/bcv/`; the converted collection of Joshua,
  removed since, named it under `https://gilyon.org/collections/speakers/`.
  An application that stored the second finds nothing under it now.
  Whether an adapter should mint the identifiers of a published collection
  of the same data is open.
- **No English in the data, a name in the translation.** The bcv-commons
  datasets carry no English on purpose, and the adapter adds none. A reader
  names a speaker or hearer as the translation it shows does, through the
  word alignment (`examples/code/js/speakers_in_edition.mjs`). In Joshua, read
  in an Indonesian translation, 189 of 211 names come from the translation.
  For 18 of the other 22, mostly hearers that are common nouns or pronouns
  ('them', 'the men') whose words the alignment does not render, the example
  shows the commonest rendering of the Hebrew noun in the Bibles of that
  language (bcv-commons/lexeme-alignments, in lower case). Four get no name.
- **A hearer that is a verb.** The Addressees dataset gives the hearer of
  Ruth 1:20 as `lemma:1949`, the verb of "the whole town was stirred", not
  a noun for the women spoken to. A reader that names such a hearer by the
  lemma shows the verb ('gempar' in Indonesian). Not yet reported to the
  dataset's maintainers.

- **What the word check found.** On 2026-12-15 every word identifier in the
  collections here was found in the pinned texts. Two `check` values of
  `collections/eng_tn/` (removed since), and the same two in its anchor table
  (`o060160030021`, `o060240220051`), have a meteg where the pinned text has
  an accent. The anchors were right; the values in the table were corrected
  on 2026-12-16.
  In the Greek text 30 of the words unfoldingWord's notes are placed on differ
  from the word form read elsewhere, in those looked at by a dash or a letter beside one (`n49005009001`); which
  file is at fault has not been looked into.

## 28. An ordered series, and notes that belong to no passage

Raised 2026-12-23 by one case: the narration of a video series in which
presenters tell the Bible story and read passages in between, to be published
as notes and translated into many languages. Nothing here is part of the
draft.

**What fits already.** A segment of narration that explains a passage is an
ordinary annotation with a `Passage` target. Its moment in the video can be
given in `source.url` with a media fragment (`#t=193,237`), and each language
is a set of body documents or a translation manifest (§16.3).

**What does not fit.**

- *A segment with no passage* (an opening, an appeal to the viewer). Every
  annotation must have a target (§6.1). To target the nearest verse, or
  everything the episode covers, would claim that the segment is about it.
- *The order of the series.* Annotations are listed in the order of the base
  text (§6.3) and filed by chapter (§16.5), while an episode moves between
  books. `sequence` (§6.1) orders only annotations at one point, and a
  structure (§12) divides one stretch of text into units in text order.

**Proposal: a sequence document**, one per episode, that lists everything in
the order in which it is heard. A sketch with invented values, not valid in
0.1:

```json
{
  "id": "https://example.org/narration/ep02",
  "type": "sequence",
  "media": "https://example.org/video/ep02",
  "items": [
    { "id": "s01", "start": 50,  "end": 76,  "segment": "opening" },
    { "id": "s02", "start": 178, "end": 214, "annotation": "https://example.org/narration/ep02/s02" },
    { "id": "s03", "start": 214, "end": 239, "passage": "GEN 2:7" }
  ]
}
```

An item is one of three kinds:

- **a reading** (`passage`): only the reference. The words come from the Bible
  the reader has chosen;
- **a note on a passage** (`annotation`): a pointer to an ordinary annotation,
  which is also shown beside the text;
- **a free segment** (`segment`): text that belongs to no passage. Its wording
  is kept by language, as other bodies are.

A free segment has its place from its position in the list: after the note on
one passage and before the reading of the next. That is a fact about the
series, and nobody has to claim that the segment is about either passage. An
application that shows the Bible text shows only the annotations, with a link
to their moment in the video. One that shows the episode shows the whole list.

**Why not make the video a target, with a time as its selector?** Gilyon links
only to original-language texts (§13 above). In a sequence the times describe
the items of the list and are not anchors of annotations, so that rule stands.

The same document could serve an audio series, a reading plan or a guided
study; `media`, `start` and `end` would then be optional.

Open:

- Whether this belongs in Gilyon at all, or in a separate format that points
  to Gilyon annotations.
- How the wording of a free segment is stored and translated. Body documents
  (§16.2) name annotations, and a free segment is not one.
- The versification of `passage`, and a reading of part of a verse
  (`EXO 2:10a`): the syntax of Appendix B allows it, but a `Passage` selects
  whole verses.
- A recording of a translation being read. Times in it come close to
  positions in a translation, which a document must not carry (§1.4).
- How a manifest and the catalogue list such documents, and how an annotation
  leads back to the series it is part of.
- Existing formats for timed or ordered media have not been compared.

Recommendation: do not add it on the strength of one case. Try it on one
episode first, and look for a second use, such as a reading plan. Until then
the episode and the position in it can be kept in an extension member
(§17.2), and segments with no passage stay out of the collection.

## 29. Not yet verified

- The status of the USFM Scripture Referencing Standard: its file says 1.0,
  its roadmap says "In Discussion".
- Whether a JSON Schema release newer than 2020-12 is final.
- The examples and the specification have not been reviewed outside the
  bcv-commons team.
