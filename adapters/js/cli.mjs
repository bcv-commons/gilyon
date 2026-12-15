#!/usr/bin/env node
// Convert one book of an Aquifer resource, a bcv-commons dataset, a source of the Free Use Bible API, ACAI or the unfoldingWord Translation Notes and write the collection to a
// folder, to look at it or to validate it (tools/validate.py <folder>/manifest.json). An application
// does not need this: it calls load() and reads the result from memory.
//
//   node adapters/js/cli.mjs <resource> <BOOK> <folder> [--languages fra,arb] [--revision main] [--anchors <manifest>]
//   node adapters/js/cli.mjs bcv:<dataset> <BOOK> <folder> [--revision main]   (dataset: speakers, addressees, entities,
//                                                                       facts, facts-cc-by;
//                                                                       --revision: of the dataset's own repository)
//   node adapters/js/cli.mjs helloao:<source> <BOOK> <folder> [--chapters 1,2]   (source: cross-references, commentary:<id>)
//   node adapters/js/cli.mjs acai:entities <BOOK> <folder> [--chapters 1,2] [--revision main] [--languages fra,arb]
//   node adapters/js/cli.mjs unfoldingword:en_tn <BOOK> <folder> [--chapters 1,2] [--revision v93]
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { dirname, join, resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import { load } from './aquifer.mjs';
import * as bcv from './bcv.mjs';
import * as helloao from './helloao.mjs';
import * as acai from './acai.mjs';
import * as unfoldingword from './unfoldingword.mjs';

const args = process.argv.slice(2);
const option = (name, fallback) => { const i = args.indexOf(`--${name}`); return i < 0 ? fallback : args.splice(i, 2)[1]; };
const languages = (option('languages', '') || '').split(',').filter(Boolean);
const asked = option('revision', null), revision = asked ?? 'main';
const chapters = (option('chapters', '') || '').split(',').filter(Boolean).map(Number);
let anchors = option('anchors', null);
const [resource, book, out] = args;
if (!out) {
  console.error('usage: cli.mjs <resource> <BOOK> <folder> [--languages fra,arb] [--revision main] [--anchors <manifest>]\n'
    + '       cli.mjs bcv:<dataset> <BOOK> <folder> [--revision main]\n'
    + '       cli.mjs helloao:<source> <BOOK> <folder> [--chapters 1,2]\n'
    + '       cli.mjs acai:entities <BOOK> <folder> [--chapters 1,2] [--revision main] [--languages fra,arb]\n'
    + '       cli.mjs unfoldingword:en_tn <BOOK> <folder> [--chapters 1,2] [--revision v93]');
  process.exit(2);
}
const fetcher = async (url) => {                            // lets --anchors name a manifest on disk
  if (!url.startsWith('file:')) return fetch(url);
  try {
    return new Response(await readFile(new URL(url)));
  } catch {
    return new Response(null, { status: 404 });
  }
};
if (anchors && !/^[a-z]+:/.test(anchors)) anchors = pathToFileURL(resolve(anchors)).href;
const some = chapters.length ? chapters : null;
const collection = resource.startsWith('acai:')
  ? await acai.load({ dataset: resource.slice(5), book, chapters: some, revision, languages: ['eng', ...languages], fetcher,
    index: JSON.parse(await readFile(new URL('../acai-index.json', import.meta.url), 'utf8')) })
  : resource.startsWith('unfoldingword:')
  ? await unfoldingword.load({ dataset: resource.slice(14), book, chapters: some, revision: asked, fetcher })
  : resource.startsWith('helloao:')
  ? await helloao.load({ source: resource.slice(8), book, chapters: some, fetcher })
  : resource.startsWith('bcv:')
  ? await bcv.load({ dataset: resource.slice(4), book, fetcher,
    revisions: { [bcv.repositoryOf(resource.slice(4), book)]: revision } })
  : await load({ resource, book, languages, revision, anchors, fetcher });
for (const [path, bytes] of collection.bytes) {
  await mkdir(dirname(join(out, path)), { recursive: true });
  await writeFile(join(out, path), bytes);
}
console.log(JSON.stringify({ ...collection.report, files: collection.bytes.size }, null, 1));
