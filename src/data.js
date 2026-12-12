const cache = new Map();
// Set by vite.config.js from a hash of public/data; absent when modules run under node.
const VERSION = typeof __DATA_VERSION__ === 'undefined' ? '' : `?v=${__DATA_VERSION__}`;

export function getJSON(url) {
  if (!cache.has(url)) {
    const pending = fetch(url + VERSION)
      .then((res) => {
        if (!res.ok) throw new Error(`${url}: ${res.status}`);
        return res.json();
      })
      .catch((error) => {
        cache.delete(url);
        throw error;
      });
    cache.set(url, pending);
  }
  return cache.get(url);
}

export const loadRegistry = () => getJSON('/data/registry.json');
export const loadSubject = (id) => getJSON(`/data/${id}/index.json`);
export const loadExam = (subject, exam) => getJSON(`/data/${subject}/exams/${exam}.json`);
export const loadTopic = (subject, topic) => getJSON(`/data/${subject}/topics/${topic}.json`);
export const loadOutline = (subject, id) => getJSON(`/data/${subject}/outline/${id}.json`);

// Fetch only the files that hold these questions, then return them in the given order.
export async function loadQuestions(subject, ids) {
  const meta = await loadSubject(subject);
  const topicOf = new Map(meta.index.map(([id, topic]) => [id, topic]));
  const examOf = new Map(meta.index.map(([id, , , exam]) => [id, exam]));
  const exams = new Set(ids.map((id) => examOf.get(id)));
  const chunks =
    exams.size === 1
      ? [loadExam(subject, [...exams][0])]
      : [...new Set(ids.map((id) => topicOf.get(id)))].filter(Boolean).map((t) => loadTopic(subject, t));
  const byId = new Map();
  for (const chunk of await Promise.all(chunks)) {
    for (const q of chunk.questions) byId.set(q.id, q);
  }
  return ids.map((id) => byId.get(id)).filter(Boolean);
}
