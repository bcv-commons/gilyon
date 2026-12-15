#!/usr/bin/env node
// Run a registered adapter (registries/adapters.json) over every book of the Bible, for the catalogue:
// tools/build_catalogue.py discover calls this and then validates what it wrote. An application does not
// need it.
//
//   node adapters/js/run_all.mjs <adapter> <dataset,dataset> <folder> [--cache <folder>] [--known <file>] [--anchors <file>] [--offline]
//
// Writes <folder>/<dataset>/<BOOK>/ (a collection, as the adapter gives it) and <folder>/report.json: per
// dataset the sources read with their revisions, the books that have annotations, counts, and what failed.
//
// A source is read at one revision throughout, looked up once: the commit of a Hugging Face or GitHub
// repository; for the Free Use Bible API, which has no revisions, the SHA-256 it states for each source.
// With --cache a file is kept by its address and that revision, so a second run fetches only what is new;
// --offline uses nothing but the cache. With --known (dataset -> {version, sources}, as last checked) a
// dataset is not read again when the adapter's version and all its sources' revisions are the same.
//
// With --anchors (dataset -> [address of an anchor table's manifest]) the books of each table are converted a
// second time with it, and the report says how many notes it placed on words (`anchored`) and how many it
// has an anchor for that was made on another wording (`stale`), by dataset and table.
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { createHash } from 'node:crypto';
import { dirname, join } from 'node:path';

const BOOKS = ('GEN EXO LEV NUM DEU JOS JDG RUT 1SA 2SA 1KI 2KI 1CH 2CH EZR NEH EST JOB PSA PRO ECC SNG ISA JER LAM '
  + 'EZK DAN HOS JOL AMO OBA JON MIC NAM HAB ZEP HAG ZEC MAL MAT MRK LUK JHN ACT ROM 1CO 2CO GAL EPH PHP COL 1TH '
  + '2TH 1TI 2TI TIT PHM HEB JAS 1PE 2PE 1JN 2JN 3JN JUD REV').split(' ');
const folderOf = (dataset) => dataset.replace(/[^A-Za-z0-9_-]/g, '_');

const args = process.argv.slice(2);
const flag = (name) => { const i = args.indexOf(`--${name}`); return i >= 0 && Boolean(args.splice(i, 1)); };
const option = (name) => { const i = args.indexOf(`--${name}`); return i < 0 ? null : args.splice(i, 2)[1]; };
const offline = flag('offline'), cache = option('cache'), knownFile = option('known'), anchorsFile = option('anchors');
const tables = anchorsFile ? JSON.parse(await readFile(anchorsFile, 'utf8')) : {};   // dataset -> [manifest address]
const known = knownFile ? JSON.parse(await readFile(knownFile, 'utf8')) : {};   // dataset -> {version, sources}
const [name, wanted, out] = args;
if (!out || (offline && !cache)) {
  console.error('usage: run_all.mjs <adapter> <dataset,dataset> <folder> [--cache <folder>] [--known <file>] [--anchors <file>] [--offline]');
  process.exit(2);
}
const root = new URL('../../', import.meta.url);
const entry = JSON.parse(await readFile(new URL('registries/adapters.json', root), 'utf8')).entries.find((e) => e.name === name);
if (!entry) { console.error(`${name} is not a registered adapter`); process.exit(2); }
const adapter = await import(new URL(entry.source, root).href);

/** One request with its body, tried five times: a request sometimes fails, and a slow one can break off in the body. */
async function request(url) {
  for (let i = 0; ; i++) {
    try {
      const res = await fetch(url, { headers: { Origin: 'https://gilyon.org' }, signal: AbortSignal.timeout(120000) });
      const whole = new Response(res.status === 204 ? null : await res.arrayBuffer(), { status: res.status, headers: res.headers });
      if ((res.status < 500 && res.status !== 429) || i === 4) return whole;
    } catch (e) {
      if (i === 4) throw new Error(`${url}: ${e.cause?.message ?? e.message}`);
    }
    await new Promise((r) => setTimeout(r, 1000 * 2 ** i));
  }
}

