// ACAI -> Gilyon, converted where it is read (Node 20+ or a browser, no dependencies).
//
// ACAI (github.com/BibleAquifer/ACAI) names the people, places, groups and other entities of the Bible
// and says, by MACULA word identifier, where each is named, referred to by a pronoun, the subject of a
// verb, or speaking. This module reads its records where they are published and gives back a Gilyon
// collection for one book, in memory: a manifest and one annotation document per chapter, without body
// documents (spec section 16). Nothing is stored or republished.
//
//   load({ book, chapters, languages, revision, index })    fetch and convert
//   convert({ book, chapters, records, languages })         convert what was fetched (no network)
//   reader(collection)                                      a read function for a Gilyon reader
//
// ACAI has one file per entity and none per passage. Which entities a chapter has is looked up in an
// index: identifiers and chapter numbers only, made by tools/build_acai_index.py. The records themselves
// are ACAI's current ones; an entity that ACAI added to a passage after the index was made is missed
// until the index is made again (`report.indexRevision` says which state it knows).
//
// The Old Testament identifiers are those of MACULA Hebrew. Those of the New Testament are of MACULA's
// SBLGNT, not of the Nestle 1904 text most Gilyon collections use: the same identifier can be another
// word there (spec 5.2), and the collections say which text they are on.
//
// The module refuses input that is not in the shape it knows (AcaiFormatError).

export const VERSION = '0.1';
export const RAW = 'https://raw.githubusercontent.com/BibleAquifer/ACAI';
export const HOME = 'https://gilyon.org/adapted/acai';      // identifiers only; nothing is served there
export const INDEX = 'https://gilyon.org/adapters/acai-index.json';

const OT = ('GEN EXO LEV NUM DEU JOS JDG RUT 1SA 2SA 1KI 2KI 1CH 2CH EZR NEH EST JOB PSA PRO ECC SNG ISA JER LAM '
  + 'EZK DAN HOS JOL AMO OBA JON MIC NAM HAB ZEP HAG ZEC MAL').split(' ');
const NT = ('MAT MRK LUK JHN ACT ROM 1CO 2CO GAL EPH PHP COL 1TH 2TH 1TI 2TI TIT PHM HEB JAS 1PE 2PE 1JN 2JN 3JN '
  + 'JUD REV').split(' ');

/** The base texts of ACAI's word identifiers (registries/base-texts.json). */
export const TEXTS = {
  heb: { role: 'base', edition: 'WLCM', release: '26.04.13', revision: '47db250bd55d0d8577f2a94fba114ef16c35b23c' },
  grc: { role: 'base', edition: 'SBLGNT', release: '24.06.17' },
};

export const DATASETS = { entities: { title: 'ACAI: people, places and other entities', license: 'CC-BY-SA-4.0' } };
const ATTRIBUTION = 'ACAI Biblical Entity Data, copyright 2025 Mission Mutual, CC BY-SA 4.0, github.com/BibleAquifer/ACAI.';

/** ACAI's types: the folder of their records and the Gilyon category. Its key terms are not read: the
 *  source says they rest on data used by permission. */
const TYPES = {
  person: ['people', 'gilyon:entity/person'], place: ['places', 'gilyon:entity/place'],
  group: ['groups', 'gilyon:entity/group'], deity: ['deities', 'acai:deity'], fauna: ['fauna', 'acai:fauna'],
  flora: ['flora', 'acai:flora'], realia: ['realia', 'acai:realia'],
};
const FIELDS = { explicit_instances: 'e', pronominal_referents: 'p', subject_referents: 's', speeches: 'q' };

/** ACAI's language codes as BCP 47 tags. */
const TAGS = { eng: 'en', arb: 'ar', bis: 'bi', zhs: 'zh-Hans', zht: 'zh-Hant', fas: 'fa', fra: 'fr', guj: 'gu', hau: 'ha',
  hin: 'hi', ibo: 'ig', ind: 'id', nep: 'ne', por: 'pt', rus: 'ru', spa: 'es', swh: 'sw', vie: 'vi' };

/** Identifiers ACAI uses that the pinned texts do not have (checked with tools/validate.py --words).
 *  An instance with one of them is placed at its verse, unresolved. */
export const NOT_IN_TEXT = new Set(('o020020130103 o060010120014 o060010120024 o070160020013 o080020040063 o090020150103 o110130200112 '
  + 'o140050130043 o140050130054 o150050030102 o160020160094 o160020160104 o160020160114 o160020160124 '
  + 'o190730030033 o270080130083 o380070020042 o380070020052').split(' '));

