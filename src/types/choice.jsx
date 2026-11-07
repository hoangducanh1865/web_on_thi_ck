import { gradeChoice } from './grading.js';

const LETTERS = 'ABCDEFGH';

function optionState(q, value, index, reveal) {
  const picked = value?.includes(index);
  if (!reveal) return picked ? 'picked' : '';
  if (q.answer.includes(index)) return 'right';
  return picked ? 'wrong' : 'dim';
}

function Body({ q, value, onChange, locked, reveal }) {
  const multi = q.type === 'multi';
  return (
    <div class="options" role={multi ? 'group' : 'radiogroup'}>
      {multi && <p class="hint">Chọn tất cả đáp án đúng</p>}
      {q.options.map((html, i) => (
        <button
          type="button"
          key={i}
          class={`option ${optionState(q, value, i, reveal)}`}
          role={multi ? 'checkbox' : 'radio'}
          aria-checked={Boolean(value?.includes(i))}
          disabled={locked}
          onClick={() => onChange(toggle(q, value, i))}
        >
          <span class="key">{LETTERS[i]}</span>
          <span class="text" dangerouslySetInnerHTML={{ __html: html }} />
          {reveal && q.answer.includes(i) && <span class="mark" aria-label="Đáp án đúng">✓</span>}
          {reveal && value?.includes(i) && !q.answer.includes(i) && <span class="mark" aria-label="Lựa chọn sai">✕</span>}
        </button>
      ))}
    </div>
  );
}

function toggle(q, value, index) {
  if (q.type !== 'multi') return [index];
  const list = value ?? [];
  const next = list.includes(index) ? list.filter((i) => i !== index) : [...list, index];
  return next.sort((a, b) => a - b);
}

export const choice = {
  Body,
  grade: gradeChoice,
  answered: (value) => Boolean(value?.length),
  // A single-answer question reveals as soon as it is picked; multi waits for "Kiểm tra".
  instant: (q) => q.type === 'mcq',
  pick: (q, value, index) => (index < q.options.length ? toggle(q, value, index) : value),
};
