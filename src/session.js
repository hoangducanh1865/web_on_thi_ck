import { addAttempt, clearSession, saveSession, updateWrong } from './store.js';
import { go } from './router.js';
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
    score: items.reduce((sum, i) => sum + i.score, 0),
    max: items.reduce((sum, i) => sum + i.max, 0),
    items,
  };
  addAttempt(attempt);
  updateWrong(session.subject, items);
  clearSession(session.subject);
  go(`s/${session.subject}/review/${attempt.id}`);
}