export class AcaiFormatError extends Error {
  constructor(message, problems = []) {
    super(`${message}${problems.length ? ': ' + problems.slice(0, 5).join('; ') : ''}`);
    this.name = 'AcaiFormatError';
    this.problems = problems;
  }
}

// ---------------------------------------------------------------- small tools

const nfc = (s) => s.normalize('NFC');

export async function sha256(bytes) {
  const digest = await crypto.subtle.digest('SHA-256', bytes);
  return Array.from(new Uint8Array(digest), (b) => b.toString(16).padStart(2, '0')).join('');
}

const serialise = (obj) => new TextEncoder().encode(JSON.stringify(obj, null, 1) + '\n');

function corpus(book) {
  const ot = OT.indexOf(book), nt = NT.indexOf(book);
  if (ot >= 0) return { text: 'heb', source: 'wlc', prefix: 'o' + String(ot + 1).padStart(2, '0'), word: /^o\d{12}$/ };
  if (nt >= 0) return { text: 'grc', source: 'SBLGNT', prefix: 'n' + String(nt + 40), word: /^n\d{11}$/ };
  return null;
}

const place = (word) => [Number(word.slice(3, 6)), Number(word.slice(6, 9))];

/** 'JOS 20:2-6' for the words from `first` to `last`. */
export function reference(book, first, last = first) {
  const [c1, v1] = place(first), [c2, v2] = place(last);
  if (c1 === c2) return v1 === v2 ? `${book} ${c1}:${v1}` : `${book} ${c1}:${v1}-${v2}`;
  return `${book} ${c1}:${v1}-${c2}:${v2}`;
}

/** Where the record of an entity is, or null for a type that is not read. */
export function recordUrl(id, revision = 'main') {
  const at = id.indexOf(':'), type = TYPES[id.slice(0, at)];
  return type ? `${RAW}/${revision}/${type[0]}/json/${encodeURIComponent(id.slice(at + 1))}.json` : null;
}

/** The entities an index names for a book, or for some of its chapters.
 *  index: {revision, books: {JOS: {'person:Rahab': [2, 6], ...}}} */
export function entitiesOf(index, book, chapters = null) {
  const books = index?.books;
  if (!books) throw new AcaiFormatError('not an index of ACAI entities');
  return Object.entries(books[book] || {})
    .filter(([, where]) => !chapters || where.some((c) => chapters.includes(c))).map(([id]) => id).sort();
}

/** What is needed of a record: its names and, per text, its instances. */
function slim(record, url) {
  const bad = [];
  if (!/^[a-z]+:\S+$/.test(record?.id || '')) bad.push('id');
  if (record?.id !== record?.primary_id) bad.push('not a primary record');
  const instances = {};
  for (const [field, code] of Object.entries(FIELDS)) {
    for (const [source, list] of Object.entries(record?.[field] || {})) {
      if (!Array.isArray(list)) { bad.push(`${field}.${source}`); continue; }
      for (const x of list) {
        let words = code === 'q' ? x?.words : x;
        if (Array.isArray(words)) words = words.filter((w) => !/^o\d{12}[א-ת]$/.test(w));   // an article hidden in a preposition: no word identifier (Appendix A)
        if (!Array.isArray(words) || !words.every((w) => /^[on]\d{11,12}$/.test(w))) { bad.push(`${field}.${source}: words`); break; }
        if (words.length) (instances[source] ||= []).push({ field, code, words: [...new Set(words)].sort(), ...(x.quote_type ? { quoteType: x.quote_type } : {}) });
      }
    }
  }
  if (bad.length) throw new AcaiFormatError(`${url || record?.id}: not in the form this adapter knows`, bad);
  const labels = {};
  for (const [code, v] of Object.entries(record.localizations || {})) if (v?.preferred_label) labels[code] = nfc(v.preferred_label);
  return { id: record.id, labels, instances };
}

// ---------------------------------------------------------------- conversion

/** Convert one book.
 *  records    the ACAI records (parsed JSON) of the entities in the book. Records of other entities do no harm.
 *  chapters   [1, 2]: only instances that begin in these chapters; default the whole book.
 *  languages  ACAI's codes of the languages to give an entity's name in; default English, as ACAI's own.
 *  revision   the revision the records were read at, for the record.
 *  -> collection {id, manifestUrl, manifest, files: Map(path -> object), bytes: Map(path -> Uint8Array), report} */
