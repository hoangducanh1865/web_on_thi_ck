import assert from 'node:assert/strict';
import { test } from 'node:test';
import { dayNumber, dueIds, reschedule } from '../src/spaced.js';

const STEPS = [1, 3, 7, 21];

test('a wrong answer comes back after each gap, then leaves', () => {
  let day = 100;
  let schedule = reschedule({}, [{ id: 'a', correct: false }], day, STEPS);
  for (const gap of STEPS) {
    assert.deepEqual(dueIds(schedule, day + gap - 1), []);
    day += gap;
    assert.deepEqual(dueIds(schedule, day), ['a']);
    schedule = reschedule(schedule, [{ id: 'a', correct: true }], day, STEPS);
  }
  assert.deepEqual(schedule, {});
});

test('a new mistake restarts the gaps', () => {
  const schedule = reschedule({ a: { step: 2, day: 100 } }, [{ id: 'a', correct: false }], 100, STEPS);
  assert.deepEqual(schedule, { a: { step: 0, day: 101 } });
});

test('early right answers, unknown questions and ungraded essays change nothing', () => {
  const before = { a: { step: 1, day: 105 } };
  const items = [{ id: 'a', correct: true }, { id: 'b', correct: true }, { id: 'c', correct: null }];
  assert.deepEqual(reschedule(before, items, 100, STEPS), before);
});

test('days follow the local calendar', () => {
  assert.equal(dayNumber(new Date(2026, 11, 22, 0, 1)) - dayNumber(new Date(2026, 11, 21, 23, 59)), 1);
});
