# CLAUDE.md: web_on_thi_ck

Exam-review web app for HUST courses. Subject 1: Deep Learning (multiple choice). Subject 2 (planned): Xác suất thống kê (essay questions in LaTeX, graded by Gemini against a reference solution). Deployed on Vercel.

## Hard rules

### Secrets
- `.env` is gitignored. Never print, log, echo or commit secret values; refer to keys by name only.
- Server secrets (`GEMINI_API_KEY`, `GEMINI_BASE_URL`, …) are used only in serverless functions and set as Vercel env vars. Never expose them in client code, `NEXT_PUBLIC_*`/`VITE_*`-style vars, or static JSON.
- Deploy with `VERCEL_ACCESS_TOKEN` via the CLI `--token` flag.

### Git
- Commit message is exactly `Hoang Duc Anh`. No body, no trailers, no `Co-Authored-By`, no "Generated with" lines.
- Before every commit: `git status` + check that nothing under `materials/`, `.env`, caches or build output is staged.
- Never force-push, rewrite history, or delete remote files without asking.

### Repo weight
- `materials/` (slides, raw exams, samples) is gitignored and stays local.
- Heavy files the web must display go to Google Drive (public link), mapped in `content/assets.json`. Never commit PDFs, images or videos larger than ~1 MB.
- Link to a PDF page with `/view#p=N`. Drive's viewer ignores `#page=N`.

## Accuracy (most important)

- Every answer key and explanation must be backed by the course slides. Each question has `refs` (slide file + page). If the slides do not support an answer, do not invent one: mark it `"confidence": "low"` and list it in the report.
- Every numeric answer is computed by a script in `scripts/verify/`, never mentally. Conventions: ops = 2 × MAC; 1 GB = 2^30 bytes.
- Values filled into the original (recalled) exam are recorded in the question's `notes`.
- Do not pick API model names, library APIs or platform limits from memory: check the docs or the live API.

## Architecture

```
content/
  registry.json            # list of subjects, exam schedule, groups (e.g. "Physical AI")
  assets.json              # local file -> public Drive URL
  <subject>/
    subject.json           # name, topics, exam sets
    exams/<exam-id>.json   # ordered question ids, time limit, difficulty
    questions/*.json       # question objects
    private/               # essay reference solutions + rubrics (server-only, never bundled)
scripts/
  verify/                  # numeric answer checks
  check_notebooks.py       # runs notebooks/ (Colab exercises)
  validate                 # schema + refs + answer keys + verify scripts
api/                       # serverless functions (essay grading only)
```

Question object (shared fields):

```json
{
  "id": "dl-orig-06a",
  "type": "mcq | multi | numeric | essay | open",
  "topic": "rnn",
  "difficulty": 1,
  "source": "original | reconstructed | generated",
  "stem": "Markdown + LaTeX",
  "options": ["..."],
  "answer": [2],
  "explanation": "Markdown + LaTeX",
  "refs": [{ "file": "materials/dl/slides/xx.pdf", "page": 12 }],
  "confidence": "high | low",
  "notes": "values filled in during reconstruction"
}
```

- Question types are a registry: each `type` has one renderer and one grader. New type = new pair, no changes elsewhere.
- New subject = new folder under `content/` + one entry in `registry.json`, no app code changes.
- MCQ/multi/numeric are graded in the browser. Only `essay` calls the server.
- `open` is a self-graded essay: `reference` + `rubric` are public and the student ticks the points. No server.

### Physical AI group (`content/semg`)

- A subject joins a group with `"group": "physical-ai"`; the home page lists the group, `#/g/<id>` lists its subjects. A new branch (humanoid, UAV, …) is a new subject with the same `group`.
- The sources are papers, not slides. `papers` in `subject.json` names them; `[[re:12]]` in lessons, explanations and references cites page 12 and links to the paper's public URL. `scripts/validate` checks the pages exist. Keep cites outside `$…$`.
- The site is public: only knowledge from the papers. No thesis ideas, reproduction results, internal or private notes.
- Numbers use a decimal point, as in the papers; thousands are `3{,}614{,}740` inside math.
- `spaced: [1, 3, 7, 21]` turns on spaced review of wrong answers (browser only). Only this subject has it.
- Lessons follow one outline: nhận dạng → nền tảng → so sánh paper → ví dụ giải mẫu → mẹo giải nhanh → bẫy. In MCQ, the key must not be the longest option more often than chance.
- `labs` link to `notebooks/*.ipynb` on Colab through the public GitHub branch, so push before deploying. Cells are tagged `todo` / `test` / `solution`. Every claim in a notebook is asserted after its experiment.