export async function convert({ book, chapters = null, records, languages = ['eng'], revision = 'main' }) {
  const c = corpus(book);
  if (!c) throw new Error(`no such book: ${book}`);
  const report = { annotations: 0, entities: 0, repeated: 0, unresolved: [] };
  const byChapter = new Map(), entities = new Set(), ids = new Map();
  const list = records.map((r) => (r.instances ? r : slim(r)));
  for (const r of list) {
    const [type, name] = [r.id.slice(0, r.id.indexOf(':')), r.id.slice(r.id.indexOf(':') + 1)];
    if (!TYPES[type]) continue;
    const label = Object.fromEntries(languages.filter((l) => r.labels[l]).map((l) => [TAGS[l] || l, r.labels[l]]));
    for (const x of r.instances[c.source] || []) {
      const { words } = x, first = words[0], last = words.at(-1);
      if (!first.startsWith(c.prefix)) continue;
      const [chapter] = place(first);
      if (chapters && !chapters.includes(chapter)) continue;
      if (!words.every((w) => c.word.test(w) && w.startsWith(c.prefix))) throw new AcaiFormatError(`${r.id}: words of two books in one instance`, words);
      // named by its first word; of two instances that begin with one word the longer names its last word too
      const short = `${HOME}/a/${type}.${encodeURIComponent(name)}.${x.code}.${first}`, key = words.join(' ');
      const others = ids.get(short) || new Map();
      ids.set(short, others);
      if (others.has(key)) { report.repeated += 1; continue; }
      const speech = x.code === 'q';
      const link = { rel: speech ? 'speaker' : 'denotes', entity: 'acai:' + r.id, ...(Object.keys(label).length ? { label } : {}) };
      const known = words.filter((w) => !NOT_IN_TEXT.has(w));
      const whole = known.length === words.length || (speech && known.length > 0);   // a speech keeps its other words
      const selector = whole ? { type: 'Words', ref: reference(book, known[0], known.at(-1)), words: known }
        : { type: 'Passage', ref: reference(book, first, last) };
      const annotation = { id: short, motivation: speech ? 'classifying' : 'identifying',
        category: [speech ? 'gilyon:discourse/quotation' : TYPES[type][1]],
        target: { text: c.text, selector, anchoring: whole ? { status: 'authored' } : { status: 'unresolved', detail: 'UNKNOWN_WORD' } },
        links: [link], source: { field: x.field, ...(x.quoteType ? { quoteType: x.quoteType } : {}) } };
      others.set(key, { annotation, words });
      if (!whole) report.unresolved.push(`${r.id} ${x.field} ${words.join(' ')}`);
      entities.add(r.id);
      if (!byChapter.has(chapter)) byChapter.set(chapter, []);
      byChapter.get(chapter).push({ first, annotation });
      report.annotations += 1;
    }
  }
  for (const [short, others] of ids) {
    if (others.size < 2) continue;
    const longer = [...others.values()].sort((a, b) => a.words.length - b.words.length || (a.words.join() < b.words.join() ? -1 : 1)).slice(1);
    for (const { annotation, words } of longer) annotation.id = `${short}-${words.at(-1)}.${words.length}`;
  }
  report.entities = entities.size;

  const root = `${HOME}/${book}`, low = book.toLowerCase();
  const sourceUrl = `https://github.com/BibleAquifer/ACAI/tree/${revision}`;
  const credit = { license: DATASETS.entities.license,
    attribution: `${ATTRIBUTION} Converted to Gilyon where it is read, by the bcv-commons ACAI adapter ${VERSION}; changes are listed in the description.` };
  const description = `The people, places, groups, deities, animals, plants and objects of ${book} as the ACAI Biblical Entity Data `
    + `identifies them, read from ${sourceUrl} and converted to Gilyon where it is read; this collection is not stored or published `
    + 'by anyone. Each annotation is one instance in the source and points at the same words, by the same MACULA identifiers '
    + `(${c.text === 'heb' ? 'MACULA Hebrew' : 'MACULA Greek, SBLGNT'}); nothing was derived. \`source.field\` names the list of the ACAI record the instance `
    + 'comes from: `explicit_instances` (the entity is named), `pronominal_referents` (a pronoun refers to it), `subject_referents` (it is '
    + 'the subject of this verb) or `speeches` (it speaks these words). The entity is in `links`, by its ACAI identifier, with its name. '
    + 'Changes from the original: only the primary record of each entity is used; the key terms are left out; an instance the source gives '
    + 'twice for one entity is given once; the article hidden in a preposition, which has no identifier of its own in Gilyon, is left out of a speech; descriptions, relations between entities and coordinates are not included; an instance on a word '
    + 'the base text does not have is at its verse.';
  const texts = { [c.text]: TEXTS[c.text] };
  const files = new Map(), bytes = new Map(), entries = [];
  const put = async (path, obj) => { const b = serialise(obj); files.set(path, obj); bytes.set(path, b); return sha256(b); };
  for (const chapter of [...byChapter.keys()].sort((a, b) => a - b)) {
    const annotations = byChapter.get(chapter).sort((a, b) => (a.first !== b.first ? (a.first < b.first ? -1 : 1)
      : a.annotation.id < b.annotation.id ? -1 : 1)).map((x) => x.annotation);
    const end = Math.max(...annotations.map((a) => {
      const last = a.target.selector.ref.split(' ')[1].split('-')[1] || '';
      return last.includes(':') ? Number(last.split(':')[0]) : chapter;
    }));
    const stem = `${low}${String(chapter).padStart(3, '0')}`, id = `${root}/${stem}.gilyon.json`;
    const ref = end > chapter ? `${book} ${chapter}-${end}` : `${book} ${chapter}`;
    const doc = { gilyon: '0.1', conformsTo: 1, id, bodies: 'separate',
      meta: { title: `ACAI entities in ${book} ${chapter}`, description, ...credit, status: 'draft',
        source: { title: 'ACAI Biblical Entity Data', url: sourceUrl },
        generator: { name: 'adapters/js/acai.mjs (bcv-commons/gilyon)', type: 'Software', version: VERSION } },
      texts, annotations };
    entries.push({ path: `${stem}.gilyon.json`, id, books: [book], ref, annotations: annotations.length,
      sha256: await put(`${stem}.gilyon.json`, doc) });
  }
  const manifest = { gilyon: '0.1', id: root, title: { en: `${DATASETS.entities.title} in ${book}` }, description, ...credit, texts, files: entries };
  await put('manifest.json', manifest);
  return { id: root, manifestUrl: `${root}/manifest.json`, manifest, files, bytes, report };
}

