// Tests of the ACAI adapter on records written for them (no network, no text of the source).
//   node --test adapters/js/test/*.test.mjs
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { test } from 'node:test';
import { AcaiFormatError, HOME, clearCache, convert, entitiesOf, load, reader, recordUrl, sha256 } from '../acai.mjs';

const person = { id: 'person:Rahab', primary_id: 'person:Rahab', localizations: { eng: { preferred_label: 'Rahab' }, rus: { preferred_label: 'Раав' } },
  explicit_instances: { wlc: [['o060020010151'], ['o060020030051'], ['o060020030051']], SBLGNT: [['n58011031002']] },
  pronominal_referents: { wlc: [['o060020030072']] },
  subject_referents: { wlc: [['o060010120014'], ['o060020040011'], ['o060020040011', 'o060020040012']] },
  speeches: { wlc: [{ quote_type: 'Normal', words: ['o060020090021', 'o060020090022', 'o060020090031ה', 'o060020100011'] }] } };
const index = { revision: 'abc', books: { JOS: { 'person:Rahab': [1, 2], 'person:Gone': [2], 'place:Ai': [7] }, HEB: { 'person:Rahab': [11] } } };
const all = (c) => [...c.files].filter(([p]) => p !== 'manifest.json').flatMap(([, d]) => d.annotations);
const find = (c, id) => all(c).find((a) => a.id === `${HOME}/a/${id}`);

test('instances on the source\'s words, each once, with the entity linked', async () => {
  const c = await convert({ book: 'JOS', records: [person], languages: ['eng', 'rus'] });
  assert.equal(c.report.repeated, 1);
  const a = find(c, 'person.Rahab.e.o060020030051');
  assert.deepEqual(a.target, { text: 'heb', selector: { type: 'Words', ref: 'JOS 2:3', words: ['o060020030051'] }, anchoring: { status: 'authored' } });
  assert.deepEqual(a.links, [{ rel: 'denotes', entity: 'acai:person:Rahab', label: { en: 'Rahab', ru: 'Раав' } }]);
  for (const f of c.manifest.files) assert.equal(f.sha256, await sha256(c.bytes.get(f.path)));
});

test('two instances that begin with one word keep two identifiers', async () => {
  const c = await convert({ book: 'JOS', records: [person] });
  assert.deepEqual(find(c, 'person.Rahab.s.o060020040011').target.selector.words, ['o060020040011']);
  assert.equal(find(c, 'person.Rahab.s.o060020040011-o060020040012.2').target.selector.words.length, 2);
  assert.equal(new Set(all(c).map((a) => a.id)).size, all(c).length);
});

test('a word the base text does not have: at its verse; a hidden article in a speech: left out', async () => {
  const c = await convert({ book: 'JOS', records: [person] });
  assert.deepEqual(find(c, 'person.Rahab.s.o060010120014').target,
    { text: 'heb', selector: { type: 'Passage', ref: 'JOS 1:12' }, anchoring: { status: 'unresolved', detail: 'UNKNOWN_WORD' } });
  const speech = find(c, 'person.Rahab.q.o060020090021');
  assert.deepEqual(speech.target.selector, { type: 'Words', ref: 'JOS 2:9-10', words: ['o060020090021', 'o060020090022', 'o060020100011'] });
  assert.deepEqual([speech.links[0].rel, speech.source.quoteType], ['speaker', 'Normal']);
});

test('the New Testament is on SBLGNT', async () => {
  const c = await convert({ book: 'HEB', records: [person] });
  assert.equal(c.manifest.texts.grc.edition, 'SBLGNT');
  assert.equal(all(c).length, 1);
});

test('load reads only the records the index names for the chapters', async () => {
  clearCache();
  const asked = [];
  const fetcher = async (url) => { asked.push(url); return url === recordUrl('person:Rahab') ? Response.json(person) : new Response(null, { status: 404 }); };
  const c = await load({ book: 'JOS', chapters: [2], index, fetcher });
  assert.deepEqual(asked.sort(), [recordUrl('person:Gone'), recordUrl('person:Rahab')]);
  assert.deepEqual(c.report.missing, ['person:Gone']);
  assert.equal(c.report.indexRevision, 'abc');
  assert.deepEqual(c.manifest.files.map((f) => f.ref), ['JOS 2']);
  const manifest = await reader(c)(c.manifestUrl);
  assert.equal(manifest.id, `${HOME}/JOS`);
  clearCache();
});

test('input in another shape is refused', async () => {
  await assert.rejects(convert({ book: 'JOS', records: [{ ...person, explicit_instances: { wlc: [['JOS 2:1']] } }] }), AcaiFormatError);
  assert.throws(() => entitiesOf({}, 'JOS'), AcaiFormatError);
});

test('the index of this repository: every entity has a record address, every book its chapters', async () => {
  const real = JSON.parse(await readFile(new URL('../../acai-index.json', import.meta.url), 'utf8'));
  assert.match(real.revision, /^[0-9a-f]{40}$/);
  assert.equal(Object.keys(real.books).length, 66);
  for (const b of Object.keys(real.books)) for (const id of entitiesOf(real, b)) assert.ok(recordUrl(id), id);
  assert.ok(entitiesOf(real, 'JOS', [2]).includes('person:Rahab'));
});
