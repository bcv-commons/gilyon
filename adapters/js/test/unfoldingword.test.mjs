// Tests of the unfoldingWord adapter on notes written for them (no network, no text of the source).
//   node --test adapters/js/test/*.test.mjs
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { HOME, NUMBERING, UnfoldingwordFormatError, clearCache, convert, greekWords, hebrewWords, load, notesOf, notesUrl, numbering, releaseUrl, resolve,
  sha256, wording, wordsUrl } from '../unfoldingword.mjs';

const HEAD = 'Reference\tID\tTags\tSupportReference\tQuote\tOccurrence\tNote';
const xml = (words) => words.map(([id, text, n]) => `<w class="noun"\n xml:id="${id}"\n strongnumberx="${n}"\n lemma="x">${text}</w>`).join('\n');
// Malachi 3:19 of the Hebrew Bible is 4:1 in English Bibles
const MAL3 = xml([['o390030190021', 'הִנֵּ֤ה', '2009'], ['o390030190011', 'כִּֽי', '3588a'], ['o390030190031', 'הַ', '1886a'], ['o390030190032', 'יּוֹם֙', '3117'],
  ['o390030190041', 'כִּֽי', '3588a'], ['o390030190051ה', '', 'x']]);
const verses = { 'MAL 3:19': 'MAL 4:1', 'PSA 3:1': 'PSA 3:title', 'PSA 3:2': 'PSA 3:1', '1SA 21:1': '1SA 20:42', '1SA 21:2': '1SA 21:1' };
const all = (c) => [...c.files].filter(([p]) => /gilyon\.json$/.test(p)).flatMap(([, d]) => d.annotations);

test('words of a chapter, in order, without parts that have no identifier', () => {
  const w = hebrewWords(MAL3);
  assert.deepEqual(w.map((x) => x.id.slice(-3)), ['011', '021', '031', '032', '041']);
  assert.equal(w[0].lexeme, 'hbo:3588a');
  assert.equal(hebrewWords(xml([['o070090410032', 'ארוּמָ֑ה', '1886a|0725']]))[0].lexeme, undefined);   // two numbers are not one lexeme
  assert.throws(() => hebrewWords('<chapter/>'), UnfoldingwordFormatError);
  assert.equal(wordsUrl('1SA', 3).split('/').at(-1), '09-1Sa-003-lowfat.xml');
  assert.equal(wordsUrl('HOS', 1).split('/').at(-1), '28-HOS-001-lowfat.xml');
});

test('English verses in the numbering of the base text', () => {
  assert.deepEqual(numbering(verses, 'MAL')(4, 1), [[3, 19], [4, 1]]);   // 4:1 is dropped later: the base text has none
  assert.deepEqual(numbering(verses, 'PSA')(3, 'title'), [[3, 1]]);
  assert.deepEqual(numbering(verses, 'PSA')(3, 1), [[3, 2]]);
  assert.deepEqual(numbering(verses, 'PSA')(23, 'title'), [[23, 1]]);
  assert.deepEqual(numbering(verses, '1SA')(20, 42), [[20, 42], [21, 1]]);   // two verses that English Bibles join
});

test('a note is placed on the words it quotes, in the numbering of the base text', async () => {
  const notes = [HEAD, '4:intro\tab01\t\t\t\t0\t# Malachi 4', '4:1\tab02\t\trc://*/ta/man/translate/figs-idiom\tהַ⁠יּוֹם֙\t1\tOn the day. See [3:2](../03/02.md).\\nMore.',
    '4:1\tab03\t\t\tכִּֽי\t2\tSecond.', '4:1\tab04\t\t\tאֶרֶץ\t1\tNot there.'].join('\n');
  const c = await convert({ book: 'MAL', notes, words: new Map([[3, hebrewWords(MAL3)]]), verses, revision: 'v1' });
  const [intro, day, second, none] = all(c);
  assert.deepEqual(intro.target, { text: 'ref', selector: { type: 'Passage', ref: 'MAL 4' } });
  assert.equal(day.id, `${HOME}/en_tn/a/MAL.ab02`);
  assert.deepEqual(day.target.selector.words, ['o390030190031', 'o390030190032']);
  assert.equal(day.target.selector.ref, 'MAL 3:19');
  assert.deepEqual(day.target.anchoring, { status: 'derived', method: 'quote-occurrence/1', tier: 'high' });
  assert.deepEqual(day.category, ['gilyon:note/translation', 'uw:figs-idiom']);
  assert.equal(day.links[0].target.selector.ref, 'MAL 3:2');
  assert.deepEqual(second.target.selector.words, ['o390030190041']);
  assert.deepEqual(none.target, { text: 'ref', selector: { type: 'Passage', ref: 'MAL 4:1' }, anchoring: { status: 'unresolved' } });
  assert.deepEqual(c.manifest.files[0].ref, 'MAL 3-4');   // where the file's annotations are, in either numbering
  assert.equal(c.files.get('eng/mal004.gilyon-bodies.json').entries[1].body[0].value, 'On the day. See [3:2](bible:MAL.3:2).\nMore.');
  for (const f of c.manifest.files) assert.equal(f.sha256, await sha256(c.bytes.get(f.path)));
});

