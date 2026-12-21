import { useEffect, useMemo, useState } from 'preact/hooks';
import { loadOutline, loadSubject } from '../data.js';
import { go } from '../router.js';
import { start } from '../session.js';
import { topicIds } from './Subject.jsx';

// One outline question to read, with links to the previous and next ones.
export default function Reader({ subject, id }) {
  const [meta, setMeta] = useState(null);
  const [html, setHtml] = useState(null);
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    loadSubject(subject).then(setMeta).catch(() => setFailed(true));
    loadOutline(subject, id)
      .then(async (d) => {
        // Only lessons with formulas need the KaTeX stylesheet.
        if (d.html.includes('class="katex')) await import('katex/dist/katex.min.css');
        setHtml(d.html);
      })
      .catch(() => setFailed(true));
  }, [subject, id]);

  const list = useMemo(() => (meta ? meta.outline.filter((e) => e.read) : []), [meta]);
  const at = list.findIndex((e) => e.id === id);
  const entry = list[at];
  const prev = list[at - 1];
  const next = list[at + 1];
  const ids = useMemo(() => (meta && entry?.topic ? topicIds(meta).get(entry.topic) : null), [meta, entry]);

  useEffect(() => {
    if (!html) return undefined;
    // Fetch the neighbours now so turning the page is instant.
    if (next) loadOutline(subject, next.id).catch(() => {});
    if (prev) loadOutline(subject, prev.id).catch(() => {});
    const onKey = (e) => {
      if (e.altKey || e.ctrlKey || e.metaKey || e.target.closest?.('input, textarea')) return;
      if (e.key === 'ArrowLeft' && prev) go(`s/${subject}/read/${prev.id}`);
      if (e.key === 'ArrowRight' && next) go(`s/${subject}/read/${next.id}`);
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [html, subject, prev, next]);

  if (failed) return <p class="notice bad">Không tải được bài này.</p>;
  if (!meta || html === null) return <p class="muted loading">Đang tải…</p>;
  if (!entry) return <p class="notice bad">Không tìm thấy bài này.</p>;

  return (
    <>
      <p class="muted small reader-top">
        <a href={`#/s/${subject}`}>{meta.outlineTitle ?? 'Đề cương'}</a> · {at + 1}/{list.length}
      </p>
      <h1>{entry.label}</h1>
      {entry.note && <p class="notice">{entry.note}</p>}
      <p class="actions">
        {ids && (
          <button
            type="button"
            class="primary"
            onClick={() => start({ subject, title: entry.label, mode: 'practice', ids, shuffled: true })}
          >
            Luyện {ids.length} câu
          </button>
        )}
        {entry.pdf && (
          <a class="button ghost-link" href={entry.pdf} target="_blank" rel="noopener">
            Bản PDF, trang {entry.page}
          </a>
        )}
      </p>
      <article class="prose" dangerouslySetInnerHTML={{ __html: html }} />
      <nav class="pager" aria-label="Chuyển bài">
        {prev ? (
          <a class="row" href={`#/s/${subject}/read/${prev.id}`}>
            <span class="grow">
              <span class="muted small">← Trước</span>
              <strong>{prev.label}</strong>
            </span>
          </a>
        ) : (
          <span />
        )}
        {next ? (
          <a class="row next" href={`#/s/${subject}/read/${next.id}`}>
            <span class="grow">
              <span class="muted small">Sau →</span>
              <strong>{next.label}</strong>
            </span>
          </a>
        ) : (
          <span />
        )}
      </nav>
    </>
  );
}
