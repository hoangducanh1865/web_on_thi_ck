import { loadSubject } from './data.js';
import { go } from './router.js';
import { dayNumber, reschedule } from './spaced.js';
import { addAttempt, clearSession, getSchedule, saveSession, setSchedule, updateAttempt, updateWrong } from './store.js';
import { TYPES } from './types/index.js';

const shuffle = (list) => {
  const out = [...list];
  for (let i = out.length - 1; i > 0; i -= 1) {
    const j = Math.floor(Math.random() * (i + 1));
    [out[i], out[j]] = [out[j], out[i]];
  }
  return out;
};

export function start({ subject, title, mode, ids, timeLimitMin = 0, shuffled = false }) {
  const now = Date.now();
  saveSession({
    subject,
    title,
    mode,
    ids: shuffled ? shuffle(ids) : ids,
    answers: {},
    checked: {},
    cursor: 0,
    startedAt: now,
    deadline: mode === 'exam' && timeLimitMin ? now + timeLimitMin * 60000 : null,
  });
  go(`s/${subject}/quiz`);
}

const total = (items, key) => items.reduce((sum, i) => sum + i[key], 0);

// Updates the retry set and, in subjects that set `spaced`, the review schedule.
function track(subject, items) {
  updateWrong(subject, items);
  loadSubject(subject)
    .then(({ spaced }) => {
      if (spaced) setSchedule(subject, reschedule(getSchedule(subject), items, dayNumber(Date.now()), spaced));
    })
    .catch(() => {});
}

// Scores every question with its type's grader and stores the attempt for review.
export function finish(session, questions) {
  // A practice run can stop early: untouched questions are neither wrong nor scored.
  const counted =
    session.mode === 'exam' ? questions : questions.filter((q) => TYPES[q.type].answered(session.answers[q.id]));
  const items = counted.map((q) => {
    const value = session.answers[q.id];
    return { id: q.id, value, ...TYPES[q.type].grade(q, value) };
  });
  const now = Date.now();
  const attempt = {
    id: String(now),
    subject: session.subject,
    title: session.title,
    mode: session.mode,
    at: now,
    durationSec: Math.round((now - session.startedAt) / 1000),
    score: total(items, 'score'),
    max: total(items, 'max'),
    items,
  };
  addAttempt(attempt);
  track(session.subject, items);
  clearSession(session.subject);
  go(`s/${session.subject}/review/${attempt.id}`);
}

// Stores a self-graded essay in a finished attempt and returns the new attempt.
export function regrade(attempt, q, value) {
  const item = { id: q.id, value, ...TYPES[q.type].grade(q, value) };
  const items = attempt.items.map((i) => (i.id === q.id ? item : i));
  const next = { ...attempt, items, score: total(items, 'score'), max: total(items, 'max') };
  updateAttempt(next);
  track(attempt.subject, [item]);
  return next;
}
