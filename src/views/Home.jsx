import { useEffect, useState } from 'preact/hooks';
import { loadRegistry } from '../data.js';

export function Home() {
  const [subjects, setSubjects] = useState(null);
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    loadRegistry()
      .then((r) => setSubjects(r.subjects))
      .catch(() => setFailed(true));
  }, []);
  if (failed) return <p class="notice bad">Không tải được dữ liệu. Hãy kiểm tra kết nối và tải lại trang.</p>;
  if (!subjects) return <p class="muted loading">Đang tải…</p>;
  return (
    <>
      <h1>Chọn môn ôn tập</h1>
      <ul class="rows">
        {subjects.map((s) => (
          <li key={s.id}>
            <a class="row" href={`#/s/${s.id}`}>
              <span class="grow">
                <strong>{s.name}</strong>
                <span class="muted small">{s.description}</span>
              </span>
              <span class="tag">{s.code}</span>
            </a>
          </li>
        ))}
      </ul>
    </>
  );
}
