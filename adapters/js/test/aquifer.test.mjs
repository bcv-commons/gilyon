// Tests of the Aquifer adapter on a few notes kept in fixtures/ (no network).
//   node --test adapters/js/test/*.test.mjs
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { test } from 'node:test';
import { AquiferFormatError, clearCache, convert, html, load, reader, reference, sha256 } from '../aquifer.mjs';

const fixture = async (name) => JSON.parse(await readFile(new URL(`fixtures/${name}`, import.meta.url), 'utf8'));
const content = async () => ({ eng: await fixture('aosn-jos-eng.json'), fra: await fixture('aosn-jos-fra.json') });
const HOME = 'https://gilyon.org/adapted/aquifer/AquiferOpenStudyNotes';

test('references', () => {
  assert.equal(reference('06001006'), 'JOS 1:6');
  assert.equal(reference('06001006', '06001009'), 'JOS 1:6-9');
  assert.equal(reference('06001012', '06002003'), 'JOS 1:12-2:3');
  assert.equal(reference('06001000'), 'JOS 1');
  assert.equal(reference('06000000'), 'JOS');
  assert.equal(reference('44001001'), 'ACT 1:1');
});

test('HTML is reduced to what a body may have', () => {
  const r = html('<h2 class="x">Title</h2><p style="a">See <data class="bible-ref" data-start-ref="02006008" data-end-ref="02006009">Exodus 6:8-9</data> and '
    + '<data class="resource-ref" data-content-id="1">Idiom</data>.<script>x</script></p>');
  assert.equal(r.value, '<p><strong>Title</strong></p><p>See <a href="bible:EXO.6:8-9">Exodus 6:8-9</a> and Idiom.x</p>');
  assert.deepEqual(r.references, ['EXO 6:8-9']);
  assert.deepEqual(r.dropped, ['script']);
});

test('notes become verse-level annotations with wording by language', async () => {
  const c = await convert({ resource: 'AquiferOpenStudyNotes', book: 'JOS', content: await content() });
  assert.equal(c.report.notes, 9);
  assert.deepEqual(c.report.languages, { eng: 9, fra: 8 });
  assert.deepEqual(c.manifest.files.map((f) => f.ref), ['JOS 1', 'JOS 7']);
  assert.equal(c.manifest.sourceLanguage, 'en');
  const doc = c.files.get('jos001.gilyon.json');
  assert.equal(doc.conformsTo, 0);
  const note = doc.annotations.find((a) => a.id === `${HOME}/a/18491`);
  assert.deepEqual(note.target, { text: 'ref', selector: { type: 'Passage', ref: 'JOS 1:6' } });
  assert.deepEqual(note.links[0], { rel: 'crossReference', target: { text: 'ref', selector: { type: 'Passage', ref: 'EXO 6:8' } } });
  const fr = c.files.get('fra/jos001.gilyon-bodies.json');
  assert.equal(fr.translationOf, 'en');
  assert.deepEqual(fr.translation, { status: 'unstated' });   // the source does not say how it was translated
  assert.equal(fr.meta['x-reviewLevel'], 'None');
  assert.equal(c.files.get('eng/jos001.gilyon-bodies.json').translationOf, undefined);
  for (const f of c.manifest.files) assert.equal(f.sha256, await sha256(c.bytes.get(f.path)));
});

