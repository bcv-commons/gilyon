// Tests of the bcv-commons adapter on a few quotations kept in fixtures/ (no network).
//   node --test adapters/js/test/*.test.mjs
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { test } from 'node:test';
import { BcvFormatError, convert, reader, reference, sha256 } from '../bcv.mjs';

const text = () => readFile(new URL('fixtures/speakers-jos.tsv', import.meta.url), 'utf8');
const HOME = 'https://gilyon.org/adapted/bcv/hebrew-speaker-layer';
const annotations = (c) => [...c.files].filter(([p]) => p !== 'manifest.json').flatMap(([, d]) => d.annotations);

test('references from word keys', () => {
  assert.equal(reference('JOS', '060200020011'), 'JOS 20:2');
  assert.equal(reference('JOS', '060200020011', '060200060291'), 'JOS 20:2-6');
  assert.equal(reference('JOS', '060010010011', '060020010011'), 'JOS 1:1-2:1');
});

test('quotations become annotations on their words, chapter by chapter', async () => {
  const c = await convert({ dataset: 'speakers', book: 'JOS', text: await text() });
  assert.deepEqual(c.manifest.files.map((f) => f.ref), ['JOS 1', 'JOS 20']);
  assert.equal(c.report.annotations, 4);
  const a = annotations(c).find((x) => x.id === `${HOME}/a/q01316.1`);
  assert.deepEqual(a.target.selector, { type: 'Range', ref: 'JOS 20:2-6', first: 'o060200020061', last: 'o060200060292' });
  assert.equal(a.target.anchoring.status, 'derived');
  assert.deepEqual(a.source, { quotation: 'q01316.1', level: 2, found: 'layout', parent: 'q01316', speakerBasis: 'inquit', quoteType: 'nested' });
  for (const [path, bytes] of c.bytes) {
    const entry = c.manifest.files.find((f) => f.path === path);
    if (entry) assert.equal(entry.sha256, await sha256(bytes));
  }
});

test('the speaker by the words that name them and by the layer\'s identifier, with no English', async () => {
  const c = await convert({ dataset: 'speakers', book: 'JOS', text: await text() });
  const a = annotations(c).find((x) => x.id === `${HOME}/a/q01316`);
  assert.deepEqual(a.links, [
    { rel: 'speaker', target: { text: 'heb', selector: { type: 'Words', ref: 'JOS 20:1', words: ['o060200010021'] },
      anchoring: { status: 'authored' } }, label: { hbo: 'יהוה' } },
    { rel: 'speaker', entity: 'bcv-speaker:c0001', label: { hbo: 'יהוה' } }]);
  assert.equal(c.manifest.license, 'CC-BY-4.0');
});

test('input in another shape is refused', async () => {
  const t = (await text()).replace('\tspeaker_ref\t', '\tspeaker_words\t');
  await assert.rejects(convert({ dataset: 'speakers', book: 'JOS', text: t }), BcvFormatError);
  await assert.rejects(convert({ dataset: 'speakers', book: 'MAT', text: await text() }), /no such book/);
  await assert.rejects(convert({ dataset: 'addressees', book: 'JOS', text: await text() }), /unknown dataset/);
});

test('a reader answers the collection\'s addresses from memory', async () => {
  const c = await convert({ dataset: 'speakers', book: 'JOS', text: await text() });
  const read = reader(c);
  const doc = await read(`${c.id}/jos020.gilyon.json`, c.manifest.files[1].sha256);
  assert.equal(doc.annotations.length, 2);
  await assert.rejects(read('https://example.org/x.json'), /outside/);
});
