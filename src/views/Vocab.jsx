import { useMemo, useState } from 'preact/hooks';
import { go } from '../router.js';
import { getPicked, setPicked } from '../store.js';

const PAGE = 60;

// Search ignores case and Vietnamese/French accents: "dan ong" finds "đàn ông".
export const fold = (text) =>
  text
    .normalize('NFD')
    .replace(/[̀-ͯ]/g, '')
    .replace(/[đĐ]/g, 'd')
    .toLowerCase();

export const media = (vocab, id, kind) =>
  kind === 'clip' ? `${vocab.media}/clips/${id}.mp4` : `${vocab.media}/img/${id}.webp`;

export const headword = (w) => (w.article ? `${w.article} ${w.word}` : w.word);

function Word({ vocab, word, picked, onToggle, subject }) {
  return (
    <li class={`word${picked ? ' picked' : ''}`}>
      <label class="word-main">
        <input type="checkbox" checked={picked} onChange={() => onToggle(word.id)} />
        <img src={media(vocab, word.id, 'img')} alt="" loading="lazy" decoding="async" width="72" height="54" />
        <span class="grow">
          <strong class="fr">{headword(word)}</strong>
          <span class="pron"> · {word.pron}</span>
          <span class="meaning">{word.meaning}</span>
          {word.example && (
            <span class="example small">
              <em>{word.example.fr}</em> {word.example.vi}
            </span>
          )}
        </span>
      </label>
      <button type="button" class="chip" title="Nghe từ này" onClick={() => go(`s/${subject}/learn/${word.id}`)}>
        ▶
      </button>
    </li>
  );
}

// The word list: search, filter by word class, pick words, then learn them in a loop.
export default function Vocab({ meta, subject }) {
  const { vocab } = meta;
  const words = vocab.words;
  const [picked, setPickedState] = useState(() => new Set(getPicked(subject)));
  const [query, setQuery] = useState('');
  const [section, setSection] = useState('');
  const [onlyPicked, setOnlyPicked] = useState(false);
  const [shown, setShown] = useState(PAGE);

  const folded = useMemo(() => words.map((w) => fold(`${headword(w)} ${w.meaning} ${w.pron}`)), [words]);
  const list = useMemo(() => {
    const q = fold(query.trim());
    return words.filter(
      (w, i) => (!section || w.section === section) && (!onlyPicked || picked.has(w.id)) && (!q || folded[i].includes(q)),
    );
  }, [words, folded, query, section, onlyPicked, picked]);

  const update = (next) => {
    setPickedState(next);
    setPicked(
      subject,
      words.filter((w) => next.has(w.id)).map((w) => w.id),
    );
  };
  const toggle = (id) => {
    const next = new Set(picked);
    if (next.has(id)) next.delete(id);
    else next.add(id);
    update(next);
  };
  const pickAll = (on) => {
    const next = new Set(picked);
    for (const w of list) {
      if (on) next.add(w.id);
      else next.delete(w.id);
    }
    update(next);
  };
  const reset = (fn) => (value) => {
    fn(value);
    setShown(PAGE);
  };

  return (
    <>
      <section class="notice vocab-bar">
        <span class="grow">
          Đã chọn <strong>{picked.size}</strong> từ
        </span>
        <button type="button" disabled={!picked.size} onClick={() => update(new Set())}>
          Bỏ chọn hết
        </button>
        <button type="button" class="primary" disabled={!picked.size} onClick={() => go(`s/${subject}/learn`)}>
          Học {picked.size} từ
        </button>
      </section>

      <input
        type="search"
        class="search"
        placeholder="Tìm từ, nghĩa hoặc cách đọc…"
        value={query}
        onInput={(e) => reset(setQuery)(e.currentTarget.value)}
      />
      <div class="chips" role="group" aria-label="Loại từ">
        <button type="button" class="chip" aria-pressed={!section} onClick={() => reset(setSection)('')}>
          Tất cả <span class="muted">{words.length}</span>
        </button>
        {vocab.sections.map((s) => (
          <button type="button" key={s.id} class="chip" aria-pressed={section === s.id} onClick={() => reset(setSection)(s.id)}>
            {s.label} <span class="muted">{words.filter((w) => w.section === s.id).length}</span>
          </button>
        ))}
        <button type="button" class="chip" aria-pressed={onlyPicked} onClick={() => reset(setOnlyPicked)(!onlyPicked)}>
          Chỉ từ đã chọn
        </button>
      </div>
      <p class="muted small">
        {list.length} từ ·{' '}
        <button type="button" class="link" onClick={() => pickAll(true)}>
          chọn tất cả {list.length}
        </button>{' '}
        ·{' '}
        <button type="button" class="link" onClick={() => pickAll(false)}>
          bỏ chọn {list.length}
        </button>
      </p>

      <ul class="words">
        {list.slice(0, shown).map((w) => (
          <Word key={w.id} vocab={vocab} word={w} picked={picked.has(w.id)} onToggle={toggle} subject={subject} />
        ))}
      </ul>
      {shown < list.length && (
        <button type="button" class="more" onClick={() => setShown(shown + PAGE * 2)}>
          Xem thêm ({list.length - shown} từ)
        </button>
      )}
      <p class="muted small">
        Chữ, nghĩa và cách đọc chép từ video. Câu ví dụ do Gemini viết và một model khác kiểm tra lại, nên vẫn có thể sai.
      </p>
    </>
  );
}
