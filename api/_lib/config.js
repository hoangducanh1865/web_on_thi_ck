// Grader model, pinned on 2026-11-07 after calling GET /models on the endpoint in
// GEMINI_BASE_URL with GEMINI_API_KEY (495 models listed), then sending a real image.
// Why this id: it is the strongest Gemini model that answered. The listed
// ag/gemini-4-argon-high, ag/gemini-3.1-pro-high, ag/gemini-pro-agent (404/403) and
// cl/google/gemini-4-argon (401) are listed but not usable with this key.
// Changing the model, prompt or rubric requires re-running scripts/grade_consistency.mjs.
export const MODEL = 'ag/gemini-3.8-flash-high';

export const CACHE_TTL_SECONDS = 60 * 60 * 24 * 30;
export const MAX_BODY_BYTES = 4_400_000; // Vercel rejects function bodies above 4.5 MB
export const MAX_FILES = 8;
export const MODEL_TIMEOUT_MS = 100_000;

// Types Gemini accepts. Everything goes as an image_url data URL: this endpoint drops
// the documented `file` part, while application/pdf in image_url reaches the model.
export const ACCEPTED_TYPES = new Set([
  'image/jpeg',
  'image/png',
  'image/webp',
  'image/heic',
  'image/heif',
  'application/pdf',
]);