## Essay grading (Gemini)

- Model id is pinned in `api/_lib/config.js` after checking the model-list endpoint for the most capable model the key can use. Record the date and reason in a comment.
- `GEMINI_API_KEY` is a key for the OpenAI-compatible endpoint in `GEMINI_BASE_URL`, not a Google key. A listed model is not always usable: send a real request before pinning it.
- That endpoint does not enforce `response_format` and drops `file` parts, so the server parses and validates every reply, and sends attachments (PDF included) as `image_url` data URLs.
- Temperature 0, fixed prompt, structured JSON output (per-step score + justification + total), rubric and reference solution always included.
- Cache by hash(file bytes + question id + rubric version + model id).
- Changing the prompt, rubric or model requires re-running the 5-run consistency test.

## Performance and code style

- Static build; per-exam JSON loaded on demand; no server round-trip for MCQ.
- Minimal dependencies; prefer the platform and the template's existing tools. Every new dependency needs a one-line reason.
- Small, readable modules; no speculative abstractions beyond the two registries above.
- Follow the conventions of the template at `/Users/hoangducanh/Documents/tmp_it/hydra_template`.
- `localStorage` access is always wrapped in try/catch.

## Workflow

- Inspect before writing code; prefer reading existing files over assuming.
- Run `scripts/validate` and the build before every commit and deploy.
- After deploying, open the production URL and check one full exam works.
- Keep the final report short: URL, what changed, what is uncertain, blockers.

## Stop and ask

- The repo root already has `.git`, or the remote has files that conflict with local ones.
- A step would delete or overwrite user files outside the repo.
- A required secret or the external drive `/Volumes/MTS800` is missing.
- The Colab SSH session is unreachable (finish everything else first).
- The slides contradict the recalled exam in a way that changes an answer key.

## Commands

The Hydra template has no web app; only its conventions apply (ruff, pre-commit, Node >= 24, pnpm via corepack).
Docusaurus was not used: its runtime conflicts with the latency goal. The app is Vite + Preact.

- Install: `corepack pnpm install`
- Dev: `corepack pnpm dev`
- Validate: `python3 scripts/validate`
- Test: `corepack pnpm test`
- Build: `corepack pnpm build` (validate, content, Vite, leak check on `dist/`)
- After changing `materials/`: `python3 scripts/make_manifest.py` (skips `materials/fr/`)
- After changing `notebooks/`: `uv run scripts/check_notebooks.py [name]` (about 3 minutes; torch is an inline script dependency)
- After changing the DL bank: `python3 scripts/coverage.py`
- After changing an outline source (LaTeX in `materials/*/tex`, KTCT PDF): `python3 scripts/import_outlines.py --check`
- French vocab (`content/fr`): `uv run scripts/french_vocab.py segment|frames|clips|pictures|build|sheets|upload`. Videos live in `data/` (gitignored); clips and pictures are on Cloudflare R2 (bucket `web-on-thi-ck-media`, public r2.dev URL in `vocab.json`; token `API_KEY_CLOUDFLARE`), not Drive, because Drive cannot stream ~2000 short clips. Slide text is read by two vision models; disagreements are settled by eye in `content/fr/fixes.json`.
- Drive links: `python3 scripts/check_assets.py --write`
- Grader consistency: `node --env-file=.env scripts/grade_consistency.mjs <question-id> <file>...`
- Deploy: `npx vercel@latest build --prod --yes --token "$VERCEL_ACCESS_TOKEN"`, then `npx vercel@latest deploy --prebuilt --prod --yes --token "$VERCEL_ACCESS_TOKEN"`. The global CLI 46 rejects Node 24, and the build needs `pnpm` on PATH (`corepack enable`).
