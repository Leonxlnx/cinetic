import assert from 'node:assert/strict';
import test from 'node:test';
import { hasCursiveLetter } from '../src/kit/cursive.ts';

test('only words with cursive letters opt out of character timing on a mixed line', () => {
  const words = 'مرحبا، API، 123، ١٢٣'.split(' ');
  assert.deepEqual(words.map(hasCursiveLetter), [true, false, false, false]);
});

test('an Arabic mark alone does not change Latin line spacing', () => {
  assert.equal(hasCursiveLetter('API\u0651،'), false);
  assert.equal(hasCursiveLetter('API مَرْحَبًا،'), true);
});
