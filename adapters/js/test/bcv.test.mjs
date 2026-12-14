// Tests of the bcv-commons adapter on a few rows kept in fixtures/ (no network).
//   node --test adapters/js/test/*.test.mjs
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { test } from 'node:test';
import { BcvFormatError, clearCache, convert, fileUrl, load, reader, reference, repositoryOf, sha256 } from '../bcv.mjs';

const fixture = (name) => readFile(new URL(`fixtures/${name}`, import.meta.url), 'utf8');
const files = async () => ({ quotations: await fixture('speakers-jos.jsonl'), hearers: await fixture('addressees-jos.jsonl'),
  entities: await fixture('entities-jos.jsonl'), mentions: await fixture('mentions-jos.jsonl') });
const HF = 'https://gilyon.org/adapted/bcv';
const annotations = (c) => [...c.files].filter(([p]) => p !== 'manifest.json').flatMap(([, d]) => d.annotations);
const find = (c, id) => annotations(c).find((x) => x.id === id);

test('references from word keys, and file addresses', () => {
  assert.equal(reference('JOS', '060200020011'), 'JOS 20:2');
  assert.equal(reference('JOS', '060200020011', '060200060291'), 'JOS 20:2-6');
  assert.equal(reference('JOS', '060010010011', '060020010011'), 'JOS 1:1-2:1');
  assert.equal(fileUrl('mentions', 'JOS', 'abc'), 'https://huggingface.co/datasets/bcv-commons/entity-mentions/resolve/abc/data/mentions/JOS.jsonl');
  assert.equal(fileUrl('quotations', 'JOS'), 'https://huggingface.co/datasets/bcv-commons/hebrew-speaker-layer/resolve/main/quotations/JOS.jsonl');
  assert.equal(fileUrl('quotations', 'JHN'), 'https://huggingface.co/datasets/bcv-commons/greek-nt-clause-layout/resolve/main/data/quotations/JHN.jsonl');
  assert.equal(repositoryOf('speakers', 'JHN'), 'greek-nt-clause-layout');
  assert.equal(repositoryOf('addressees', 'JHN'), 'addressees');
});

test('speakers: quotations on their words, chapter by chapter', async () => {
  const c = await convert({ dataset: 'speakers', book: 'JOS', files: await files() });
  assert.deepEqual(c.manifest.files.map((f) => f.ref), ['JOS 1', 'JOS 20']);
  assert.equal(c.report.annotations, 4);
  const a = find(c, `${HF}/hebrew-speaker-layer/a/q01316.1`);
  assert.deepEqual(a.target.selector, { type: 'Range', ref: 'JOS 20:2-6', first: 'o060200020061', last: 'o060200060292' });
  assert.equal(a.target.anchoring.status, 'derived');
  assert.deepEqual(a.source, { quotation: 'q01316.1', level: 2, found: 'layout', parent: 'q01316', speakerBasis: 'inquit', quoteType: 'nested' });
  for (const [path, bytes] of c.bytes) {
    const entry = c.manifest.files.find((f) => f.path === path);
    if (entry) assert.equal(entry.sha256, await sha256(bytes));
  }
});

test('speakers: the naming words, the layer\'s identifier and the entity code, with no English', async () => {
  const c = await convert({ dataset: 'speakers', book: 'JOS', files: await files() });
  assert.deepEqual(find(c, `${HF}/hebrew-speaker-layer/a/q01316`).links, [
    { rel: 'speaker', target: { text: 'heb', selector: { type: 'Words', ref: 'JOS 20:1', words: ['o060200010021'],
      lexemes: { o060200010021: 'hbo:3068' } }, anchoring: { status: 'authored' } }, label: { hbo: 'יהוה' } },
    { rel: 'speaker', entity: 'bcv-speaker:c0001', label: { hbo: 'יהוה' }, 'x-named': true },
    { rel: 'speaker', entity: 'bcv-entity:ec7ca2dfa3b', 'x-named': true }]);
  assert.equal(c.manifest.license, 'CC-BY-4.0');
  assert.ok(!JSON.stringify(annotations(c)).includes('"en"'));
  const words = find(c, `${HF}/hebrew-speaker-layer/a/q01238`).links[0];     // יהוה in JOS 1:1, a name
  assert.equal(words['x-kind'], 'explicit');
  const bare = await convert({ dataset: 'speakers', book: 'JOS', text: await fixture('speakers-jos.jsonl') });
  assert.equal(find(bare, `${HF}/hebrew-speaker-layer/a/q01316`).links.length, 2);   // without the Addressees file
});

