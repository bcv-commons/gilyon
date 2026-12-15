#!/usr/bin/env node
// List the annotation collections in the Gilyon catalogue, and the sources in other formats that an adapter reads.
// No dependencies: built-in fetch() (Node 20+ or a browser).
//
// Usage:
//     node list_collections.mjs            every collection
//     node list_collections.mjs sv         those that can be read in Swedish (a BCP 47 tag)
import { catalogue, title } from './gilyon.mjs';

const language = process.argv[2] || null;
const collections = await catalogue(undefined, language);
const sources = await catalogue(undefined, language, 'adapted');
if (!collections.length && !sources.length) console.log('No collection' + (language ? ` in '${language}'.` : '.'));
for (const c of collections) {
  console.log(title(c));
  console.log(`  manifest:    ${c.manifest}`);
  console.log(`  licence:     ${c.license}` + (c.attribution ? `  (${c.attribution})` : ''));
  console.log(`  books:       ${(c.books || []).join(' ')}   annotations: ${c.annotations ?? '?'}`);
  console.log(`  languages:   ${(c.languages || []).join(', ') || 'none: anchors only, no wording'}`);
  for (const t of c.translations || []) {
    console.log(`  translation: ${t.languages.join(', ')} by ${t.publisher?.name ?? '?'} (${t.by ?? '?'})`);
  }
  const checked = c.checked || {};
  console.log(`  checked:     ${checked.date ?? '?'} ${checked.result ?? '?'}; status ${c.status ?? 'listed'}`);
}
for (const s of sources) {
  console.log(title(s));
  console.log(`  adapter:     ${s.adapter.name}:${s.adapter.dataset}   (JavaScript, adapters/js)`);
  for (const x of s.sources) console.log(`  source:      ${x.url}` + (x.revision ? ` at ${x.revision.slice(0, 8)}` : ''));
  for (const x of s.anchors || []) console.log(`  words from:  ${x.manifest}   (${x.annotations ?? '?'} annotations)`);
  console.log(`  licence:     ${s.license}`);
  console.log(`  books:       ${(s.books || []).length}   annotations: ${s.annotations ?? '?'}`);
  const checked = s.checked || {};
  console.log(`  checked:     ${checked.date ?? '?'} ${checked.result ?? '?'}; status ${s.status ?? 'listed'}`);
}
