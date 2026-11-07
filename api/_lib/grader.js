import { createHash } from 'node:crypto';
import { readdir, readFile } from 'node:fs/promises';
import path from 'node:path';
import { MODEL, MODEL_TIMEOUT_MS } from './config.js';
import { buildMessages, RESPONSE_FORMAT } from './prompt.js';

const CONTENT = path.join(process.cwd(), 'content');
const SEED = 20252;
const ATTEMPTS = 2;

export class GradingError extends Error {
  constructor(message, status) {
    super(message);
    this.status = status;
  }
}

// Question ids start with their subject folder, e.g. xstk-de1-cau1 -> content/xstk.
export async function loadQuestion(questionId) {
  if (!/^[a-z0-9]+(-[a-z0-9]+)+$/.test(questionId ?? '')) return null;
  const dir = path.join(CONTENT, questionId.split('-')[0]);
  try {
    const rubric = JSON.parse(await readFile(path.join(dir, 'private', `${questionId}.json`), 'utf8'));
    for (const name of await readdir(path.join(dir, 'questions'))) {
      const list = JSON.parse(await readFile(path.join(dir, 'questions', name), 'utf8'));
      const question = list.find((q) => q.id === questionId);
      if (question) return { stem: question.stem, rubric };
    }
  } catch (error) {
    if (error.code !== 'ENOENT') throw error;
  }
  return null;
}

export function cacheKey(files, questionId, rubricVersion, model = MODEL) {
  const hash = createHash('sha256');
  for (const file of files) hash.update(file.bytes);
  return hash.update(`|${questionId}|${rubricVersion}|${model}`).digest('hex');
}

// The endpoint may wrap JSON in a code fence, so take the outermost object.
export function extractJson(text) {
  const start = text.indexOf('{');
  const end = text.lastIndexOf('}');
  if (start < 0 || end <= start) throw new Error('no JSON object in the reply');
  return JSON.parse(text.slice(start, end + 1));
}

// Trust nothing from the model: every step must exist, every score must be an allowed
// level, and the total is added up here rather than read from the reply.
export function toResult(reply, rubric) {
  if (typeof reply.legible !== 'boolean' || !Array.isArray(reply.steps)) throw new Error('bad shape');
  const byId = new Map(reply.steps.map((s) => [s.id, s]));
  const legible = reply.legible && Boolean(reply.transcript?.trim());
  const steps = rubric.steps.map((step) => {
    const got = byId.get(step.id);
    if (!got) throw new Error(`missing step ${step.id}`);
    const awarded = legible ? Number(got.awarded) : 0;
    if (!step.levels.includes(awarded)) throw new Error(`step ${step.id}: ${got.awarded} is not an allowed level`);
    return { id: step.id, title: step.title, max: step.points, awarded, justification: String(got.justification ?? '') };
  });
  return {
    questionId: rubric.questionId,
    rubricVersion: rubric.rubricVersion,
    model: MODEL,
    legible,
    transcript: legible ? reply.transcript : '',
    steps,
    total: steps.reduce((sum, s) => sum + s.awarded, 0),
    max: rubric.points,
  };
}

async function callModel(messages) {
  const response = await fetch(`${process.env.GEMINI_BASE_URL}/chat/completions`, {
    method: 'POST',
    signal: AbortSignal.timeout(MODEL_TIMEOUT_MS),
    headers: { Authorization: `Bearer ${process.env.GEMINI_API_KEY}`, 'Content-Type': 'application/json' },
    body: JSON.stringify({
      model: MODEL,
      messages,
      temperature: 0,
      seed: SEED,
      max_tokens: 8000,
      stream: false,
      response_format: RESPONSE_FORMAT,
    }),
  });
  if (!response.ok) throw new GradingError(`model endpoint returned ${response.status}`, 502);
  const body = await response.json();
  return body.choices?.[0]?.message?.content ?? '';
}

export async function grade(stem, rubric, files) {
  const messages = buildMessages(stem, rubric, files);
  let lastError;
  for (let attempt = 0; attempt < ATTEMPTS; attempt += 1) {
    try {
      return toResult(extractJson(await callModel(messages)), rubric);
    } catch (error) {
      if (error instanceof GradingError) throw error;
      lastError = error;
    }
  }
  throw new GradingError(`unusable model reply: ${lastError.message}`, 502);
}
