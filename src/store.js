// All localStorage access goes through here: private windows and full quotas must not break the app.
const PREFIX = 'ot:';

function read(key, fallback) {
  try {
    const raw = localStorage.getItem(PREFIX + key);
    return raw === null ? fallback : JSON.parse(raw);
  } catch {
    return fallback;
  }
}

function write(key, value) {
  try {
    localStorage.setItem(PREFIX + key, JSON.stringify(value));
  } catch {
    /* progress stays in memory for this visit */
  }
}

function remove(key) {
  try {
    localStorage.removeItem(PREFIX + key);
  } catch {
    /* nothing to clean up */
  }
}

const HISTORY_LIMIT = 50;

export const getTheme = () => read('theme', null);
export const setTheme = (theme) => write('theme', theme);

export const getSession = (subject) => read(`session:${subject}`, null);
export const saveSession = (session) => write(`session:${session.subject}`, session);
export const clearSession = (subject) => remove(`session:${subject}`);

export const getHistory = (subject) => read(`history:${subject}`, []);
export const getAttempt = (subject, id) => getHistory(subject).find((a) => a.id === id) ?? null;
export function addAttempt(attempt) {
  const history = [attempt, ...getHistory(attempt.subject)].slice(0, HISTORY_LIMIT);
  write(`history:${attempt.subject}`, history);
}

// Replaces one attempt, after its essays were self-graded on the review page.
export function updateAttempt(attempt) {
  const history = getHistory(attempt.subject).map((a) => (a.id === attempt.id ? attempt : a));
  write(`history:${attempt.subject}`, history);
}

export const getWrong = (subject) => read(`wrong:${subject}`, []);

// A question stays in the retry set until the student answers it correctly.
export function updateWrong(subject, items) {
  const wrong = new Set(getWrong(subject));
  for (const item of items) {
    if (item.correct === true) wrong.delete(item.id);
    if (item.correct === false) wrong.add(item.id);
  }
  write(`wrong:${subject}`, [...wrong]);
}

// Spaced review by question id: { step, day }. Rules in spaced.js.
export const getSchedule = (subject) => read(`due:${subject}`, {});
export const setSchedule = (subject, schedule) => write(`due:${subject}`, schedule);

// Vocabulary words picked for the learning loop, by subject.
export const getPicked = (subject) => read(`picked:${subject}`, []);
export const setPicked = (subject, ids) => write(`picked:${subject}`, ids);
