#!/usr/bin/env node
// Compile content/ into static JSON under public/data. Markdown and LaTeX become HTML
// here, so question pages ship no KaTeX JavaScript. Private rubrics are never read.
import { mkdir, readFile, readdir, rm, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import katex from 'katex';
import { marked } from 'marked';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const CONTENT = path.join(ROOT, 'content');
const OUT = path.join(ROOT, 'public', 'data');
const HOLE = ''; // private-use marker that survives Markdown parsing

const readJson = async (file) => JSON.parse(await readFile(file, 'utf8'));

async function emit(rel, value) {
  const file = path.join(OUT, rel);
  await mkdir(path.dirname(file), { recursive: true });
  await writeFile(file, JSON.stringify(value));
}

function renderTex(tex, displayMode) {
  return katex.renderToString(tex, { displayMode, throwOnError: true, output: 'html', strict: false });
}

function render(source, inline = false) {
  const math = [];
  const hold = (tex, display) => {
    math.push(renderTex(tex, display));
    return `${HOLE}${math.length - 1}${HOLE}`;
  };
  const text = source
    .replace(/\$\$([\s\S]+?)\$\$/g, (_, tex) => hold(tex, true))
    .replace(/\$([^$\n]+?)\$/g, (_, tex) => hold(tex, false));
  const html = inline ? marked.parseInline(text) : marked.parse(text);
  return html.replaceAll(new RegExp(`${HOLE}(\\d+)${HOLE}`, 'g'), (_, i) => math[Number(i)]);
}

function refLink(ref, assets) {
  const name = path.basename(ref.file).replace(/\.[^.]+$/, '').replaceAll('_', ' ');
  const asset = assets[ref.file];
  // Drive's viewer opens a page with #p=N; it ignores the usual #page=N.
  return { label: `${name}, trang ${ref.page}`, url: asset ? `${asset.url}#p=${ref.page}` : null };
}

// Outlines to read: each section opens the Drive viewer at its page.
function compileDocs(docs = [], assets, manifest) {
  return docs.map(({ file, sections, ...doc }) => {
    const { url } = assets[file];
    return {
      ...doc,
      url,
      pages: manifest[file].pages,
      sections: sections.map((s) => ({ ...s, url: `${url}#p=${s.page}` })),
    };
  });
}

function compile(q, assets) {
  const { stem, options, explanation, refs, notes, verify, ...rest } = q;
  return {
    ...rest,
    stem: render(stem),
    ...(options && { options: options.map((o) => render(o, true)) }),
    ...(explanation && { explanation: render(explanation) }),
    ...(notes && { notes: render(notes, true) }),
    refs: refs.map((r) => refLink(r, assets)),
  };
}

async function buildSubject(id, assets, manifest) {
  const dir = path.join(CONTENT, id);
  const subject = await readJson(path.join(dir, 'subject.json'));
  const questions = new Map();
  for (const file of await readdir(path.join(dir, 'questions'))) {
    for (const q of await readJson(path.join(dir, 'questions', file))) {
      questions.set(q.id, compile(q, assets));
    }
  }

  const exams = [];
  const owner = new Map();
  for (const examId of subject.exams) {
    const exam = await readJson(path.join(dir, 'exams', `${examId}.json`));
    const list = exam.questions.map((qid) => questions.get(qid));
    list.forEach((q) => owner.set(q.id, examId));
    await emit(`${id}/exams/${examId}.json`, { ...exam, questions: list });
    const { questions: _, ...meta } = exam;
    exams.push({ ...meta, count: list.length });
  }

  const all = [...questions.values()];
  const topics = [];
  for (const topic of subject.topics) {
    const list = all.filter((q) => q.topic === topic.id);
    if (list.length === 0) continue;
    await emit(`${id}/topics/${topic.id}.json`, { questions: list });
    topics.push({ ...topic, count: list.length });
  }

  await emit(`${id}/index.json`, {
    ...subject,
    docs: compileDocs(subject.docs, assets, manifest),
    exams,
    topics,
    index: all.map((q) => [q.id, q.topic, q.difficulty, owner.get(q.id), q.type]),
  });
  return {
    id,
    name: subject.name,
    code: subject.code,
    description: subject.description,
    examCount: exams.length,
    questionCount: all.length,
  };
}

async function main() {
  await rm(OUT, { recursive: true, force: true });
  const assets = await readJson(path.join(CONTENT, 'assets.json'));
  const manifest = await readJson(path.join(CONTENT, 'materials.manifest.json'));
  const { subjects } = await readJson(path.join(CONTENT, 'registry.json'));
  const built = [];
  for (const id of subjects) built.push(await buildSubject(id, assets, manifest));
  await emit('registry.json', { subjects: built });
  console.log(built.map((s) => `${s.id}: ${s.questionCount} questions`).join(', '));
}

await main();
