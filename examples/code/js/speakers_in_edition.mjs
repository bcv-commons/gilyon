#!/usr/bin/env node
// Name who speaks to whom in a chapter, in the words of a Bible translation.
// No dependencies: built-in fetch() and Web Crypto (Node 20+ or a browser), and the copy of
// verse-text beside this file.
//
// The speaker and addressee collections name a speaker or hearer by the Hebrew (or Greek) words of the
// text that name them, and by an entity. This example finds the name in the translation being
// read, through its word alignment, so the speaker is called
// what that translation calls them (Yosua, Josua, Josué ...):
//
//   1. the words that name the speaker in this speech, as the translation renders them;
//   2. for a named person or group: how the translation renders the names of the same entity in
//      the chapter (entity mention collection), so that a speaker or hearer named only by a
//      pronoun ('to him') is still called by name;
//   3. otherwise a label of the collection in the language asked for;
//   4. otherwise the commonest rendering of the Hebrew or Greek lexeme in the Bibles of the translation's
//      language (bcv-commons/lexeme-alignments, `iso=<iso>/top.json`): for a hearer that is a common
//      noun, the noun the Addressees dataset names ('the men'), else the lexemes of the words that
//      name them;
//   5. otherwise the Hebrew or Greek word, marked as such. No English is used unless asked for.
//
// Usage:
//     node speakers_in_edition.mjs <BOOK> <chapter> [options]
//     node speakers_in_edition.mjs JOS 9 --helloao ind_ayt --alignment ind_ayt --iso ind
//
// Options: --helloao, --alignment, --iso, --scheme as in show_in_edition.mjs (default: the
// Berean Standard Bible); --language TAG for labels where the translation gives no name;
// --speakers, --addressees, --mentions to read the collections from other addresses. bcv:speakers,
// bcv:addressees and bcv:entities read the bcv-commons datasets themselves, for any book of the Hebrew
// Bible or the New Testament (adapters/js/bcv.mjs); --bcv sets all three.
import { tokenizeWritten } from './verse_text/tokenize_written.js';
import * as gilyon from './gilyon.mjs';
import { alignment, baseChapters, chapterFingerprint, chapterText, editionPlace, verseMap } from './show_in_edition.mjs';

const COLLECTIONS = 'https://gilyon.org/collections/';
const GLOSSES = 'https://huggingface.co/datasets/bcv-commons/lexeme-alignments/resolve/main/iso={}/top.json';

/** Lexeme ('hbo:0376') -> the commonest rendering in the Bibles of this language; empty if there are none. */
async function lexemeGlosses(iso) {
  try {
    const top = await gilyon.getJson(GLOSSES.replace('{}', iso));
    return new Map(Object.entries(top.lexemes).filter(([, r]) => r.length).map(([lx, r]) => [lx, r[0][0]]));
  } catch {                                                   // no table for this language
    return new Map();
  }
}

/** The renderings of these lexemes, joined; null where one has none. */
function gloss(lexemes, glosses) {
  const out = [];
  for (const lx of lexemes) {
    if (!glosses.has(lx)) return null;
    if (!out.includes(glosses.get(lx))) out.push(glosses.get(lx));
  }
  return out.join(' ') || null;
}

/** Token position -> [start, end] in the verse text, for the tokens the alignment counts. */
function tokenSpans(verse) {
  const spans = new Map();
  let pos = 0;
  tokenizeWritten(verse).every((token, i) => {
    const at = verse.indexOf(token, pos);
    if (at < 0) return false;
    spans.set(i, [at, at + token.length]);
    pos = at + token.length;
    return true;
  });
  return spans;
}