test('an anchor table gives word-level targets, unless the note was reworded since', async () => {
  const eng = await fixture('aosn-jos-eng.json');
  const id = `${HOME}/a/18491`;
  const target = { text: 'heb', selector: { type: 'Words', ref: 'JOS 1:6', words: ['o060010060011'] }, anchoring: { status: 'authored' } };
  const digest = await sha256(new TextEncoder().encode(eng.find((x) => x.reference_id === 18491).content));
  const texts = { heb: { role: 'base', edition: 'WLCM', release: '26.04.13' } };
  const table = (sha) => ({ texts, annotations: [{ id, target, 'x-anchoredOn': { sha256: sha } }] });

  const fresh = await convert({ resource: 'AquiferOpenStudyNotes', book: 'JOS', content: { eng }, anchors: table(digest) });
  assert.equal(fresh.report.anchored, 1);
  const doc = fresh.files.get('jos001.gilyon.json');
  assert.equal(doc.conformsTo, 1);
  assert.deepEqual(doc.annotations.find((a) => a.id === id).target, target);
  assert.ok(doc.texts.heb);

  const stale = await convert({ resource: 'AquiferOpenStudyNotes', book: 'JOS', content: { eng }, anchors: table('0'.repeat(64)) });
  assert.equal(stale.report.anchored, 0);
  assert.deepEqual(stale.report.stale, [id]);
  assert.equal(stale.files.get('jos001.gilyon.json').annotations.find((a) => a.id === id).target.selector.type, 'Passage');
});

test('input in another shape is refused, not half converted', async () => {
  const eng = await fixture('aosn-jos-eng.json');
  const broken = eng.map((x, i) => (i === 2 ? { ...x, index_reference: 'JOS 1:3' } : x));
  await assert.rejects(convert({ resource: 'AquiferOpenStudyNotes', book: 'JOS', content: { eng: broken } }), AquiferFormatError);
  await assert.rejects(convert({ resource: 'AquiferOpenStudyNotes', book: 'JOS', content: { eng: { notes: eng } } }), AquiferFormatError);
  await assert.rejects(convert({ resource: 'AquiferOpenStudyNotes', book: 'GEN', content: { eng } }), AquiferFormatError);
});

test('a reader answers the collection from memory and checks the hash', async () => {
  const c = await convert({ resource: 'AquiferOpenStudyNotes', book: 'JOS', content: await content() });
  const read = reader(c);
  const manifest = await read(c.manifestUrl);
  const entry = manifest.files[0];
  const url = new URL(entry.path, c.manifestUrl).href;
  assert.equal((await read(url, entry.sha256)).annotations.length, entry.annotations);
  await assert.rejects(read(url, '0'.repeat(64)));
  await assert.rejects(read('https://example.org/other.json'));
});

test('load fetches a file once, gives every caller its own copy, and tries a failed file again', async () => {
  const files = await content(), asked = [];
  const id = `${HOME}/a/18491`, manifestUrl = 'https://example.org/t/manifest.json';
  const digest = await sha256(new TextEncoder().encode(files.eng.find((x) => x.reference_id === 18491).content));
  const target = { text: 'heb', selector: { type: 'Words', ref: 'JOS 1:6', words: ['o060010060011'] }, anchoring: { status: 'authored' } };
  let down = true;
  const fetcher = async (url) => {
    asked.push(url);
    const lang = /\/(\w+)\/json\/06\.content\.json$/.exec(url)?.[1];
    const body = lang ? files[lang] : url === manifestUrl ? { texts: {}, files: [{ path: 'jos001.gilyon.json', books: ['JOS'] }] }
      : { annotations: [{ id, target, 'x-anchoredOn': { sha256: digest } }] };
    const status = down ? 503 : body ? 200 : 404;
    return { ok: status === 200, status, json: async () => structuredClone(body) };
  };
  const read = () => load({ resource: 'AquiferOpenStudyNotes', book: 'JOS', languages: ['fra', 'deu'], anchors: manifestUrl, fetcher });
  clearCache();
  await assert.rejects(read(), /HTTP 503/);
  down = false; asked.length = 0;
  const first = await read();
  assert.equal(asked.length, 5);                             // three languages, the table's manifest and its one file
  assert.deepEqual(first.report.missing, ['deu']);
  assert.equal(first.report.anchored, 1);
  const before = JSON.stringify([...first.files]);
  first.files.get('jos001.gilyon.json').annotations.find((a) => a.id === id).target.selector.words.push('changed');
  const second = await read();
  assert.equal(asked.length, 5);
  assert.equal(JSON.stringify([...second.files]), before);
  clearCache();
  await read();
  assert.equal(asked.length, 10);
});
