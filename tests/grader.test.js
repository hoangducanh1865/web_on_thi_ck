import assert from 'node:assert/strict';
import { test } from 'node:test';
import { cacheKey, extractJson, loadQuestion, toResult } from '../api/_lib/grader.js';

const rubric = {
  questionId: 'xstk-x-1',
  rubricVersion: 1,
  points: 1,
  steps: [
    { id: 'a', title: 'A', points: 0.5, levels: [0, 0.25, 0.5], criteria: '' },
    { id: 'b', title: 'B', points: 0.5, levels: [0, 0.5], criteria: '' },
  ],
};
const reply = (a, b, extra = {}) => ({
  legible: true,
  transcript: 'x = 1',
  steps: [
    { id: 'a', awarded: a, justification: 'ok' },
    { id: 'b', awarded: b, justification: 'ok' },
  ],
  ...extra,
});

test('fenced JSON is parsed', () => {
  assert.deepEqual(extractJson('```json\n{"a": 1}\n```'), { a: 1 });
  assert.throws(() => extractJson('no json here'));
});

test('the total is computed here, not read from the reply', () => {
  assert.equal(toResult(reply(0.25, 0.5, { total: 99 }), rubric).total, 0.75);
});

test('scores outside the allowed levels are refused', () => {
  assert.throws(() => toResult(reply(0.3, 0.5), rubric), /allowed level/);
});

test('a missing step is refused', () => {
  const bad = reply(0.5, 0.5);
  bad.steps.pop();
  assert.throws(() => toResult(bad, rubric), /missing step b/);
});

test('an unreadable submission scores zero whatever the model said', () => {
  const result = toResult(reply(0.5, 0.5, { legible: false }), rubric);
  assert.equal(result.total, 0);
  assert.equal(result.legible, false);
  assert.equal(toResult(reply(0.5, 0.5, { transcript: '  ' }), rubric).total, 0);
});

test('the cache key changes with file bytes, question, rubric version and model', () => {
  const files = [{ bytes: new Uint8Array([1, 2, 3]) }];
  const base = cacheKey(files, 'q', 1, 'm');
  assert.equal(base, cacheKey([{ bytes: new Uint8Array([1, 2, 3]) }], 'q', 1, 'm'));
  assert.notEqual(base, cacheKey([{ bytes: new Uint8Array([1, 2, 4]) }], 'q', 1, 'm'));
  assert.notEqual(base, cacheKey(files, 'r', 1, 'm'));
  assert.notEqual(base, cacheKey(files, 'q', 2, 'm'));
  assert.notEqual(base, cacheKey(files, 'q', 1, 'n'));
});

test('path traversal in a question id is refused', async () => {
  assert.equal(await loadQuestion('../../.env'), null);
  assert.equal(await loadQuestion('xstk-does-not-exist'), null);
  assert.notEqual(await loadQuestion('xstk-de1-cau1'), null);
});
