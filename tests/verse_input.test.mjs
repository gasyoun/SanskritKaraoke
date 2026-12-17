/** No npm packages needed: node --test tests/verse_input.test.mjs */
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { test } from 'node:test';

const base = new URL('../', import.meta.url);
const source = await readFile(new URL('src/core/translit.js', base));
const { splitVerseHalves, syllabifyIast, devToIast } =
  await import('data:text/javascript;base64,' + source.toString('base64'));
const canonical = JSON.parse(await readFile(new URL('verses/data/subh_2745.json', base), 'utf8'));
const [a, b] = [canonical.s1, canonical.s2];
const stream = text => syllabifyIast(devToIast(text)).map(x => x.syl);
const strip = s => s.replace(/\s*[।॥]+\s*$/u, '');
const expected = [stream(a), stream(b)];
const assembled = value => splitVerseHalves(value).map(stream);

test('real verse: two authoritative half-lines keep their exact text', () => {
  assert.deepEqual(splitVerseHalves(a + '\n' + b), [a, b]);
  assert.deepEqual(expected.map(x => x.length), [16, 16]);
});
test('pasting the same real verse onto one line does not duplicate either half', () => {
  assert.deepEqual(assembled(a + ' ' + b), expected);
  assert.notDeepEqual(expected[0], expected[1]);
});
test('CRLF, empty surrounding rows and an internal blank line are harmless', () => {
  assert.deepEqual(assembled('\r\n' + a + '\r\n \r\n' + b + '\r\n'), expected);
});
const padas = ['रामः', 'अस्ति', 'सीता', 'वदति'];
const p = padas.map(stream);
test('four pādas: every original syllable survives exactly once, in order', () => {
  assert.deepEqual(assembled(padas.join('\n')), [[...p[0], ...p[1]], [...p[2], ...p[3]]]);
});
test('coda at an explicit pāda boundary does not move into the next pāda', () => {
  const units = ['तत्', 'अपि', 'अ', 'इ'];
  const s = units.map(stream);
  assert.deepEqual(assembled(units.join('\n')), [[...s[0], ...s[1]], [...s[2], ...s[3]]]);
});
test('four explicitly marked pādas on one line group exactly as four rows', () => {
  assert.deepEqual(assembled(padas.join('।') + '॥१२॥'), assembled(padas.join('\n')));
});
test('a separate trailing verse number is decoration, not an extra word or line', () => {
  const halves = splitVerseHalves(strip(a) + '\n' + strip(b) + '\n॥१२॥');
  assert.ok(halves[1].endsWith('॥१२॥'));
  assert.deepEqual(halves.map(stream), expected);
});
test('three-line A/A/B must not pass simply because A and B have equal counts', () => {
  assert.throws(() => splitVerseHalves([a, a, b].join('\n')));
});
test('a separate invocation is not discarded or assigned to the wrong half', () => {
  assert.throws(() => splitVerseHalves(['ॐ', a, b].join('\n')));
});
for (const [name, input] of [
  ['single unmarked half', strip(a)], ['only punctuation', '॥१२॥'],
  ['a numeral as the leading row', '१\n' + a + '\n' + b],
  ['empty', ' \n\t'], ['unresolved foreign word', 'रामः hello\nसीता'],
  ['unpronounceable pāda', ['रामः', 'त्', 'सीता', 'वदति'].join('\n')],
  ['three segments on one row', 'अ।इ।उ'], ['five segments', 'अ।इ।उ।ए।ओ'],
]) test('explicit refusal: ' + name, () => assert.throws(() => splitVerseHalves(input)));
for (const [name, sep] of [['daṇḍa', '।'], ['ASCII bar', '|'], ['tab', '\t'], ['NBSP', '\u00a0']])
  test('two independent vowels are not the diphthong ai: ' + name, () => {
    assert.deepEqual(stream('अ' + sep + 'इ'), ['a', 'i']);
    assert.deepEqual(stream('ऐ'), ['ai']);
  });

test('all 320 stored text labels remain attached to the same index on ten named verses', async () => {
  const ref = JSON.parse(await readFile(new URL('tests/fixtures/h5227_gold_attacks.json', base), 'utf8'));
  let n = 0;
  for (const [id, row] of Object.entries(ref.verses)) {
    const verse = JSON.parse(await readFile(new URL('verses/data/' + id + '.json', base), 'utf8'));
    const got = assembled(verse.s1 + '\n' + verse.s2).flat();
    assert.deepEqual(got.map((syl, i) => ({i, syl})), row.labels.map(({i, syl}) => ({i, syl})), id);
    n += got.length;
  }
  assert.equal(n, 320);
});

test('editorial hyphens in a sung compound are not inferred acoustic pauses', () => {
  const marked = 'द्वन्द्वैर्-विमुक्ताः';
  assert.deepEqual(stream(marked), stream(marked.replace('-', '')));
});
test('a numeric chapter/verse prefix and final chapter-verse suffix stay in the display text', () => {
  const halves = splitVerseHalves('३।७ रामः । सीता ॥२-७१॥');
  assert.deepEqual(halves, ['३।७ रामः ।', 'सीता ॥२-७१॥']);
  assert.deepEqual(halves.map(stream), [stream('रामः'), stream('सीता')]);
});
