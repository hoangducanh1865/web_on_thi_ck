import { useEffect, useMemo, useRef, useState } from 'preact/hooks';
import { loadSubject } from '../data.js';
import { getPicked } from '../store.js';
import { headword, media } from './Vocab.jsx';

// Fetch the clips once and play them from memory, so every loop after the first is
// instant and needs no network. Falls back to the media URL if fetching fails.
function useClips(vocab, ids) {
  const [urls, setUrls] = useState(() => new Map());
  useEffect(() => {
    if (!vocab) return undefined;
    let alive = true;
    const made = [];
    const queue = [...ids];
    const worker = async () => {
      while (alive && queue.length) {
        const id = queue.shift();
        try {
          const res = await fetch(media(vocab, id, 'clip'));
          if (!res.ok) continue;
          const url = URL.createObjectURL(await res.blob());
          made.push(url);
          if (alive) setUrls((prev) => new Map(prev).set(id, url));
        } catch {
          /* this clip plays from the network */
        }
      }
    };
    Promise.all([worker(), worker(), worker()]);
    return () => {
      alive = false;
      made.forEach((url) => URL.revokeObjectURL(url));
    };
  }, [vocab, ids]);
  return urls;
}

// Plays the picked words' clips one after another, looping, `times` times each.
export default function Learn({ subject, only }) {
  const [meta, setMeta] = useState(null);
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    loadSubject(subject).then(setMeta).catch(() => setFailed(true));
  }, [subject]);

  const vocab = meta?.vocab;
  const words = useMemo(() => {
    if (!vocab) return [];
    const want = new Set(only ? [only] : getPicked(subject));
    return vocab.words.filter((w) => want.has(w.id));
  }, [vocab, only, subject]);
  const ids = useMemo(() => words.map((w) => w.id), [words]);
  const urls = useClips(vocab, ids);

  const [at, setAt] = useState(0);
  const [rep, setRep] = useState(0);
  const [round, setRound] = useState(1);
  const [times, setTimes] = useState(1);
  const [playing, setPlaying] = useState(false);
  const video = useRef(null);

  const word = words[at];
  const src = word && (urls.get(word.id) ?? media(vocab, word.id, 'clip'));

  const move = (step) => {
    setRep(0);
    setAt((i) => {
      const next = (i + step + words.length) % words.length;
      if (step > 0 && next === 0) setRound((r) => r + 1);
      return next;
    });
  };
  const ended = () => {
    if (rep + 1 < times) {
      setRep(rep + 1);
      video.current.currentTime = 0;
      video.current.play().catch(() => setPlaying(false));
    } else move(1);
  };

  useEffect(() => {
    const v = video.current;
    if (!v || !src) return;
    if (v.getAttribute('src') !== src) {
      // Swapping a fetched copy in for the same clip mid-play would restart it.
      const same = v.dataset.id === word.id && !v.ended && v.currentTime > 0;
      if (same) return;
      v.dataset.id = word.id;
      v.src = src;
    }
    if (playing) v.play().catch(() => setPlaying(false));
  }, [src, playing, word]);

  useEffect(() => {
    const onKey = (e) => {
      if (e.target.closest?.('input, select, button')) return;
      if (e.key === ' ') {
        e.preventDefault();
        setPlaying((p) => !p);
      }
      if (e.key === 'ArrowRight') move(1);
      if (e.key === 'ArrowLeft') move(-1);
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  });

  const toggle = () => {
    const v = video.current;
    if (playing) {
      v.pause();
      setPlaying(false);
    } else {
      setPlaying(true);
      v.play().catch(() => setPlaying(false));
    }
  };

  if (failed) return <p class="notice bad">Không tải được danh sách từ.</p>;
  if (!meta) return <p class="muted loading">Đang tải…</p>;
  if (!words.length)
    return (
      <p class="notice">
        Chưa chọn từ nào. <a href={`#/s/${subject}`}>Quay lại danh sách</a> để chọn từ muốn học.
      </p>
    );

  return (
    <>
      <p class="muted small reader-top">
        <a href={`#/s/${subject}`}>Danh sách từ</a> · Từ {at + 1}/{words.length} · Vòng {round} · Đã tải{' '}
        {urls.size}/{words.length}
      </p>
      <div class="player">
        <video
          ref={video}
          playsInline
          preload="auto"
          onEnded={ended}
          onClick={toggle}
        />
        {!playing && (
          <button type="button" class="primary play-big" onClick={toggle}>
            ▶ {round === 1 && at === 0 ? 'Bắt đầu' : 'Tiếp tục'}
          </button>
        )}
      </div>
      <div class="pager learn-controls">
        <button type="button" onClick={() => move(-1)}>
          ← Trước
        </button>
        <button type="button" class="primary" onClick={toggle}>
          {playing ? '❚❚ Dừng' : '▶ Phát'}
        </button>
        <button type="button" onClick={() => move(1)}>
          Sau →
        </button>
        <label class="muted small">
          Mỗi từ{' '}
          <select value={times} onChange={(e) => setTimes(+e.currentTarget.value)}>
            {[1, 2, 3, 5].map((n) => (
              <option key={n} value={n}>
                {n} lần
              </option>
            ))}
          </select>
        </label>
      </div>
      <h1 class="fr">{headword(word)}</h1>
      <p>
        <span class="pron">{word.pron}</span> · {word.meaning}
      </p>
      {word.example && (
        <p class="example">
          <em>{word.example.fr}</em>
          <br />
          {word.example.vi}
        </p>
      )}
      {words.length > 1 && (
        <ol class="toc learn-list">
          {words.map((w, i) => (
            <li key={w.id} class={i === at ? 'current' : ''}>
              <button
                type="button"
                class="link grow"
                onClick={() => {
                  setRep(0);
                  setAt(i);
                }}
              >
                {headword(w)} <span class="muted small">· {w.meaning}</span>
              </button>
            </li>
          ))}
        </ol>
      )}
    </>
  );
}
