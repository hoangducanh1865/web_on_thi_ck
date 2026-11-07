import { useEffect, useState } from 'preact/hooks';

const current = () => window.location.hash.replace(/^#\/?/, '').split('/').filter(Boolean);

export function useRoute() {
  const [parts, setParts] = useState(current);
  useEffect(() => {
    const onChange = () => {
      setParts(current());
      window.scrollTo(0, 0);
    };
    window.addEventListener('hashchange', onChange);
    return () => window.removeEventListener('hashchange', onChange);
  }, []);
  return parts;
}

export const go = (path) => {
  window.location.hash = `#/${path}`;
};
