// Essay grading endpoint. Multiple-choice questions never reach the server.
import { getCache } from '@vercel/functions';
import { ACCEPTED_TYPES, CACHE_TTL_SECONDS, MAX_BODY_BYTES, MAX_FILES, MODEL } from './_lib/config.js';
import { cacheKey, grade, GradingError, loadQuestion } from './_lib/grader.js';

const reject = (status, error) => Response.json({ error }, { status });

async function readFiles(form) {
  const files = [];
  for (const entry of form.getAll('file')) {
    if (typeof entry === 'string') continue;
    files.push({ type: entry.type, bytes: new Uint8Array(await entry.arrayBuffer()) });
  }
  return files;
}

async function handle(request) {
  if (!process.env.GEMINI_API_KEY || !process.env.GEMINI_BASE_URL) {
    return reject(503, 'Máy chủ chưa được cấu hình để chấm bài.');
  }
  if (Number(request.headers.get('content-length') ?? 0) > MAX_BODY_BYTES) {
    return reject(413, 'Bài nộp vượt quá 4.4 MB.');
  }
  const form = await request.formData().catch(() => null);
  if (!form) return reject(400, 'Dữ liệu gửi lên không hợp lệ.');

  const questionId = form.get('questionId');
  const found = await loadQuestion(typeof questionId === 'string' ? questionId : '');
  if (!found) return reject(404, 'Không tìm thấy câu hỏi.');

  const files = await readFiles(form);
  if (files.length === 0 || files.length > MAX_FILES) return reject(400, `Cần từ 1 đến ${MAX_FILES} tệp.`);
  const unsupported = files.find((file) => !ACCEPTED_TYPES.has(file.type));
  if (unsupported) return reject(415, `Không hỗ trợ định dạng ${unsupported.type || 'này'}.`);

  const { stem, rubric } = found;
  const cache = getCache({ namespace: 'grade' });
  const key = cacheKey(files, questionId, rubric.rubricVersion, MODEL);
  const hit = await cache.get(key);
  if (hit) return Response.json({ ...hit, cached: true });

  try {
    const result = await grade(stem, rubric, files);
    // An unreadable upload may be a dropped attachment, so it can be retried.
    if (result.legible) await cache.set(key, result, { ttl: CACHE_TTL_SECONDS });
    return Response.json({ ...result, cached: false });
  } catch (error) {
    console.error('grade failed:', error.message);
    return reject(error instanceof GradingError ? error.status : 500, 'Máy chủ chấm bài đang gặp lỗi. Hãy thử lại sau.');
  }
}

export default {
  async fetch(request) {
    if (request.method !== 'POST') return reject(405, 'Chỉ nhận POST.');
    return handle(request);
  },
};