const keep = (key) => join(cache, createHash('sha256').update(key).digest('hex'));
const revisions = new Map();                                 // address of a source -> Promise of its revision

/** What a source is at now: the commit of a Hugging Face or GitHub repository, the latest release of a Door43 one, the digest HelloAO states;
 *  for a source the adapter reads at one fixed revision (`PINNED`), that one. */
function revisionOf(source) {
  if (adapter.PINNED?.[source]) return Promise.resolve(adapter.PINNED[source]);
  const look = async () => {
    const json = async (url) => {
      const res = await request(url);
      if (!res.ok) throw new Error(`${url}: HTTP ${res.status}`);
      return res.json();
    };
    const hf = /^https:\/\/huggingface\.co\/datasets\/(.+)$/.exec(source);
    if (hf) return (await json(`https://huggingface.co/api/datasets/${hf[1]}/revision/main`)).sha;
    const github = /^https:\/\/github\.com\/(.+)$/.exec(source);
    if (github) return (await json(`https://api.github.com/repos/${github[1]}/commits/main`)).sha;
    const door43 = /^https:\/\/git\.door43\.org\/(.+)$/.exec(source);
    if (door43) return (await json(`https://git.door43.org/api/v1/repos/${door43[1]}/releases/latest`)).tag_name;
    const api = /^(https:\/\/bible\.helloao\.org\/api)\/([cd])\/([^/]+)\/books\.json$/.exec(source);
    if (api) {
      const list = api[2] === 'c' ? (await json(`${api[1]}/available_commentaries.json`)).commentaries : (await json(`${api[1]}/available_datasets.json`)).datasets;
      const digest = list.find((x) => x.id === api[3])?.sha256;
      return digest ? `sha256:${digest}` : null;
    }
    return null;
  };
  if (!revisions.has(source)) revisions.set(source, (async () => {
    const at = cache && keep(`revision of ${source}`);
    if (offline) return readFile(at, 'utf8').catch(() => { throw new Error(`${source}: not in the cache`); });
    const revision = await look();
    if (cache && revision) { await mkdir(cache, { recursive: true }); await writeFile(at, revision); }
    return revision;
  })());
  return revisions.get(source);
}

/** The source a file belongs to, as the catalogue names it. */
function sourceOf(url) {
  const hf = /^(https:\/\/huggingface\.co\/datasets\/[^/]+\/[^/]+)\/resolve\//.exec(url);
  if (hf) return hf[1];
  const raw = /^https:\/\/raw\.githubusercontent\.com\/([^/]+\/[^/]+)\//.exec(url);
  if (raw) return `https://github.com/${raw[1]}`;
  const door43 = /^(https:\/\/git\.door43\.org\/[^/]+\/[^/]+)\//.exec(url);
  if (door43) return door43[1];
  const api = /^(https:\/\/bible\.helloao\.org\/api\/[cd]\/[^/]+)\//.exec(url);
  return api ? `${api[1]}/books.json` : new URL(url).origin;
}

/** At most 16 requests at a time, whatever the adapter asks for. */
let running = 0;
const waiting = [];
async function inTurn(fn) {
  if (running >= 16) await new Promise((go) => waiting.push(go)); else running += 1;
  try { return await fn(); } finally { if (waiting.length) waiting.shift()(); else running -= 1; }
}

/** A fetch function that notes in `seen` what it read (address of the source -> {revision, cors}) and reads
 *  `main` at the commit it stands for. What is neither there nor absent (404) is noted in `bad`. */