// ---------------------------------------------------------------- fetching

const cache = new Map();                                     // fetcher -> url -> Promise

/** Let go of the records and the index kept in memory. */
export function clearCache() { cache.clear(); }

function once(url, fetcher, shape) {
  if (!cache.has(fetcher)) cache.set(fetcher, new Map());
  const kept = cache.get(fetcher);
  if (!kept.has(url)) {
    kept.set(url, (async () => {
      const res = await fetcher(url);
      if (res.status === 404) return null;
      if (!res.ok) throw new Error(`${url}: HTTP ${res.status}`);
      return shape(await res.json());
    })().catch((e) => { kept.delete(url); throw e; }));
  }
  return kept.get(url);
}

/** Fetch the records of a book's entities, or of those in some chapters, and convert them.
 *  dataset    'entities', the only one.
 *  chapters   the base text's chapters to read. A book has up to 1,700 entities, a file each: give the chapters you show.
 *  revision   'main' for ACAI's latest, or a commit or tag.
 *  index      the address of the index, or the index itself.
 *  A record the index names and ACAI no longer has is named in `report.missing`. */
export async function load({ dataset = 'entities', book, chapters = null, languages = ['eng'], revision = 'main', index = INDEX, fetcher = fetch }) {
  if (!DATASETS[dataset]) throw new Error(`unknown dataset ${dataset}: entities`);
  if (!corpus(book)) throw new Error(`no such book: ${book}`);
  const table = typeof index === 'string' ? await once(index, fetcher, (x) => x) : index;
  if (!table) throw new Error(`${index}: not found`);
  const todo = entitiesOf(table, book, chapters), records = [], missing = [];
  await Promise.all(Array.from({ length: 12 }, async () => {
    for (let id; (id = todo.shift());) {
      const url = recordUrl(id, revision);
      const record = url && await once(url, fetcher, (x) => (x?.id === x?.primary_id ? slim(x, url) : null));   // now part of another record
      if (record) records.push(record); else missing.push(id);
    }
  }));
  records.sort((a, b) => (a.id < b.id ? -1 : 1));
  const collection = await convert({ book, chapters, records, languages, revision });
  Object.assign(collection.report, { indexRevision: table.revision, missing: missing.sort() });
  return collection;
}

/** A read function over a converted collection (see aquifer.mjs: the same contract). */
export function reader(collection, fallback = null) {
  const base = collection.manifestUrl.replace(/manifest\.json$/, '');
  return async (url, hash) => {
    if (url.startsWith(base)) {
      const path = url.slice(base.length);
      if (!collection.bytes.has(path)) throw new Error(`${url}: not in the converted collection`);
      if (hash && (await sha256(collection.bytes.get(path))) !== hash) throw new Error(`${url}: SHA-256 differs`);
      return collection.files.get(path);
    }
    if (!fallback) throw new Error(`${url}: outside the converted collection`);
    return fallback(url, hash);
  };
}
