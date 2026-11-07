#!/usr/bin/env node
// Grade one submission N times without the cache and report the spread.
// Usage: node --env-file=.env scripts/grade_consistency.mjs <question-id> <file>... [--runs=5]
// Required after any change to the prompt, a rubric or the model.
import { readFile } from 'node:fs/promises';
import path from 'node:path';
import { MODEL } from '../api/_lib/config.js';
import { grade, loadQuestion } from '../api/_lib/grader.js';

const MIME = {
  '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.png': 'image/png',
  '.webp': 'image/webp',
  '.heic': 'image/heic',
  '.pdf': 'application/pdf',
};

const args = process.argv.slice(2);
const runs = Number(args.find((a) => a.startsWith('--runs='))?.split('=')[1] ?? 5);
const [questionId, ...paths] = args.filter((a) => !a.startsWith('--'));

const { stem, rubric } = await loadQuestion(questionId);
const files = await Promise.all(
  paths.map(async (p) => ({ type: MIME[path.extname(p).toLowerCase()], bytes: await readFile(p) })),
);

const results = [];
for (let run = 1; run <= runs; run += 1) {
  const started = Date.now();
  const result = await grade(stem, rubric, files);
  results.push(result);
  const steps = result.steps.map((s) => `${s.id}=${s.awarded}`).join(' ');
  console.log(`run ${run}: total ${result.total}/${result.max} legible=${result.legible} ${((Date.now() - started) / 1000).toFixed(1)}s  ${steps}`);
}

const totals = results.map((r) => r.total);
const spread = Math.max(...totals) - Math.min(...totals);
const unstable = rubric.steps
  .map((step, i) => [step.id, new Set(results.map((r) => r.steps[i].awarded))])
  .filter(([, values]) => values.size > 1)
  .map(([id, values]) => `${id}:{${[...values].join(',')}}`);
console.log(`model ${MODEL}, rubric v${rubric.rubricVersion}`);
console.log(`totals [${totals.join(', ')}], spread ${spread}`);
console.log(unstable.length ? `unstable steps: ${unstable.join(' ')}` : 'every step identical across runs');
process.exit(spread === 0 ? 0 : 1);
