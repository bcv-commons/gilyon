#!/usr/bin/env node
// Convert one book of an Aquifer resource or a bcv-commons dataset and write the collection to a
// folder, to look at it or to validate it (tools/validate.py <folder>/manifest.json). An application
// does not need this: it calls load() and reads the result from memory.
//
//   node adapters/js/cli.mjs <resource> <BOOK> <folder> [--languages fra,arb] [--revision main] [--anchors <manifest>]
//   node adapters/js/cli.mjs bcv:<dataset> <BOOK> <folder> [--revision main] [--labels <folder>|none]
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { dirname, join, resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import { load } from './aquifer.mjs';
import * as bcv from './bcv.mjs';

const args = process.argv.slice(2);
const option = (name, fallback) => { const i = args.indexOf(`--${name}`); return i < 0 ? fallback : args.splice(i, 2)[1]; };
const languages = (option('languages', '') || '').split(',').filter(Boolean);
const revision = option('revision', 'main');
let anchors = option('anchors', null);
let labels = option('labels', bcv.LABELS);
const [resource, book, out] = args;
if (!out) {
  console.error('usage: cli.mjs <resource> <BOOK> <folder> [--languages fra,arb] [--revision main] [--anchors <manifest>]\n'
    + '       cli.mjs bcv:<dataset> <BOOK> <folder> [--revision main] [--labels <folder>|none]');
  process.exit(2);
}
const fetcher = async (url) => {                            // lets --anchors and --labels name files on disk
  if (!url.startsWith('file:')) return fetch(url);
  try {
    return new Response(await readFile(new URL(url)));
  } catch {
    return new Response(null, { status: 404 });
  }
};
if (anchors && !/^[a-z]+:/.test(anchors)) anchors = pathToFileURL(resolve(anchors)).href;
if (labels === 'none') labels = false;
else if (!/^[a-z]+:/.test(labels)) labels = pathToFileURL(resolve(labels)).href + '/';
const collection = resource.startsWith('bcv:')
  ? await bcv.load({ dataset: resource.slice(4), book, revision, labels, fetcher })
  : await load({ resource, book, languages, revision, anchors, fetcher });
for (const [path, bytes] of collection.bytes) {
  await mkdir(dirname(join(out, path)), { recursive: true });
  await writeFile(join(out, path), bytes);
}
console.log(JSON.stringify({ ...collection.report, files: collection.bytes.size }, null, 1));