test('addressees: the hearer by words and entity, the speaker by entity, on the speech\'s words', async () => {
  const c = await convert({ dataset: 'addressees', book: 'JOS', files: await files() });
  const a = find(c, `${HF}/addressees/a/q01316`);
  assert.deepEqual(a.target.selector, { type: 'Range', ref: 'JOS 20:2-6', first: 'o060200020011', last: 'o060200060292' });
  assert.deepEqual(a.links.map((l) => l.entity || 'words'), ['words', 'bcv-entity:ee1a799baab', 'bcv-entity:ec7ca2dfa3b']);
  assert.ok(a.links[1].label.hbo);                              // a Hebrew lemma from Entity mentions
  assert.equal(a.links[0]['x-kind'], 'explicit');               // the source's addressee_words_kind
  assert.equal(a.links[1]['x-named'], true);                    // Joshua: Entity mentions counts proper nouns
  const noun = find(c, `${HF}/addressees/a/q01239`);
  assert.equal(noun.source.addressee, 'lemma:7860');           // a hearer that is no entity: its lemma
  assert.equal(c.manifest.license, 'CC-BY-SA-4.0');
});

test('entities: one annotation per word and entity', async () => {
  const c = await convert({ dataset: 'entities', book: 'JOS', files: await files() });
  assert.equal(c.report.annotations, 8);
  const a = find(c, `${HF}/entity-mentions/a/o060010010061.ec7ca2dfa3b`);
  assert.deepEqual(a.target.selector, { type: 'Words', ref: 'JOS 1:1', words: ['o060010010061'] });
  assert.equal(a.links[0].entity, 'bcv-entity:ec7ca2dfa3b');
  assert.deepEqual(a.source, { kind: 'explicit', route: 'acai', agree: 'acai_only' });
});

test('entities of the New Testament, on the Greek text', async () => {
  const c = await convert({ dataset: 'entities', book: 'JHN',
    files: { mentions: await fixture('mentions-jhn.jsonl'), entities: await fixture('entities-jos.jsonl') } });
  assert.ok(c.report.annotations > 0);
  assert.deepEqual(c.manifest.texts, { grc: { role: 'base', edition: 'N1904', release: '24.06.17' } });
  const a = annotations(c)[0];
  assert.equal(a.target.text, 'grc');
  assert.match(a.target.selector.words[0], /^n43001001\d{3}$/);
  assert.equal(a.target.selector.ref, 'JHN 1:1');
  assert.ok(Object.keys(a.links[0].label || { grc: 1 }).every((k) => k === 'grc'));
});

