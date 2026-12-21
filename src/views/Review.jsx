import 'katex/dist/katex.min.css';
import { useEffect, useState } from 'preact/hooks';
import { loadQuestions } from '../data.js';
import { regrade, start } from '../session.js';
import { getAttempt } from '../store.js';
import { TYPES } from '../types/index.js';
import { Explanation, QuestionHead } from './QuestionParts.jsx';
import { percent } from './Subject.jsx';

const minutes = (seconds) => `${Math.floor(seconds / 60)} phút ${seconds % 60} giây`;

// An essay handed in during an exam: the solution opens now, and the ticks are saved once.
function SelfGrade({ q, item, onSave }) {
  const [value, setValue] = useState({ text: '', ticks: [], ...item.value, shown: true });
  const Body = TYPES[q.type].Body;
  return (
    <>
      <Body q={q} value={value} onChange={setValue} />
      <button type="button" class="primary" onClick={() => onSave(value)}>
        Lưu điểm tự chấm
      </button>
    </>
  );
}

export default function Review({ subject, attemptId }) {
  const [attempt, setAttempt] = useState(() => getAttempt(subject, attemptId));
  const [questions, setQuestions] = useState(null);
  const [choice, setChoice] = useState(null);
  useEffect(() => {
    if (attempt) loadQuestions(subject, attempt.items.map((i) => i.id)).then(setQuestions);
  }, [subject, attemptId]);
  if (!attempt) return <p class="notice">Không tìm thấy bài làm này trên trình duyệt.</p>;

  const wrong = attempt.items.filter((i) => i.correct === false);
  const pending = attempt.items.filter((i) => i.pending);
  const lists = { pending, wrong, all: attempt.items };
  const shown = choice && lists[choice].length ? choice : ['pending', 'wrong', 'all'].find((k) => lists[k].length);
  const items = lists[shown] ?? [];
  const byId = new Map((questions ?? []).map((q) => [q.id, q]));
  const position = new Map(attempt.items.map((item, i) => [item.id, i + 1]));
  return (
    <section>
      <h1>{attempt.title}</h1>
      <div class="score">
        <strong>
          {+attempt.score.toFixed(2)}/{attempt.max}
        </strong>
        <span>{percent(attempt.score, attempt.max)}%</span>
        <span class="muted small">{minutes(attempt.durationSec)}</span>
      </div>
      <div class="chips">
        {pending.length > 0 && (
          <button type="button" class="chip" aria-pressed={shown === 'pending'} onClick={() => setChoice('pending')}>
            Chờ tự chấm ({pending.length})
          </button>
        )}
        {wrong.length > 0 && (
          <button type="button" class="chip" aria-pressed={shown === 'wrong'} onClick={() => setChoice('wrong')}>
            Câu sai ({wrong.length})
          </button>
        )}
        {wrong.length + pending.length > 0 && (
          <button type="button" class="chip" aria-pressed={shown === 'all'} onClick={() => setChoice('all')}>
            Tất cả ({attempt.items.length})
          </button>
        )}
        {wrong.length > 0 && (
          <button
            type="button"
            class="primary"
            onClick={() =>
              start({ subject, title: `Làm lại ${wrong.length} câu sai`, mode: 'practice', ids: wrong.map((i) => i.id), shuffled: true })
            }
          >
            Làm lại câu sai
          </button>
        )}
      </div>
      {pending.length > 0 && (
        <p class="notice">Điểm chưa gồm {pending.length} câu tự luận chờ bạn tự chấm bên dưới.</p>
      )}
      {!questions && <p class="muted loading">Đang tải câu hỏi…</p>}
      {items.map((item) => {
        const q = byId.get(item.id);
        if (!q) return null;
        const Body = TYPES[q.type].Body;
        return (
          <article class="review" key={item.id}>
            <QuestionHead q={q} number={position.get(item.id)} total={attempt.items.length} />
            {item.pending ? (
              <SelfGrade q={q} item={item} onSave={(value) => setAttempt(regrade(attempt, q, value))} />
            ) : (
              <Body q={q} value={item.value} onChange={() => {}} locked reveal />
            )}
            {q.explanation && <Explanation q={q} />}
          </article>
        );
      })}
    </section>
  );
}
