// Pure grading rules, kept free of JSX so they can be unit tested in Node.
const sameSet = (a, b) => a.length === b.length && a.every((x) => b.includes(x));

export function gradeChoice(q, value) {
  const correct = Array.isArray(value) && sameSet(value, q.answer);
  return { correct, score: correct ? 1 : 0, max: 1 };
}

export function parseNumber(text) {
  const value = Number(String(text ?? '').trim().replace(/\s/g, '').replace(',', '.'));
  return Number.isFinite(value) ? value : null;
}

export function gradeNumeric(q, value) {
  const number = parseNumber(value);
  const correct = number !== null && value !== '' && Math.abs(number - q.answer[0]) <= (q.tolerance ?? 0);
  return { correct, score: correct ? 1 : 0, max: 1 };
}

export function gradeEssay(q, value) {
  if (!value) return { correct: null, score: 0, max: q.points };
  return { correct: null, score: value.total, max: q.points };
}

// The student ticks rubric points after reading the solution. Until then nothing is scored;
// 80% of the points counts as right for the retry set and the spaced schedule.
export function gradeOpen(q, value) {
  if (!value?.shown) return { correct: null, score: 0, max: q.points, pending: true };
  const score = q.rubric.reduce((sum, r, i) => sum + (value.ticks.includes(i) ? r.points : 0), 0);
  return { correct: score >= 0.8 * q.points - 1e-9, score, max: q.points };
}
