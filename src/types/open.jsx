import { Refs } from '../views/QuestionParts.jsx';
import { gradeOpen } from './grading.js';

// A self-graded essay: write, open the model solution, then tick the points you made.
function Body({ q, value, onChange, locked, canReveal }) {
  const { text = '', shown = false, ticks = [] } = value ?? {};
  const set = (patch) => onChange({ text, shown, ticks, ...patch });
  const flip = (i) => set({ ticks: ticks.includes(i) ? ticks.filter((t) => t !== i) : [...ticks, i] });
  const { score, max } = gradeOpen(q, value);
  const open = shown || locked;
  return (
    <div class="essay">
      {open ? (
        <p class="prewrap written">{text || <span class="muted">Bạn làm câu này ngoài giấy hoặc để trống.</span>}</p>
      ) : (
        <textarea
          class="answer"
          rows={7}
          value={text}
          aria-label="Bài làm của bạn"
          placeholder="Viết lời giải ở đây, hoặc làm ra giấy."
          onInput={(e) => set({ text: e.currentTarget.value })}
        />
      )}
      {!open && canReveal && (
        <button type="button" class="primary" onClick={() => set({ shown: true })}>
          Xem lời giải và tự chấm
        </button>
      )}
      {!open && !canReveal && <p class="muted small">Câu tự luận được tự chấm sau khi nộp bài.</p>}
      {open && (
        <>
          <aside class="explain">
            <div dangerouslySetInnerHTML={{ __html: q.reference }} />
            <Refs refs={q.refs} />
          </aside>
          <fieldset class="rubric" disabled={locked}>
            <legend>
              Tích những ý bài làm của bạn có · {+score.toFixed(2)}/{max} điểm
            </legend>
            {q.rubric.map((r, i) => (
              <label key={i}>
                <input type="checkbox" checked={ticks.includes(i)} onChange={() => flip(i)} />
                <span class="grow" dangerouslySetInnerHTML={{ __html: r.text }} />
                <span class="tag">{r.points}</span>
              </label>
            ))}
          </fieldset>
        </>
      )}
    </div>
  );
}

export const open = {
  Body,
  grade: gradeOpen,
  answered: (value) => Boolean(value?.text?.trim() || value?.shown),
  instant: () => false,
  pick: (q, value) => value,
  ownReveal: true,
};
