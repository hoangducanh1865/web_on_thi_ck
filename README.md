# web_on_thi_ck

Exam-review web app for HUST courses: Deep Learning (multiple choice) and Xác suất thống kê (essays graded by AI).

- Static Vite + Preact site. Questions are JSON files loaded per exam or topic, pre-rendered with KaTeX at build time.
- Multiple-choice answers are graded in the browser. Only essays call the server (`api/grade.js`).
- Add a subject: a folder under `content/<subject>/` and one entry in `content/registry.json`.
- Add a question type: one module in `src/types/` and one line in `src/types/index.js`.

Commands are listed in [CLAUDE.md](CLAUDE.md). `content/dl/coverage.md` shows which slide topics each exam covers.
