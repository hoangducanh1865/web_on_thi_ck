import { gradeNumeric } from './grading.js';

function Body({ q, value, onChange, locked, reveal }) {
  return (
    <label class="numeric">
      <span>Đáp số</span>
      <input
        inputMode="decimal"
        autoComplete="off"
        value={value ?? ''}
        disabled={locked}
        onInput={(e) => onChange(e.currentTarget.value)}
      />
      {reveal && <span class="hint">Đáp án: {q.answer[0]}</span>}
    </label>
  );
}

export const numeric = {
  Body,
  grade: gradeNumeric,
  answered: (value) => Boolean(String(value ?? '').trim()),
  instant: () => false,
  pick: (q, value) => value,
};
