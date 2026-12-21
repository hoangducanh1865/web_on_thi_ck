import 'katex/dist/katex.min.css';
import { useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState } from 'preact/hooks';
import { loadQuestions } from '../data.js';
import { go } from '../router.js';
import { finish } from '../session.js';
import { getSession, saveSession } from '../store.js';
import { TYPES } from '../types/index.js';
import { Explanation, QuestionHead } from './QuestionParts.jsx';

const LETTER_KEYS = 'abcd';

function Timer({ deadline, onExpire }) {
  const [left, setLeft] = useState(() => deadline - Date.now());
  useEffect(() => {
    const id = setInterval(() => {
      const remaining = deadline - Date.now();
      setLeft(remaining);
      if (remaining <= 0) {
        clearInterval(id);
        onExpire();
      }
    }, 1000);
    return () => clearInterval(id);
  }, [deadline, onExpire]);
  const seconds = Math.max(0, Math.ceil(left / 1000));
  const text = `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, '0')}`;
  return (
    <span class={`timer ${seconds < 300 ? 'urgent' : ''}`} role="timer" aria-label="Thời gian còn lại">
      {text}
    </span>
  );
}

function Navigator({ session, questions, go: jump }) {
  return (
    <details class="navigator">
      <summary>Danh sách câu</summary>
      <div class="grid">
        {questions.map((q, i) => {
          const done = TYPES[q.type].answered(session.answers[q.id]);
          return (
            <button
              type="button"
              key={q.id}
              class={`cell ${done ? 'done' : ''} ${i === session.cursor ? 'here' : ''}`}
              aria-label={`Câu ${i + 1}${done ? ', đã trả lời' : ''}`}
              onClick={() => jump(i)}
            >
              {i + 1}
            </button>
          );
        })}
      </div>
    </details>
  );
}

export default function Quiz({ subject }) {
  const [session, setSession] = useState(() => getSession(subject));
  const [questions, setQuestions] = useState(null);
  const [failed, setFailed] = useState(false);
  const [confirming, setConfirming] = useState(false);
  const live = useRef(session);
  live.current = session;

  useEffect(() => {
    if (!session) {
      go(`s/${subject}`);
      return;
    }
    loadQuestions(subject, session.ids)
      .then(setQuestions)
      .catch(() => setFailed(true));
  }, [subject]);

  const update = useCallback((patch) => {
    const next = { ...live.current, ...patch };
    live.current = next;
    saveSession(next);
    setSession(next);
  }, []);

  const submit = useCallback(() => finish(live.current, questions), [questions]);

  const index = session?.cursor ?? 0;
  const q = questions?.[index];
  const type = q && TYPES[q.type];
  const value = q && session.answers[q.id];
  const practice = session?.mode === 'practice';
  const checked = q ? Boolean(session.checked[q.id]) : false;
  const last = questions ? index === questions.length - 1 : false;

  const move = useCallback(
    (to) => {
      if (!questions) return;
      const cursor = Math.min(questions.length - 1, Math.max(0, to));
      setConfirming(false);
      update({ cursor });
      window.scrollTo(0, 0);
    },
    [questions, update],
  );

  const answer = useCallback(
    (next) => {
      const s = live.current;
      const reveal = practice && type.instant(q);
      update({
        answers: { ...s.answers, [q.id]: next },
        checked: reveal ? { ...s.checked, [q.id]: true } : s.checked,
      });
    },
    [q, type, practice, update],
  );

  const check = useCallback(() => {
    const s = live.current;
    update({ checked: { ...s.checked, [q.id]: true } });
  }, [q, update]);

  const primary = useCallback(() => {
    if (!q) return;
    if (confirming) return submit();
    if (practice && !checked && type.answered(value) && !type.ownReveal) return check();
    if (last) return setConfirming(true);
    return move(index + 1);
  }, [q, confirming, practice, checked, value, type, last, index, submit, check, move]);

  // Layout effect: keys work from the first painted frame, not one tick later.
  useLayoutEffect(() => {
    const onKey = (event) => {
      if (event.metaKey || event.ctrlKey || event.altKey || !q) return;
      const typing = /^(INPUT|TEXTAREA|SELECT)$/.test(event.target.tagName);
      if (event.target.tagName === 'TEXTAREA') return;
      if (event.key === 'Enter') {
        event.preventDefault();
        primary();
      } else if (typing) {
        return;
      } else if (event.key === 'ArrowLeft') {
        move(index - 1);
      } else if (event.key === 'ArrowRight') {
        move(index + 1);
      } else if (!(practice && checked)) {
        const key = event.key.toLowerCase();
        const pick = key >= '1' && key <= '4' ? Number(key) - 1 : LETTER_KEYS.indexOf(key);
        if (pick >= 0 && key.length === 1) answer(type.pick(q, value, pick));
      }
    };
    document.addEventListener('keydown', onKey);
    return () => document.removeEventListener('keydown', onKey);
  }, [q, type, value, index, practice, checked, primary, move, answer]);

  const unanswered = useMemo(
    () => (questions ? questions.filter((x) => !TYPES[x.type].answered(session.answers[x.id])).length : 0),
    [questions, session],
  );

  if (failed) return <p class="notice bad">Không tải được câu hỏi. Hãy kiểm tra kết nối và tải lại trang.</p>;
  if (!session || !questions) return <p class="muted loading">Đang tải câu hỏi…</p>;
  if (!q) return <p class="notice bad">Bài này không còn câu hỏi hợp lệ.</p>;

  const reveal = practice && checked;
  const Body = type.Body;
  const showCheck = practice && !checked && !type.instant(q) && !type.ownReveal;
  return (
    <section class="quiz">
      <div class="bar">
        <span class="grow small">
          <strong>{session.title}</strong> · {session.mode === 'exam' ? 'Thi thử' : 'Luyện tập'}
        </span>
        {session.deadline && <Timer deadline={session.deadline} onExpire={submit} />}
      </div>
      <div class="progress" aria-hidden="true">
        <span style={{ width: `${((index + 1) / questions.length) * 100}%` }} />
      </div>

      <QuestionHead q={q} number={index + 1} total={questions.length} />
      <Body key={q.id} q={q} value={value} onChange={answer} locked={reveal && !type.ownReveal} reveal={reveal} canReveal={practice} />
      {reveal && q.explanation && <Explanation q={q} value={value} />}

      {confirming ? (
        <div class="notice">
          <span class="grow">{unanswered ? `Còn ${unanswered} câu chưa trả lời. Nộp bài?` : 'Nộp bài?'}</span>
          <button type="button" onClick={() => setConfirming(false)}>
            Quay lại
          </button>
          <button type="button" class="primary" onClick={submit}>
            Nộp bài
          </button>
        </div>
      ) : (
        <div class="controls">
          <button type="button" onClick={() => move(index - 1)} disabled={index === 0} aria-label="Câu trước">
            ←
          </button>
          {showCheck ? (
            <button type="button" class="primary grow" onClick={check} disabled={!type.answered(value)}>
              Kiểm tra
            </button>
          ) : (
            <button type="button" class="primary grow" onClick={() => (last ? setConfirming(true) : move(index + 1))}>
              {last ? 'Nộp bài' : 'Câu tiếp'}
            </button>
          )}
          <button type="button" onClick={() => move(index + 1)} disabled={last} aria-label="Câu sau">
            →
          </button>
        </div>
      )}
      <Navigator session={session} questions={questions} go={move} />
      <p class="keys muted small">Phím tắt: 1-4 hoặc A-D chọn, ←/→ chuyển câu, Enter xác nhận.</p>
    </section>
  );
}
