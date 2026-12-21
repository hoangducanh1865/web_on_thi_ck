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

// Drive's viewer opens a page with #p=N and ignores the usual #page=N; browsers' own PDF
// viewers (arXiv links) are the other way round.
function pageUrl(file, page, assets) {
  const url = assets[file]?.url;
  if (!url) return null;
  return `${url}#${url.includes('drive.google.com') ? 'p' : 'page'}=${page}`;
}

function refLink(ref, assets) {
  const name = path.basename(ref.file).replace(/\.[^.]+$/, '').replaceAll('_', ' ');
  return { label: `${name}, trang ${ref.page}`, url: pageUrl(ref.file, ref.page, assets) };
}

// [[re:12]] in a subject with `papers` becomes a link to page 12 of that paper, or plain text
// when the paper has no public copy.
const CITE = /\[\[([a-z]+):(\d+)\]\]/g;
function cite(source, papers, assets) {
  return source.replace(CITE, (_, key, page) => {
    const { file, title } = papers[key];
    const label = `${title} tr. ${page}`;
    const url = pageUrl(file, page, assets);
    return url
      ? `<a class="cite" href="${url}" target="_blank" rel="noopener">${label}</a>`
      : `<span class="cite">${label}</span>`;
  });
}

// Outlines (đề cương): full PDFs, and one entry per question that opens in the reader when
// content/<subject>/outline/<id>.md exists, else in the Drive viewer at its page. An entry
// with no file is a question that no source outline covers; it is listed with its note.
async function buildOutline(id, subject, assets, manifest) {
  const docs = (subject.docs ?? []).map(({ file, ...doc }) => ({ ...doc, url: assets[file]?.url ?? null, pages: manifest[file].pages }));
  const outline = [];
  for (const { file, ...entry } of subject.outline ?? []) {
    const md = await readFile(path.join(CONTENT, id, 'outline', `${entry.id}.md`), 'utf8').catch(() => null);
    if (md !== null) {
      const html = render(cite(md, subject.papers ?? {}, assets));
      const stray = html.replace(/<[^>]+>/g, '').match(/.{0,30}\*\*.{0,30}/);
      if (stray) throw new Error(`${id}/outline/${entry.id}.md: unrendered emphasis near "${stray[0]}"`);
      await emit(`${id}/outline/${entry.id}.json`, { html });
    }
    const pdf = file ? pageUrl(file, entry.page, assets) : null;
    outline.push({ ...entry, pdf, read: md !== null });
  }
  return { docs, outline };
}

function compile(q, assets, papers = {}) {
  const { stem, options, explanation, reference, rubric, numeric, refs, notes, verify, ...rest } = q;
  const long = (text) => render(cite(text, papers, assets));
  return {
    ...rest,
    stem: render(stem),
    ...(options && { options: options.map((o) => render(o, true)) }),
    ...(explanation && { explanation: long(explanation) }),
    ...(reference && { reference: long(reference) }),
    ...(rubric && { rubric: rubric.map((r) => ({ points: r.points, text: render(r.text, true) })) }),
    ...(notes && { notes: render(notes, true) }),
    refs: refs.map((r) => refLink(r, assets)),
  };
}

// A vocabulary subject: a word list whose clips and pictures live on the media host.
async function buildVocab(id, subject) {
  const vocab = await readJson(path.join(CONTENT, id, subject.vocab));
  await emit(`${id}/index.json`, { ...subject, exams: [], topics: [], index: [], vocab });
  const { name, code, description } = subject;
  return { id, name, code, description, examCount: 0, questionCount: 0, wordCount: vocab.words.length };
}

async function buildSubject(id, assets, manifest) {
  const dir = path.join(CONTENT, id);
  const subject = await readJson(path.join(dir, 'subject.json'));
  if (subject.vocab) return buildVocab(id, subject);
  const questions = new Map();
  for (const file of await readdir(path.join(dir, 'questions'))) {
    for (const q of await readJson(path.join(dir, 'questions', file))) {
      questions.set(q.id, compile(q, assets, subject.papers));
    }
  }

  const exams = [];
  const owner = new Map();
  for (const examId of subject.exams) {
    const exam = await readJson(path.join(dir, 'exams', `${examId}.json`));
    const list = exam.questions.map((qid) => questions.get(qid));
    list.forEach((q) => owner.set(q.id, examId));
    await emit(`${id}/exams/${examId}.json`, { ...exam, questions: list });
    const { questions: _, ...info } = exam;
    exams.push({ ...info, count: list.length });
  }

  const all = [...questions.values()];
  const { papers: _papers, ...meta } = subject;
  const topics = [];
  for (const topic of subject.topics) {
    const list = all.filter((q) => q.topic === topic.id);
    if (list.length === 0) continue;
    await emit(`${id}/topics/${topic.id}.json`, { questions: list });
    topics.push({ ...topic, count: list.length });
  }

  await emit(`${id}/index.json`, {
    ...meta,
    ...(await buildOutline(id, subject, assets, manifest)),
    exams,
    topics,
    index: all.map((q) => [q.id, q.topic, q.difficulty, owner.get(q.id), q.type]),
  });
  return {
    id,
    name: subject.name,
    code: subject.code,
    description: subject.description,
    ...(subject.group && { group: subject.group }),
    examCount: exams.length,
    questionCount: all.length,
  };
}

async function main() {
  await rm(OUT, { recursive: true, force: true });
  const assets = await readJson(path.join(CONTENT, 'assets.json'));
  const manifest = await readJson(path.join(CONTENT, 'materials.manifest.json'));
  const { subjects, groups, exams } = await readJson(path.join(CONTENT, 'registry.json'));
  const built = [];
  for (const id of subjects) built.push(await buildSubject(id, assets, manifest));
  await emit('registry.json', { subjects: built, groups, exams });
  console.log(built.map((s) => `${s.id}: ${s.wordCount ?? s.questionCount} ${s.wordCount ? 'words' : 'questions'}`).join(', '));
}

await main();
