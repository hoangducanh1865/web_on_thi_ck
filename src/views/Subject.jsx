import { Fragment } from 'preact';
import { lazy, Suspense } from 'preact/compat';
import { useEffect, useMemo, useState } from 'preact/hooks';
import { loadExam, loadRegistry, loadSubject } from '../data.js';
import { go } from '../router.js';
import { start } from '../session.js';
import { dayNumber, dueIds } from '../spaced.js';
import { getHistory, getSchedule, getSession, getWrong } from '../store.js';

const Vocab = lazy(() => import('./Vocab.jsx'));

const LEVELS = { easy: 'Dễ', medium: 'Trung bình', hard: 'Khó', mixed: 'Tổng hợp' };
const DIFFICULTIES = [
  [1, 'Dễ'],
  [2, 'Trung bình'],
  [3, 'Khó'],
];

const KINDS = [
  ['quick', 'Trắc nghiệm'],
  ['open', 'Tự luận'],
];

const toggled = (set, value) => {
  const next = new Set(set);
  if (next.has(value)) next.delete(value);
  else next.add(value);
  return next;
};

export const percent = (score, max) => (max ? Math.round((score / max) * 100) : 0);
export const when = (ms) =>
  new Date(ms).toLocaleString('vi-VN', { day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' });

function Exams({ meta, history, subject }) {
  const best = (title) => {
    const runs = history.filter((a) => a.title === title && a.mode === 'exam');
    return runs.length ? Math.max(...runs.map((a) => percent(a.score, a.max))) : null;
  };
  const begin = async (exam, mode) => {
    const full = await loadExam(subject, exam.id);
    start({ subject, title: exam.title, mode, ids: full.questions.map((q) => q.id), timeLimitMin: exam.timeLimitMin });
  };
  const essay = meta.index.every(([, , , , type]) => type === 'essay');
  return (
    <ul class="rows">
      {meta.exams.map((exam) => {
        const score = best(exam.title);
        return (
          <li key={exam.id} class="row" onPointerEnter={() => loadExam(subject, exam.id)}>
            <span class="grow">
              <strong>{exam.title}</strong>
              <span class="muted small">
                {exam.count} câu · {exam.timeLimitMin} phút · {LEVELS[exam.difficulty] ?? exam.difficulty}
                {score !== null && ` · Tốt nhất ${score}%`}
              </span>
              <span class="muted small">{exam.description}</span>
            </span>
            <span class="actions">
              {!essay && (
                <button type="button" onClick={() => begin(exam, 'practice')}>
                  Luyện tập
                </button>
              )}
              <button type="button" class="primary" onClick={() => begin(exam, essay ? 'practice' : 'exam')}>
                {essay ? 'Làm bài' : 'Thi thử'}
              </button>
            </span>
          </li>
        );
      })}
    </ul>
  );
}

// Questions of each outline entry's topic, for its Luyện button.
export function topicIds(meta) {
  const map = new Map();
  for (const [id, topic] of meta.index) map.set(topic, [...(map.get(topic) ?? []), id]);
  return map;
}

// Outlines to read and learn by heart: each entry opens in the reader, or in the PDF when
// it has no text version, or shows its note when no source covers it. A topic adds a
// button that practises that topic's questions.
function Outline({ meta, subject }) {
  const byTopic = useMemo(() => topicIds(meta), [meta]);
  return (
    <>
      <ol class="toc">
        {meta.outline.map((entry, i) => {
          const ids = entry.topic && byTopic.get(entry.topic);
          const heading = entry.part && entry.part !== meta.outline[i - 1]?.part && entry.part;
          return (
            <Fragment key={entry.id}>
              {heading && <li class="part">{heading}</li>}
              <li>
                {entry.read ? (
                  <a class="grow" href={`#/s/${subject}/read/${entry.id}`}>
                    {entry.label}
                  </a>
                ) : entry.pdf ? (
                  <a class="grow" href={entry.pdf} target="_blank" rel="noopener">
                    {entry.label} <span class="muted small">· PDF tr. {entry.page}</span>
                  </a>
                ) : (
                  <span class="grow missing">
                    {entry.label}
                    <span class="muted small"> · {entry.note}</span>
                  </span>
                )}
                {ids && (
                  <button
                    type="button"
                    class="chip"
                    onClick={() => start({ subject, title: entry.label, mode: 'practice', ids, shuffled: true })}
                  >
                    Luyện {ids.length}
                  </button>
                )}
              </li>
            </Fragment>
          );
        })}
      </ol>
      <p class="muted small">
        Bản PDF gốc:{' '}
        {meta.docs.map((doc, i) => (
          <span key={doc.title}>
            {i > 0 && ' · '}
            {doc.url ? (
              <a href={doc.url} target="_blank" rel="noopener">
                {doc.title}
              </a>
            ) : (
              doc.title
            )}{' '}
            ({doc.pages} trang{!doc.url && ', chưa có bản công khai'})
          </span>
        ))}
      </p>
    </>
  );
}

function Filter({ meta, subject }) {
  const [topics, setTopics] = useState(() => new Set());
  const [levels, setLevels] = useState(() => new Set());
  const [kinds, setKinds] = useState(() => new Set());
  const mixed = meta.index.some(([, , , , type]) => type === 'open');
  const ids = useMemo(
    () =>
      meta.index
        .filter(
          ([, topic, level, , type]) =>
            (!topics.size || topics.has(topic)) &&
            (!levels.size || levels.has(level)) &&
            (!kinds.size || kinds.has(type === 'open' ? 'open' : 'quick')),
        )
        .map(([id]) => id),
    [meta, topics, levels, kinds],
  );
  return (
    <>
      <div class="chips" role="group" aria-label="Chủ đề">
        {meta.topics.map((t) => (
          <button type="button" key={t.id} class="chip" aria-pressed={topics.has(t.id)} onClick={() => setTopics(toggled(topics, t.id))}>
            {t.label} <span class="muted">{t.count}</span>
          </button>
        ))}
      </div>
      <div class="chips" role="group" aria-label="Độ khó">
        {DIFFICULTIES.map(([value, label]) => (
          <button type="button" key={value} class="chip" aria-pressed={levels.has(value)} onClick={() => setLevels(toggled(levels, value))}>
            {label}
          </button>
        ))}
      </div>
      {mixed && (
        <div class="chips" role="group" aria-label="Loại câu">
          {KINDS.map(([value, label]) => (
            <button type="button" key={value} class="chip" aria-pressed={kinds.has(value)} onClick={() => setKinds(toggled(kinds, value))}>
              {label}
            </button>
          ))}
        </div>
      )}
      <button
        type="button"
        class="primary"
        disabled={!ids.length}
        onClick={() => start({ subject, title: `Luyện tập ${ids.length} câu`, mode: 'practice', ids, shuffled: true })}
      >
        Luyện {ids.length} câu
      </button>
    </>
  );
}

// Questions answered wrong, back on the days set by the subject's `spaced` gaps.
function Spaced({ meta, subject }) {
  const today = dayNumber(Date.now());
  const known = new Set(meta.index.map(([id]) => id));
  const schedule = Object.fromEntries(Object.entries(getSchedule(subject)).filter(([id]) => known.has(id)));
  const due = dueIds(schedule, today);
  const waiting = Object.values(schedule).filter((e) => e.day > today);
  const nextDay = waiting.length ? Math.min(...waiting.map((e) => e.day)) - today : null;
  return (
    <>
      <h2>Ôn giãn cách</h2>
      <div class="row">
        <span class="grow">
          <strong>{due.length ? `${due.length} câu đến hạn hôm nay` : 'Hôm nay không có câu đến hạn'}</strong>
          <span class="muted small">
            {waiting.length
              ? `${waiting.length} câu đang chờ, lượt gần nhất sau ${nextDay} ngày.`
              : `Câu làm sai sẽ quay lại sau ${meta.spaced.join(', ')} ngày.`}
          </span>
        </span>
        {due.length > 0 && (
          <button
            type="button"
            class="primary"
            onClick={() => start({ subject, title: `Ôn giãn cách ${due.length} câu`, mode: 'practice', ids: due, shuffled: true })}
          >
            Ôn {due.length} câu
          </button>
        )}
      </div>
    </>
  );
}

// "Physical AI" above the title of a subject that belongs to that group.
function GroupLink({ id }) {
  const [group, setGroup] = useState(null);
  useEffect(() => {
    loadRegistry()
      .then(({ groups }) => setGroup(groups?.find((g) => g.id === id)))
      .catch(() => {});
  }, [id]);
  return (
    <p class="muted small reader-top">
      <a href={`#/g/${id}`}>{group?.name ?? '…'}</a>
    </p>
  );
}

export function Subject({ subject }) {
  const [meta, setMeta] = useState(null);
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    loadSubject(subject)
      .then(setMeta)
      .catch(() => setFailed(true));
  }, [subject]);
  if (failed) return <p class="notice bad">Không tìm thấy môn học này.</p>;
  if (!meta) return <p class="muted loading">Đang tải…</p>;

  if (meta.vocab) {
    return (
      <>
        <h1>{meta.name}</h1>
        <p class="muted">{meta.description}</p>
        <Suspense fallback={<p class="muted loading">Đang tải…</p>}>
          <Vocab meta={meta} subject={subject} />
        </Suspense>
      </>
    );
  }

  const session = getSession(subject);
  const wrong = getWrong(subject);
  const history = getHistory(subject);
  return (
    <>
      {meta.group && <GroupLink id={meta.group} />}
      <h1>{meta.name}</h1>
      <p class="muted">{meta.description}</p>

      {session && (
        <section class="notice">
          <span class="grow">
            Bài đang làm: <strong>{session.title}</strong>
          </span>
          <button type="button" class="primary" onClick={() => go(`s/${subject}/quiz`)}>
            Tiếp tục
          </button>
        </section>
      )}

      {meta.spaced && <Spaced meta={meta} subject={subject} />}

      {meta.outline?.length > 0 && (
        <>
          <h2>{meta.outlineTitle ?? 'Đề cương'}</h2>
          <p class="muted small">
            {meta.outlineHint ?? 'Bấm vào một câu để đọc ngay trên web; nút Luyện mở trắc nghiệm của câu đó.'}
          </p>
          <Outline meta={meta} subject={subject} />
        </>
      )}

      {meta.labs?.length > 0 && (
        <>
          <h2>Thực hành trên Colab</h2>
          <ul class="rows">
            {meta.labs.map((lab) => (
              <li key={lab.url}>
                <a class="row" href={lab.url} target="_blank" rel="noopener">
                  <span class="grow">
                    <strong>{lab.title}</strong>
                    <span class="muted small">{lab.description}</span>
                  </span>
                </a>
              </li>
            ))}
          </ul>
        </>
      )}

      <h2>Đề thi</h2>
      <Exams meta={meta} history={history} subject={subject} />

      <h2>Luyện theo chủ đề và độ khó</h2>
      <p class="muted small">Không chọn gì nghĩa là lấy tất cả.</p>
      <Filter meta={meta} subject={subject} />

      {wrong.length > 0 && (
        <>
          <h2>Câu đã làm sai</h2>
          <div class="row">
            <span class="grow">{wrong.length} câu chờ làm lại</span>
            <button
              type="button"
              class="primary"
              onClick={() => start({ subject, title: `Làm lại ${wrong.length} câu sai`, mode: 'practice', ids: wrong, shuffled: true })}
            >
              Làm lại
            </button>
          </div>
        </>
      )}

      {history.length > 0 && (
        <>
          <h2>Lịch sử</h2>
          <ul class="rows">
            {history.slice(0, 10).map((a) => (
              <li key={a.id}>
                <a class="row" href={`#/s/${subject}/review/${a.id}`}>
                  <span class="grow">
                    <strong>{a.title}</strong>
                    <span class="muted small">
                      {a.mode === 'exam' ? 'Thi thử' : 'Luyện tập'} · {when(a.at)}
                    </span>
                  </span>
                  <span class="tag">
                    {+a.score.toFixed(2)}/{a.max}
                  </span>
                </a>
              </li>
            ))}
          </ul>
        </>
      )}
    </>
  );
}