const fetcherFor = (seen, bad) => async (url) => {
  const source = sourceOf(url), revision = await revisionOf(source);
  if (revision) url = url.replace(/^(https:\/\/huggingface\.co\/datasets\/[^/]+\/[^/]+\/resolve|https:\/\/raw\.githubusercontent\.com\/[^/]+\/[^/]+)\/main\//, `$1/${revision}/`);
  const key = `${url} at ${revision}`;
  let body, status, cors = null;
  if (cache) {
    try { ({ body, status, cors } = JSON.parse(await readFile(keep(key), 'utf8'))); } catch { /* not kept yet */ }
  }
  if (status === undefined) {
    try {
      if (offline) throw new Error(`${url}: not in the cache`);
      await inTurn(async () => {
        const res = await request(url), allowed = res.headers.get('access-control-allow-origin');
        status = res.status; body = status === 404 ? '' : await res.text();
        cors = allowed === '*' || allowed === 'https://gilyon.org';
      });
    } catch (e) { bad.push(e.message); throw e; }
    if (status !== 200 && status !== 404) bad.push(`${url}: HTTP ${status}`);
    else if (cache && revision) await writeFile(keep(key), JSON.stringify({ status, cors, body }));
  }
  if (status === 200) seen.set(source, { revision, cors: (seen.get(source)?.cors ?? true) && cors });
  return new Response(body, { status });
};

/** A text kept in the cache by a key of its own, or made. */
async function kept(key, make) {
  const at = cache && keep(key);
  if (at) { try { return await readFile(at, 'utf8'); } catch { /* not kept yet */ } }
  if (offline) throw new Error(`${key}: not in the cache`);
  const text = await make();
  if (at) { await mkdir(cache, { recursive: true }); await writeFile(at, text); }
  return text;
}

/** What load() is given for each book. Bible Aquifer: the languages that have the book; a book its own
 *  language lacks is left out. */
async function plan(dataset) {
  if (name === 'acai') {                                     // the index of this repository, not the one on the site
    const index = JSON.parse(await readFile(new URL('adapters/acai-index.json', root), 'utf8'));
    return new Map(BOOKS.map((b) => [b, { index }]));
  }
  if (name === 'unfoldingword') {                           // the books of the latest release
    const repository = `https://git.door43.org/unfoldingWord/${dataset}`, revision = await revisionOf(repository);
    const files = JSON.parse(await kept(`files of ${repository} at ${revision}`, async () => {
      const res = await request(`https://git.door43.org/api/v1/repos/unfoldingWord/${dataset}/contents?ref=${revision}`);
      if (!res.ok) throw new Error(`${repository}: no list of files (HTTP ${res.status})`);
      return JSON.stringify((await res.json()).map((x) => x.name));
    }));
    return new Map(BOOKS.filter((b) => files.includes(`tn_${b}.tsv`)).map((b) => [b, { revision }]));
  }
  if (name !== 'aquifer') return new Map(BOOKS.map((b) => [b, {}]));
  const repository = `BibleAquifer/${dataset}`, revision = await revisionOf(`https://github.com/${repository}`);
  const at = cache && keep(`files of ${repository} at ${revision}`);
  let paths = null;
  try { paths = JSON.parse(await readFile(at, 'utf8')); } catch { /* not kept yet */ }
  if (!paths) {
    if (offline) throw new Error(`${repository}: not in the cache`);
    const res = await request(`https://api.github.com/repos/${repository}/git/trees/${revision}?recursive=1`);
    const tree = res.ok ? await res.json() : { truncated: true };
    if (tree.truncated) throw new Error(`${repository}: no complete list of files (HTTP ${res.status})`);
    paths = tree.tree.map((x) => x.path).filter((p) => /^[a-z]{3}\/json\/\d\d\.content\.json$/.test(p));
    if (cache) await writeFile(at, JSON.stringify(paths));
  }
  const out = new Map(), own = adapter.RESOURCES[dataset]?.language;
  BOOKS.forEach((book, i) => {
    const languages = paths.filter((p) => p.endsWith(`/${String(i + 1).padStart(2, '0')}.content.json`)).map((p) => p.slice(0, 3));
    if (languages.includes(own)) out.set(book, { languages, revision });
  });
  return out;
}

/** The title of a source, where its adapter has a table of them. */
const titleOf = (dataset) => (name === 'helloao'
  ? (dataset === 'cross-references' ? adapter.CROSS_REFERENCES : adapter.COMMENTARIES[dataset.replace('commentary:', '')])
  : (adapter.DATASETS ?? adapter.RESOURCES)[dataset])?.title;

/** What an anchor table gives a dataset: {books, anchored, stale}. */
async function anchoredBy(dataset, manifest, options) {
  const table = await request(manifest);
  if (!table.ok) throw new Error(`${manifest}: HTTP ${table.status}`);
  const books = [...new Set((await table.json()).files.flatMap((f) => f.books))], out = { books: [], anchored: 0, stale: 0 };
  for (const book of books) {
    if (!options.has(book)) continue;
    const read = fetcherFor(new Map(), []);                  // the table is not a source of the dataset
    const fetcher = (url) => (url.startsWith(new URL('.', manifest).href) ? request(url) : read(url));
    const { report } = await adapter.load({ [entry.argument]: dataset, book, ...options.get(book), anchors: manifest, fetcher });
    if (report.anchored) out.books.push(book);
    out.anchored += report.anchored; out.stale += report.stale.length;
  }
  return out;
}

/** Whether a dataset is as it was when last checked: same adapter, same revision of every source. */
async function unchanged(dataset) {
  const old = known[dataset];
  if (!old || old.version !== adapter.VERSION || !old.sources.every((s) => s.revision)) return false;
  for (const s of old.sources) if (await revisionOf(s.url) !== s.revision) return false;
  return true;
}

const report = { adapter: name, version: adapter.VERSION, datasets: {} };
for (const dataset of wanted.split(',')) {
  const seen = new Map(), found = new Map(), failed = {}, anchors = {};
  try {
    if (await unchanged(dataset)) { report.datasets[dataset] = { unchanged: true }; continue; }
    const options = await plan(dataset), todo = [...options.keys()];
    await Promise.all(Array.from({ length: 6 }, async () => {
      for (let book; (book = todo.shift());) {
        const bad = [];
        try {
          const c = await adapter.load({ [entry.argument]: dataset, book, ...options.get(book), fetcher: fetcherFor(seen, bad) });
          if (bad.length) throw new Error(bad[0]);             // an adapter may go on without an optional file
          const annotations = c.manifest.files.reduce((n, f) => n + f.annotations, 0);
          if (!annotations) continue;
          for (const [path, bytes] of c.bytes) {
            const file = join(out, folderOf(dataset), book, path);
            await mkdir(dirname(file), { recursive: true });
            await writeFile(file, bytes);
          }
          found.set(book, { annotations, level: Math.max(...[...c.files.values()].map((d) => d.conformsTo ?? 0)), manifest: c.manifest });
        } catch (e) {
          failed[book] = e.message;
        }
      }
    }));
    if (!Object.keys(failed).length) {
      for (const manifest of tables[dataset] || []) anchors[manifest] = await anchoredBy(dataset, manifest, options);
    }
  } catch (e) {
    failed['every book'] = e.message;
  }
  adapter.clearCache?.();
  const books = BOOKS.filter((b) => found.has(b)), all = books.map((b) => found.get(b));
  const same = (member) => { const v = new Set(all.map((x) => x.manifest[member])); return v.size === 1 ? [...v][0] : undefined; };
  report.datasets[dataset] = {
    folder: folderOf(dataset), title: titleOf(dataset),
    license: same('license'), attribution: same('attribution'), sourceLanguage: same('sourceLanguage'),
    folders: Object.fromEntries(all.flatMap((x) => Object.entries(x.manifest.languages ?? {}).map(([tag, v]) => [tag, v.dir])).sort(([a], [b]) => (a < b ? -1 : 1))),
    books, annotations: all.reduce((n, x) => n + x.annotations, 0), level: all.length ? Math.max(...all.map((x) => x.level)) : 0,
    cors: [...seen.values()].every((s) => s.cors),
    sources: [...seen].sort(([a], [b]) => (a < b ? -1 : 1)).map(([url, s]) => ({ url, ...(s.revision ? { revision: s.revision } : {}) })),
    failed, ...(Object.keys(anchors).length ? { anchors } : {}),
  };
}
await mkdir(out, { recursive: true });
await writeFile(join(out, 'report.json'), JSON.stringify(report, null, 1));