test('a Hebrew word without vowels is found by its letters or among words that agree, never alone by its place', () => {
  const w = hebrewWords(MAL3);
  assert.equal(resolve(w, 'עבד', 1, 'heb'), null);
  assert.equal(resolve(w, 'הנה', 1, 'heb').pieces[0][0][0].id, 'o390030190021');
  const r = resolve(w, 'כִּֽי עבד', 1, 'heb');
  assert.deepEqual([r.tier, r.detail, r.pieces[0].length], ['medium', 'KETIV', 2]);
});

test('Greek: accents of pitch and case do not count, spelling lowers the grade', () => {
  const w = greekWords({ verses: { 1: [{ words: ['Ὁ', 'Ἰωάνης', 'ἀλλ', 'αὐτὸν'].map((surface, i) => ({ id: `4300100100${i + 1}`, surface })) }] } });
  assert.equal(resolve(w, 'αὐτόν', 1, 'grc').tier, 'high');
  assert.equal(resolve(w, 'ὁ', 1, 'grc').tier, 'high');
  assert.deepEqual([resolve(w, 'ὁ Ἰωάννης', 1, 'grc').tier, resolve(w, 'ὁ Ἰωάννης', 1, 'grc').detail], ['medium', 'SPELLING']);
  assert.equal(resolve(w, 'ἀλλὰ', 1, 'grc').detail, 'SPELLING');
  assert.equal(resolve(w, 'ὁ & αὐτόν', 1, 'grc').pieces.length, 2);
  assert.equal(resolve(w, 'Πέτρος', 1, 'grc'), null);
});

test('links between notes become Scripture links, with the range their label names', () => {
  assert.deepEqual(wording('[1:1–2:3](../01/01.md), [Acts](../../act/02/intro.md)', 'GEN'),
    { value: '[1:1–2:3](bible:GEN.1:1-2:3), [Acts](bible:ACT.2)', references: ['GEN 1:1-2:3', 'ACT 2'] });
});

test('a broken row is named, another table is refused', () => {
  const r = notesOf([HEAD, '1:1\tab01\t\t\t\t0\tGood.', '1:1\tab02\t\tbroken'].join('\n'));
  assert.deepEqual([r.rows.length, r.malformed], [1, ['1:1 ab02']]);
  assert.throws(() => notesOf('Book\tChapter\tVerse\n1\t2\t3'), UnfoldingwordFormatError);
});

test('load reads the latest release, and only the chapters of words the notes need', async () => {
  clearCache();
  const asked = [], notes = [HEAD, '3:1\tab01\t\t\tכִּֽי\t1\tOther chapter.', '4:1\tab02\t\t\tכִּֽי\t1\tHere.'].join('\n');
  const answers = { [releaseUrl()]: () => Response.json({ tag_name: 'v7' }), [NUMBERING]: () => Response.json({ map: verses }),
    [notesUrl('MAL', 'v7')]: () => new Response(notes), [wordsUrl('MAL', 3)]: () => new Response(MAL3) };
  const c = await load({ book: 'MAL', chapters: [4], fetcher: async (url) => { asked.push(url); return answers[url]?.() ?? new Response(null, { status: 404 }); } });
  assert.deepEqual(asked.sort(), Object.keys(answers).sort());
  assert.deepEqual([c.report.notes, c.report.high], [1, 1]);
  assert.match(c.manifest.description, /src\/tag\/v7\/tn_MAL/);
  clearCache();
});
