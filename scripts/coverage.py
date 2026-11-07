#!/usr/bin/env python3
"""Write content/dl/coverage.md: slide topic -> question ids, per exam set."""

import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
DL = ROOT / "content" / "dl"
OUT = DL / "coverage.md"


def build():
    subject = json.loads((DL / "subject.json").read_text(encoding="utf-8"))
    questions = {}
    for path in (DL / "questions").glob("*.json"):
        for q in json.loads(path.read_text(encoding="utf-8")):
            questions[q["id"]] = q
    exams = [
        json.loads((DL / "exams" / f"{e}.json").read_text(encoding="utf-8"))
        for e in subject["exams"]
    ]
    head = ["Chủ đề", "Slide", *[e["title"] for e in exams], "Tổng"]
    lines = [
        "# Bảng phủ chủ đề Deep Learning",
        "",
        "Sinh bởi `scripts/coverage.py`. Mỗi ô là các câu của đề đó thuộc chủ đề.",
        "",
        "| " + " | ".join(head) + " |",
        "|" + "---|" * len(head),
    ]
    for topic in subject["topics"]:
        row, total = [topic["label"], topic["slides"]], 0
        for exam in exams:
            ids = [i for i in exam["questions"] if questions[i]["topic"] == topic["id"]]
            total += len(ids)
            short = [i.split("-", 2)[2] for i in ids]
            row.append(", ".join(short) if short else "**0**")
        lines.append("| " + " | ".join([*row, str(total)]) + " |")
    lines += [
        "",
        "## Theo độ khó",
        "",
        "| Đề | Dễ | Trung bình | Khó | Tổng |",
        "|---|---|---|---|---|",
    ]
    for exam in exams:
        levels = [questions[i]["difficulty"] for i in exam["questions"]]
        counts = [str(levels.count(d)) for d in (1, 2, 3)]
        lines.append(f"| {exam['title']} | {' | '.join(counts)} | {len(levels)} |")
    lines += [
        "",
        "## Không ra câu hỏi",
        "",
        "- `L7_build_yolo_v2_from_scratch_source_code.pdf`: mã nguồn cài đặt, không có",
        "  kiến thức mới so với các slide YOLO khác.",
        "- Tổng ops của khối Inception có bottleneck, L3 p60: con số 353M trên slide",
        "  không khớp với các số hạng liệt kê trên chính slide đó (tổng thực tế 288.6M).",
        "- Ưu tiên FN của Tversky, L8 p39: slide ghi α=0.7, β=0.3 ưu tiên giảm FN,",
        "  trái với công thức cùng slide (α nhân FP).",
    ]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    OUT.write_text(build(), encoding="utf-8")
    print(OUT.relative_to(ROOT))
