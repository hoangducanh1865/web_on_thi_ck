import assert from 'node:assert/strict';
import { test } from 'node:test';
import { gradeChoice, gradeEssay, gradeNumeric, gradeOpen, parseNumber } from '../src/types/grading.js';

test('mcq needs the exact option', () => {
  const q = { type: 'mcq', answer: [2] };
  assert.equal(gradeChoice(q, [2]).correct, true);
  assert.equal(gradeChoice(q, [1]).score, 0);
  assert.equal(gradeChoice(q, undefined).correct, false);
});

test('multi has no partial credit and ignores order', () => {
  const q = { type: 'multi', answer: [0, 2, 3] };
  assert.equal(gradeChoice(q, [3, 0, 2]).score, 1);
  assert.equal(gradeChoice(q, [0, 2]).score, 0);
  assert.equal(gradeChoice(q, [0, 1, 2, 3]).score, 0);
});

test('numeric accepts a decimal comma and the tolerance', () => {
  const q = { answer: [0.143], tolerance: 0.001 };
  assert.equal(gradeNumeric(q, '0,143').correct, true);
  assert.equal(gradeNumeric(q, '0.1435').correct, true);
  assert.equal(gradeNumeric(q, '0.2').correct, false);
  assert.equal(gradeNumeric(q, '').correct, false);
  assert.equal(parseNumber('abc'), null);
});

test('essay score comes from the server result', () => {
  assert.deepEqual(gradeEssay({ points: 2 }, undefined), { correct: null, score: 0, max: 2 });
  assert.equal(gradeEssay({ points: 2 }, { total: 1.5 }).score, 1.5);
});

test('open question is pending until the solution is shown, then scores the ticks', () => {
  const q = { type: 'open', points: 2, rubric: [{ points: 1 }, { points: 0.5 }, { points: 0.5 }] };
  assert.deepEqual(gradeOpen(q, { text: 'x' }), { correct: null, score: 0, max: 2, pending: true });
  assert.deepEqual(gradeOpen(q, { shown: true, ticks: [0, 2] }), { correct: false, score: 1.5, max: 2 });
  assert.equal(gradeOpen(q, { shown: true, ticks: [0, 1, 2] }).correct, true);
});
