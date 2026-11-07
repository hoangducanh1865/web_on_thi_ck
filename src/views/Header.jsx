import { useEffect, useState } from 'preact/hooks';
import { getTheme, setTheme } from '../store.js';

const systemDark = () => window.matchMedia('(prefers-color-scheme: dark)').matches;

export function Header({ subject }) {
  const [theme, set] = useState(getTheme);
  useEffect(() => {
    if (theme) document.documentElement.dataset.theme = theme;
  }, [theme]);
  const dark = theme ? theme === 'dark' : systemDark();
  const flip = () => {
    const next = dark ? 'light' : 'dark';
    setTheme(next);
    set(next);
  };
  return (
    <header class="top">
      <nav aria-label="Điều hướng">
        <a class="brand" href="#/">
          Ôn thi cuối kỳ
        </a>
        {subject && (
          <a class="crumb" href={`#/s/${subject}`}>
            {subject.toUpperCase()}
          </a>
        )}
      </nav>
      <button type="button" class="ghost" onClick={flip} aria-label={dark ? 'Chuyển sang nền sáng' : 'Chuyển sang nền tối'}>
        {dark ? 'Sáng' : 'Tối'}
      </button>
    </header>
  );
}