/** The translation's words for these Hebrew words, or null where the alignment has none. */
function rendered(wordIds, ctx) {
  const byVerse = new Map();
  for (const w of wordIds) {
    const [c, v] = gilyon.wordPlace(w);
    const positions = ctx.aligned.get(`${c}:${v}`)?.words.get(w.slice(1)) || [];
    const key = `${c}:${v}`;
    if (!byVerse.has(key)) byVerse.set(key, new Set());
    for (const p of positions) byVerse.get(key).add(p);
  }
  const out = [];
  for (const [key, set] of byVerse) {
    const [c, v] = editionPlace(ctx.vmap, ctx.book, ...key.split(':').map(Number));
    if (!set.size || !ctx.verses.has(v)) continue;
    const verse = ctx.verses.get(v), spans = tokenSpans(verse);
    const groups = [];                                        // runs of positions at most 3 tokens apart
    for (const p of [...set].sort((a, b) => a - b)) {
      if (groups.length && p - groups[groups.length - 1][1] <= 4) groups[groups.length - 1][1] = p;
      else groups.push([p, p]);
    }
    for (const [first, last] of groups) {                     // the text itself, so 'Orang-orang' keeps its hyphen
      if (spans.has(first) && spans.has(last)) out.push(verse.slice(spans.get(first)[0], spans.get(last)[1]));
    }
  }
  return out.join(' ').replace(/^[\s,.;:“”"']+|[\s,.;:“”"']+$/g, '') || null;
}

/** The collection's own label in the language asked for. -> [text, basis] or null. */
function label(link, language) {
  const labels = link.label || {};
  if (language && labels[language]) return [labels[language], 'label'];
  return null;
}

/** -> [name, where it comes from] for the speaker or hearer of one speech. */
function name(allLinks, rel, ctx, noun = null) {
  const links = allLinks.filter((ln) => ln.rel === rel);
  const words = links.find((ln) => ln.target?.selector?.type === 'Words');
  const entity = links.find((ln) => (ln.entity || '').startsWith('bcv-entity:'))?.entity;
  const named = links.some((ln) => ln['x-labelBasis'] === 'acai' || ln['x-named']);   // a person or group with a name
  const pronoun = ['pronominal', 'subject'].includes(words?.['x-kind']);   // 'to her': not a name
  const here = words && !pronoun ? rendered(words.target.selector.words, ctx) : null;
  if (ctx.mentions.has(entity) && (named || !here)) {
    const seen = new Map();
    for (const w of ctx.mentions.get(entity)) {
      const r = rendered([w], ctx);
      if (r) seen.set(r, (seen.get(r) || 0) + 1);
    }
    if (seen.size) {                                          // the most frequent; the first seen on a tie
      const best = [...seen].reduce((a, b) => (b[1] > a[1] ? b : a))[0];
      return [best, "edition, the entity's name in this chapter"];
    }
  }
  if (here) return [here, 'edition, the words that name them here'];
  for (const ln of links) {
    const found = label(ln, ctx.language);
    if (found) return found;
  }
  const greek = NEW_TESTAMENT.has(ctx.book), original = greek ? 'Greek' : 'Hebrew';
  const candidates = [];
  if (noun && (greek ? /^\d/ : /^\d{4}/).test(noun.slice(6))) {
    candidates.push([`${greek ? 'grc' : 'hbo'}:${noun.slice(6)}`]);     // 'lemma:0376': the noun the hearer is
  }
  if (words) candidates.push(Object.values(words.target.selector.lexemes || {}));
  for (const lexemes of candidates) {
    const found = lexemes.length ? gloss(lexemes, ctx.glosses) : null;
    if (found) return [found, `commonest rendering of the ${original} word in this language`];
  }
  for (const ln of links) for (const tag of ['hbo', 'arc', 'grc']) if (ln.label?.[tag]) return [ln.label[tag], original];
  const check = words?.target.selector.check;               // the Hebrew or Greek words themselves
  if (check) return [Object.values(check).join(' '), original];
  return ['?', 'no name'];
}


const NEW_TESTAMENT = new Set('MAT MRK LUK JHN ACT ROM 1CO 2CO GAL EPH PHP COL 1TH 2TH 1TI 2TI TIT PHM HEB JAS 1PE 2PE 1JN 2JN 3JN JUD REV'.split(' '));
// ---------------------------------------------------------------- command line

const opt = { helloao: 'BSB', alignment: 'eng_BSB', iso: 'eng', scheme: 'eng', language: null,
  speakers: COLLECTIONS + 'speakers/manifest.json', addressees: COLLECTIONS + 'addressees/manifest.json',
  mentions: COLLECTIONS + 'entity_mentions/manifest.json' };
const positional = [];
const argv = process.argv.slice(2);
for (let i = 0; i < argv.length; i++) {
  if (argv[i] === '--bcv') opt.bcv = true;
  else if (argv[i].startsWith('--')) opt[argv[i].slice(2)] = argv[++i];
  else positional.push(argv[i]);
}
if ('bcv' in opt) Object.assign(opt, { speakers: 'bcv:speakers', addressees: 'bcv:addressees', mentions: 'bcv:entities' });
if (positional.length < 2) {
  console.error('usage: speakers_in_edition.mjs <BOOK> <chapter> [--helloao ID] [--alignment NAME] [--iso CODE] [--scheme NAME] [--language TAG]');
  process.exit(1);
}
const book = positional[0], chapter = Number(positional[1]);

const verses = await chapterText(opt.helloao, book, chapter);
const { aligned, message } = await alignment(opt.iso, opt.alignment, book, chapter, await chapterFingerprint(verses));
const vmap = await verseMap(opt.scheme);
const chapters = baseChapters(vmap, book, chapter);
const read = async (name) => {                                // a manifest, or bcv:speakers, bcv:addressees, bcv:entities
  const c = await gilyon.adapted(name, book);
  return (await gilyon.chapter(c.manifestUrl, book, chapters, null, c.read)).annotations;
};
const [speeches, heard, named] = await Promise.all([read(opt.speakers), read(opt.addressees), read(opt.mentions)]);
const hearers = new Map(heard.map((ann) => [ann.source.quotation, { links: ann.links, noun: ann.source.addressee }]));
const mentions = new Map();                                   // entity -> the words that name it (not pronouns)
for (const ann of named) {
  if (ann.source?.kind !== 'explicit') continue;
  for (const ln of ann.links) {
    if (!ln.entity.startsWith('bcv-entity:')) continue;
    if (!mentions.has(ln.entity)) mentions.set(ln.entity, []);
    mentions.get(ln.entity).push(...ann.target.selector.words);
  }
}
const ctx = { aligned, verses, vmap, book, mentions, language: opt.language, glosses: await lexemeGlosses(opt.iso) };

console.log(`${book} ${chapter} in ${opt.helloao}: who speaks to whom`);
console.log(`Alignment: bcv-commons/compact-alignments (${opt.alignment}); ${message}\n`);
const sources = new Map();
const count = (k) => sources.set(k, (sources.get(k) || 0) + 1);
for (const ann of speeches) {
  const q = ann.source.quotation;
  const [speaker, sFrom] = name(ann.links || [], 'speaker', ctx);
  const [hearer, hFrom] = hearers.has(q) ? name(hearers.get(q).links, 'addressee', ctx, hearers.get(q).noun) : ['', ''];
  count(sFrom);
  if (hFrom) count(hFrom);
  const indent = '  '.repeat((ann.source.level || 1) - 1);
  console.log(`${ann.target.selector.ref.padEnd(14)} ${indent}${hearer ? `${speaker} → ${hearer}` : speaker}`);
  console.log(`${''.padEnd(14)} ${indent}   [${sFrom}${hFrom ? '; ' + hFrom : ''}]`);
}
console.log('\nNames from: ' + [...sources].sort((a, b) => b[1] - a[1]).map(([k, n]) => `${k} ${n}`).join('; '));
