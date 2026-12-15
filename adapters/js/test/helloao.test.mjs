// Tests of the HelloAO adapter on rows written for them (no network, no text of the sources).
//   node --test adapters/js/test/*.test.mjs
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { COMMENTARIES, CROSS_REFERENCES, HelloaoFormatError, LEXICON, convert, convertLexicon, entryOf, html, labelled, lexicon, load, reader, sha256 } from '../helloao.mjs';

const refs = (number, content, licenseUrl = CROSS_REFERENCES.licenseUrl) => ({ dataset: { licenseUrl }, book: { id: 'JOS' }, chapter: { number, content } });
const notes = (id, number, content, introduction) => ({ commentary: { licenseUrl: COMMENTARIES[id].licenseUrl }, book: { id: 'JOS' },
  chapter: { number, content: content.map(([n, ...c]) => ({ type: 'verse', number: n, content: c })), introduction } });
const of = (c, path) => c.files.get(path);

test('cross references: best first, voted-down ones left out', async () => {
  const chapter = refs(1, [{ verse: 1, references: [{ book: 'DEU', chapter: 1, verse: 38, score: 6 },
    { book: 'DEU', chapter: 34, verse: 9, endVerse: 12, score: 11 }, { book: 'ACT', chapter: 7, verse: 45, score: -3 }] },
  { verse: 2, references: [{ book: 'GEN', chapter: 1, verse: 1, score: -1 }] }]);
  const c = await convert({ source: 'cross-references', book: 'JOS', chapters: [chapter] });
  const [a, ...rest] = of(c, 'jos001.gilyon.json').annotations;
  assert.equal(rest.length, 0);
  assert.deepEqual(a.links.map((l) => [l.target.selector.ref, l['x-score']]), [['DEU 34:9-12', 11], ['DEU 1:38', 6]]);
  assert.equal(c.report.belowScore, 2);
  const one = await convert({ source: 'cross-references', book: 'JOS', chapters: [chapter], top: 1 });
  assert.equal(one.report.references, 1);
  assert.equal(c.manifest.files[0].sha256, await sha256(c.bytes.get('jos001.gilyon.json')));
});

test('commentary: a note at the verses it opens with, and the file covers them', async () => {
  const c = await convert({ source: 'commentary:tyndale', book: 'JOS', chapters: [notes('tyndale', 1, [[1, '1:1-9 One.', '1:1–2:3 Two.', 'Intro three.', '1:1-9 Four.']])] });
  const got = of(c, 'jos001.gilyon.json').annotations;
  assert.deepEqual(got.map((a) => a.target.selector.ref), ['JOS 1:1-9', 'JOS 1:1-2:3', 'JOS 1:1', 'JOS 1:1-9']);
  assert.equal(new Set(got.map((a) => a.id)).size, 4);
  assert.equal(c.manifest.files[0].ref, 'JOS 1-2');
  assert.equal(of(c, 'eng/jos001.gilyon-bodies.json').entries[0].body[0].value, '<p>1:1-9 One.</p>');
});

test('introductions only where they belong to the chapter', async () => {
  const run = async (id) => of(await convert({ source: `commentary:${id}`, book: 'JOS', chapters: [notes(id, 1, [[1, 'A.', 'B.']], 'Opening.')] }), 'jos001.gilyon.json').annotations;
  assert.deepEqual((await run('matthew-henry')).map((a) => a.category[0]), ['gilyon:note/introduction', 'gilyon:note/study']);
  assert.equal((await run('barnes')).length, 1);
});

test('wording: paragraphs, leftover markup, nothing executable', () => {
  assert.equal(html('a\n\nb &uuml;&#8217; </ol><b>c</b>'), '<p>a</p><p>b ü’ c</p>');
  assert.equal(html('&lt;script&gt;x'), '<p>&lt;script&gt;x</p>');
  assert.equal(html('2 < 3 & 4'), '<p>2 &lt; 3 &amp; 4</p>');
  assert.equal(labelled('2:1 x', 'JOS', 1), null);
});

test('refuses another licence, another shape, an unknown source', async () => {
  const bad = (chapters) => convert({ source: 'cross-references', book: 'JOS', chapters });
  await assert.rejects(bad([refs(1, [], 'https://example.org/')]), HelloaoFormatError);
  await assert.rejects(bad([refs(1, [{ verse: 1, references: [{ book: 'XXX', chapter: 1, verse: 1, score: 1 }] }])]), HelloaoFormatError);
  await assert.rejects(convert({ source: 'commentary:geneva', book: 'JOS', chapters: [] }), /unknown HelloAO source/);
});

test('load: only the chapters asked for; one the source lacks is named', async () => {
  const asked = [];
  const fetcher = async (url) => { asked.push(url); return url.endsWith('/1.json') ? Response.json(refs(1, [{ verse: 1, references: [{ book: 'GEN', chapter: 1, verse: 1, score: 1 }] }])) : new Response('', { status: 404 }); };
  const c = await load({ source: 'cross-references', book: 'JOS', chapters: [1, 2], fetcher });
  assert.equal(asked.length, 2);
  assert.deepEqual(c.report.missing, [2]);
  assert.equal((await reader(c)(c.manifestUrl)).files.length, 1);
});

const entry = (id, language, senses) => ({ dataset: { licenseUrl: LEXICON.licenseUrl }, entry: { id, language, senses } });

test('lexicon: numbers that are not Strong\'s have no entry', async () => {
  assert.deepEqual(['hbo:0871a', 'hbo:1886a', 'hbo:0430', 'hbo:1254a', 'grc:26', 'arc:0426', 'x'].map(entryOf), [null, null, 'H0430', 'H1254', 'G0026', 'H0426', null]);
  const asked = [];
  const fetcher = async (url) => { asked.push(url); return Response.json(entry('H0430', 'hebrew', [{ id: 'H0430G', lemma: 'אֱלֹהִים', transliteration: 'e.lo.him', gloss: 'God', definition: 'long' }])); };
  const r = await lexicon({ lexemes: ['hbo:0430', 'hbo:0430', 'hbo:0871a'], fetcher });
  assert.equal(asked.length, 1);
  assert.deepEqual(r.report.noEntry, ['hbo:0871a']);
  assert.deepEqual(r.annotations[0].target, { selector: { type: 'Lexeme', lexeme: 'hbo:0430' } });
  assert.ok(!JSON.stringify(r).includes('long'));
});

test('lexicon: Greek definitions are given, Hebrew ones on request', () => {
  const he = { 'hbo:0430': entry('H0430', 'hebrew', [{ id: 'H0430G', lemma: 'א', gloss: 'God', definition: 'long' }]) };
  assert.match(convertLexicon({ entries: he, hebrewDefinitions: true }).annotations[0].body[0].value, /long/);
  const el = { 'grc:3056': entry('G3056', 'greek', [{ id: 'G3056', lemma: 'λόγος', gloss: 'word', definition: 'long' }]) };
  assert.match(convertLexicon({ entries: el }).annotations[0].body[0].value, /long/);
  assert.throws(() => convertLexicon({ entries: { 'grc:1': el['grc:3056'] } }), HelloaoFormatError);
});
