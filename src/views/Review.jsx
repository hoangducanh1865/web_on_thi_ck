import 'katex/dist/katex.min.css';
import { useEffect, useState } from 'preact/hooks';
import { loadQuestions } from '../data.js';
import { start } from '../session.js';
import { getAttempt } from '../store.js';
import { TYPES } from '../types/index.js';
import { Explanation, QuestionHead } from './QuestionParts.jsx';
import { percent } from './Subject.jsx';

const minutes = (seconds) => `${Math.floor(seconds / 60)} phút ${seconds % 60} giây`;

export default function Review({ subject, attemptId }) {
  const attempt = getAttempt(subject, attemptId);
  const [questions, setQuestions] = useState(null);
  const [onlyWrong, setOnlyWrong] = useState(true);
  useEffect(() => {
    if (attempt) loadQuestions(subject, attempt.items.map((i) => i.id)).then(setQuestions);
  }, [subject, attemptId]);
  if (!attempt) return <p class="notice">Không tìm thấy bài làm này trên trình duyệt.</p>;

  const wrong = attempt.items.filter((i) => i.correct === false);
  const items = onlyWrong && wrong.length ? wrong : attempt.items;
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
        {wrong.length > 0 && (
          <>
            <button type="button" class="chip" aria-pressed={onlyWrong} onClick={() => setOnlyWrong(true)}>
              Câu sai ({wrong.length})
            </button>
            <button type="button" class="chip" aria-pressed={!onlyWrong} onClick={() => setOnlyWrong(false)}>
              Tất cả ({attempt.items.length})
            </button>
            <button
              type="button"
              class="primary"
              onClick={() =>
                start({ subject, title: `Làm lại ${wrong.length} câu sai`, mode: 'practice', ids: wrong.map((i) => i.id), shuffled: true })
              }
            >
              Làm lại câu sai
            </button>
          </>
        )}
      </div>
      {!questions && <p class="muted loading">Đang tải câu hỏi…</p>}
      {items.map((item) => {
        const q = byId.get(item.id);
        if (!q) return null;
        const Body = TYPES[q.type].Body;
        return (
          <article class="review" key={item.id}>
            <QuestionHead q={q} number={position.get(item.id)} total={attempt.items.length} />
            <Body q={q} value={item.value} onChange={() => {}} locked reveal />
            {q.explanation && <Explanation q={q} />}
          </article>
        );
      })}
    </section>
  );
}