test('speakers and addressees of the New Testament, on the Greek text', async () => {
  const nt = { quotations: await fixture('speakers-jhn.jsonl'), hearers: await fixture('addressees-jhn.jsonl'),
    entities: await fixture('entities-jos.jsonl'), mentions: await fixture('mentions-jhn.jsonl') };
  const s = await convert({ dataset: 'speakers', book: 'JHN', files: nt });
  assert.equal(s.report.annotations, 3);
  assert.equal(s.id, `${HF}/greek-nt-clause-layout/JHN`);
  const q = find(s, `${HF}/greek-nt-clause-layout/a/43001019022`);
  assert.deepEqual(q.target.selector, { type: 'Range', ref: 'JHN 1:19', first: 'n43001019022', last: 'n43001019024' });
  assert.deepEqual(q.links[0].target.selector.lexemes, { n43001019016: 'grc:2409', n43001019018: 'grc:3019' });
  assert.equal(q.links[0].label.grc, 'ἱερεύς, Λευίτης');
  assert.match(s.manifest.attribution, /Greek New Testament Clause Layout/);
  const a = await convert({ dataset: 'addressees', book: 'JHN', files: nt });
  assert.equal(a.report.annotations, 1);                       // the other two have no hearer
  const h = find(a, `${HF}/addressees/a/43001019022`);
  assert.equal(h.target.text, 'grc');
  assert.deepEqual(h.links[0], { rel: 'addressee', target: { text: 'grc', selector: { type: 'Words', ref: 'JHN 1:19',
    words: ['n43001019021'] }, anchoring: { status: 'authored' } }, 'x-kind': 'pronominal' });   // αὐτόν: no name
  assert.equal(h.links[1].entity, 'bcv-entity:e72f5f10d95');
});

test('files are fetched once', async () => {
  clearCache();
  const asked = [];
  const fetcher = async (url) => {
    asked.push(url);
    const name = url.includes('hebrew-speaker-layer') ? 'speakers-jos.jsonl' : url.includes('/addressees/') ? 'addressees-jos.jsonl'
      : url.endsWith('entities.jsonl') ? 'entities-jos.jsonl' : 'mentions-jos.jsonl';
    return new Response(await fixture(name));
  };
  await load({ dataset: 'speakers', book: 'JOS', fetcher });
  await load({ dataset: 'addressees', book: 'JOS', fetcher });
  await load({ dataset: 'entities', book: 'JOS', fetcher });
  assert.equal(new Set(asked).size, asked.length, asked.join('\n'));
  assert.equal(asked.length, 4);                                // speeches, hearers, mentions, entities of Joshua
  clearCache();
});

test('a book without speeches gives an empty collection', async () => {
  const fetcher = async (url) => (url.includes('/PHM.jsonl') && !url.includes('mentions') ? new Response('', { status: 404 })
    : new Response(url.endsWith('entities.jsonl') ? await fixture('entities-jos.jsonl') : ''));
  const c = await load({ dataset: 'speakers', book: 'PHM', fetcher });
  assert.equal(c.report.annotations, 0);
  assert.equal(c.report.empty.length, 2);                      // the speeches and the hearers of Philemon
  assert.deepEqual(c.manifest.files, []);
  clearCache();
});

test('input in another shape is refused', async () => {
  const t = (await fixture('speakers-jos.jsonl')).replaceAll('"speaker_ref"', '"speaker_words"');
  await assert.rejects(convert({ dataset: 'speakers', book: 'JOS', text: t }), BcvFormatError);
  await assert.rejects(convert({ dataset: 'entities', book: 'JOS', files: { ...(await files()), mentions: '{"key": 1}\nnot json' } }), BcvFormatError);
  await assert.rejects(convert({ dataset: 'addressees', book: 'JOS', text: await fixture('speakers-jos.jsonl') }), /needs/);
  await assert.rejects(convert({ dataset: 'speakers', book: 'MAT', text: await fixture('speakers-jos.jsonl') }), BcvFormatError);
  await assert.rejects(convert({ dataset: 'entities', book: 'TOB', files: await files() }), /no such book/);
  await assert.rejects(convert({ dataset: 'kinship', book: 'JOS', text: '' }), /unknown dataset/);
});

test('a reader answers the collection\'s addresses from memory', async () => {
  const c = await convert({ dataset: 'speakers', book: 'JOS', text: await fixture('speakers-jos.jsonl') });
  const read = reader(c);
  const doc = await read(`${c.id}/jos020.gilyon.json`, c.manifest.files[1].sha256);
  assert.equal(doc.annotations.length, 2);
  await assert.rejects(read('https://example.org/x.json'), /outside/);
});
