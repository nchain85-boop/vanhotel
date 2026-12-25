import test from 'node:test';
import assert from 'node:assert/strict';
import { STEPS, PLACES, TOTAL, VAN, spent, saved, left, nightsLeft, money, tidy } from '../js/rules.js';
import { WORDS, say, setLang } from '../js/words.js';

test('the bill adds up', () => {
  assert.equal(spent(0), VAN);
  assert.equal(TOTAL, VAN + STEPS.reduce((a, s) => a + s.price, 0));
  assert.equal(TOTAL, 9930);
  assert.equal(spent(99), TOTAL);
});
test('nights count down to nothing and stay there', () => {
  assert.equal(nightsLeft([], 'lake'), 8);
  assert.equal(nightsLeft(Array(7).fill('lake'), 'lake'), 1);
  assert.equal(nightsLeft(Array(8).fill('lake'), 'lake'), 0);
  assert.equal(left(Array(60).fill('lake')), 0);
  assert.equal(saved(['lake', 'snow', 'city']), PLACES.reduce((a, p) => a + p.hotel, 0));
});
test('money reads properly', () => { assert.equal(money(9930), '¥9,930'); assert.equal(money(420), '¥420'); });
test('a damaged saved visit does no harm', () => {
  for (const bad of [null, 'x', { step: 'NaN', nights: 'lake', paint: 'constructor', fabric: '__proto__' }, { step: 99, nights: ['moon', 'lake'] }]) {
    const t = tidy(bad); assert.ok(t.step >= 0 && t.step <= 7); assert.equal(t.paint, 'tangerine'); assert.equal(t.fabric, 'teal'); assert.ok(t.nights.every((n) => n === 'lake'));
  }
});
test('every sentence has both languages and the same blanks', () => {
  const blanks = (s) => (s.match(/\{\w+\}/g) || []).sort().join();
  for (const [k, [en, zh]] of Object.entries(WORDS)) { assert.ok(en && zh, k); assert.equal(blanks(en), blanks(zh), k); }
  setLang('zh'); assert.equal(say('job', { n: 3 }), '第 3 步，共 7 步'); setLang('en');
});
