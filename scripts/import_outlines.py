#!/usr/bin/env python3
"""Turn the outlines (đề cương) under materials/ into one Markdown file per question.

LSĐ and TTHCM come from their LaTeX sources, KTCT from its PDF (no source exists).
Writes content/<subject>/outline/<id>.md, then checks each file against the text of
the PDF the outline links to, so a dropped paragraph shows up as missing words.

Run after the outline sources change:  python3 scripts/import_outlines.py
Needs pdftotext and pdftohtml (poppler).
"""

import difflib
import html
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
MAT = ROOT / "materials"
CONTENT = ROOT / "content"

# ---------------------------------------------------------------- LaTeX -> Markdown

MATH = {
    r"\to": "→",
    r"\Rightarrow": "⇒",
    r"\Leftarrow": "⇐",
    r"\supset": "⊃",
    r"\hookrightarrow": "↪",
    r"\circ": "∘",
}
SKIP_ARGS = {"addcontentsline": 3, "markboth": 2, "renewcommand": 2, "setcounter": 2}
IGNORED = {
    "small",
    "centering",
    "raggedright",
    "arraybackslash",
    "relax",
    "noindent",
    "toprule",
    "midrule",
    "bottomrule",
    "endhead",
    "newpage",
    "hline",
}


def group(s, i, open_="{", close="}"):
    """Return (inside, end) of the balanced group that starts at s[i]."""
    depth = 0
    j = i
    while j < len(s):
        c = s[j]
        if c == "\\":
            j += 2
            continue
        if c == open_:
            depth += 1
        elif c == close:
            depth -= 1
            if depth == 0:
                return s[i + 1 : j], j + 1
        j += 1
    raise ValueError(f"unbalanced group at {s[i : i + 60]!r}")


def environment(s, i, name):
    """Return (body, end) for an environment whose \\begin{name} ends just before i."""
    pattern = re.compile(r"\\(begin|end)\{" + re.escape(name) + r"\}")
    depth = 1
    for m in pattern.finditer(s, i):
        depth += 1 if m.group(1) == "begin" else -1
        if depth == 0:
            return s[i : m.start()], m.end()
    raise ValueError(f"unclosed environment {name}")


def split_top(s, sep):
    """Split on a token that sits outside braces and environments."""
    parts, depth, env, start, i = [], 0, 0, 0, 0
    while i < len(s):
        if s.startswith("\\begin{", i):
            env += 1
        elif s.startswith("\\end{", i):
            env -= 1
        if (
            depth == 0
            and env == 0
            and s.startswith(sep, i)
            and not s[i + len(sep) : i + len(sep) + 1].isalpha()
        ):
            parts.append(s[start:i])
            i += len(sep)
            start = i
            continue
        c = s[i]
        if c == "\\" and not s.startswith(sep, i):
            i += 2
            continue
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
        i += 1
    parts.append(s[start:])
    return parts


def wrap(text, mark):
    inner = text.strip()
    if not inner:
        return text
    lead = text[: len(text) - len(text.lstrip())]
    trail = text[len(text.rstrip()) :]
    return f"{lead}{mark}{inner}{mark}{trail}"


def inline(md):
    return re.sub(r"\s*\n\s*", " ", md).strip()


def indent(md, first, rest):
    lines = md.strip("\n").split("\n")
    return "\n".join(
        [first + lines[0]] + [(rest + line) if line else "" for line in lines[1:]]
    )


class Tex:
    def __init__(self):
        self.subsection = 0

    def math(self, tex):
        out = tex.strip()
        for k, v in MATH.items():
            out = out.replace(k, v)
        if "\\" in out:
            raise ValueError(f"unknown math {tex!r}")
        return out

    def items(self, body, ordered=False):
        parts = split_top(body, "\\item")
        if parts[0].strip():
            raise ValueError(f"text before first item: {parts[0][:60]!r}")
        out = []
        for n, part in enumerate(parts[1:], 1):
            md = self.render(part).strip()
            marker = f"{n}. " if ordered else "- "
            out.append(indent(md, marker, " " * len(marker)))
        return "\n\n" + "\n".join(out) + "\n\n"

    def table(self, body):
        has_header = (
            re.match(r"\s*\\toprule[^\\]*?(.*?)\\\\\s*\\midrule", body, re.DOTALL)
            is not None
        )
        body = re.sub(r"\\(toprule|bottomrule|endhead)", "", body)
        rows = []
        for raw in split_top(body, "\\\\"):
            raw = raw.replace("\\midrule", "").strip()
            if raw:
                rows.append([inline(self.render(cell)) for cell in split_top(raw, "&")])
        if has_header:
            head = [re.sub(r"\*\*(.*?)\*\*", r"\1", c) for c in rows[0]]
            lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
            for row in rows[1:]:
                lines.append(
                    "| " + " | ".join(c.replace("|", "\\|") for c in row) + " |"
                )
            return "\n\n" + "\n".join(lines) + "\n\n"
        return "\n\n" + "\n".join(f"- **{row[0]}**: {row[1]}" for row in rows) + "\n\n"

    def env(self, name, opt, body):
        if name in ("itemize", "y"):
            return self.items(body)
        if name == "enumerate":
            return self.items(body, ordered=True)
        if name in ("center", "multicols"):
            return self.render(body)
        if name in ("tabularx", "longtable"):
            return self.table(body)
        if name == "trich":
            lines = [inline(x) for x in self.render(body).split("\n\n") if x.strip()]
            return "\n\n" + "\n>\n".join("> " + x for x in lines) + "\n\n"
        if name == "cauhoi":
            return (
                f"\n\n**{opt or 'Đề bài'}.** {wrap(inline(self.render(body)), '*')}\n\n"
            )
        if name == "ghinho":
            return f"\n\n**{opt or 'Ghi nhớ'}.** {self.render(body)}\n\n"
        if name in ("luuy", "morong"):
            title = (
                opt
                or {"luuy": "Lưu ý khi làm bài", "morong": "Mở rộng – vận dụng"}[name]
            )
            return f"\n\n***{title}***\n\n{self.render(body)}\n\n"
        if name == "bienthe":
            return f"\n\n***Các biến thể câu hỏi và cách xoay phần mở rộng***\n\n{self.items(body)}\n\n"
        if name == "baimau":
            return f"\n\n### B. Bài làm mẫu\n\n{self.render(body)}\n\n"
        if name == "sodo":
            return f"\n\n{wrap(inline(self.render(body)), '*')}\n\n"
        raise ValueError(f"unknown environment {name}")

    def command(self, name, s, i):
        """Return (markdown, new index)."""

        def arg(i):
            while s[i] == " ":
                i += 1
            return group(s, i)

        def opt(i):
            if i < len(s) and s[i] == "[":
                return group(s, i, "[", "]")
            return None, i

        if name in IGNORED:
            return "", i
        if name in SKIP_ARGS:
            for _ in range(SKIP_ARGS[name]):
                _, i = arg(i)
            return "", i
        if name == "begin":
            env, i = arg(i)
            o, i = opt(i)
            if env == "tabularx":
                _, i = arg(i)
                _, i = arg(i)
            elif env == "longtable" or env == "multicols":
                _, i = arg(i)
            body, i = environment(s, i, env)
            return self.env(env, o, body), i
        if name in ("textbf", "nhan", "tukhoa"):
            a, i = arg(i)
            return wrap(self.render(a), "**"), i
        if name in ("emph", "textit", "tp"):
            a, i = arg(i)
            return wrap(self.render(a), "*"), i
        if name == "hcm":
            a, i = arg(i)
            return "“" + wrap(self.render(a), "*") + "”", i
        if name in ("nhanky", "nhanmoi"):
            a, i = arg(i)
            return self.render(a), i
        if name == "ensuremath":
            a, i = arg(i)
            return self.math(a), i
        if name == "vaitro":
            a, i = arg(i)
            return f"***[{inline(self.render(a))}]*** ", i
        if name == "machlap":
            a, i = arg(i)
            return f"\n\n**Mạch lập luận.** {self.render(a)}\n\n", i
        if name == "noiy":
            a, i = arg(i)
            return f"\n\n***Nối ý.*** {self.render(a)}\n\n", i
        if name == "dehieu":
            a, i = arg(i)
            return wrap("(Để hiểu: " + inline(self.render(a)) + ")", "*"), i
        if name == "daxuathien":
            a, i = arg(i)
            return f"\n\n*Đã có trong đề cương: {inline(self.render(a))}*\n\n", i
        if name == "paragraph":
            a, i = arg(i)
            return f"\n\n**{inline(self.render(a))}** ", i
        if name == "phan":
            a, i = arg(i)
            return f"\n\n**{inline(self.render(a))}**\n\n", i
        if name == "khungy":
            return "\n\n### A. Khung ý ghi nhớ\n\n", i
        if name == "giaithich":
            return "\n\n↪ ", i
        if name in ("subsection", "subsection*"):
            a, i = arg(i)
            title = inline(self.render(a))
            if name == "subsection":
                self.subsection += 1
                title = f"{self.subsection}. {title}"
            return f"\n\n### {title}\n\n", i
        if name == "par":
            return "\n\n", i
        if name == "ra":
            return "⇒ ", i
        if name == "la":
            return "⇐ ", i
        if name == "saoI":
            return "\\*", i
        if name in ("bfseries", "itshape"):
            rest = self.render(s[i:])
            return wrap(rest, "**" if name == "bfseries" else "*"), len(s)
        raise ValueError(f"unknown command \\{name} near {s[i : i + 60]!r}")

    def render(self, s):
        out = []
        i = 0
        while i < len(s):
            c = s[i]
            if c == "\\":
                m = re.match(r"\\([a-zA-Z]+\*?|.)", s[i:])
                name = m.group(1)
                i += len(m.group(0))
                if name == "\\":
                    out.append("<br>")
                    continue
                if name in (" ", ","):
                    out.append(" ")
                    continue
                if name in "%&_#$":
                    out.append(name)
                    continue
                if name.rstrip("*").isalpha():
                    while i < len(s) and s[i] == " " and name not in ("vaitro",):
                        i += 1
                md, i = self.command(name, s, i)
                out.append(md)
            elif c == "{":
                body, i = group(s, i)
                out.append(self.render(body))
            elif c == "$":
                j = s.index("$", i + 1)
                out.append(self.math(s[i + 1 : j]))
                i = j + 1
            elif s.startswith("``", i):
                out.append("“")
                i += 2
            elif s.startswith("''", i):
                out.append("”")
                i += 2
            elif s.startswith("---", i):
                out.append("—")
                i += 3
            elif s.startswith("--", i):
                out.append("–")
                i += 2
            elif c == "~":
                out.append(" ")
                i += 1
            elif c in "*_":
                out.append("\\" + c)
                i += 1
            elif c == "<":
                out.append("&lt;")
                i += 1
            else:
                out.append(c)
                i += 1
        return "".join(out)


def prepare(tex, giuaky=False):
    tex = "\n".join(re.sub(r"(?<!\\)%.*", "", line) for line in tex.split("\n"))
    tex = re.sub(
        r"\\ifgiuaky(.*?)\\else(.*?)\\fi",
        lambda m: m.group(1 if giuaky else 2),
        tex,
        flags=re.DOTALL,
    )
    tex = re.sub(r"\n[ \t]*\n\s*", r" \\par ", tex)
    return re.sub(r"\s*\n\s*", " ", tex)


def tidy(md):
    md = re.sub(r"[ \t]+\n", "\n", md)
    md = re.sub(r"\n[ \t]+\n", "\n\n", md)
    md = re.sub(r"\n{3,}", "\n\n", md)
    md = re.sub(r"(?m)^ (?=\S)", "", md)
    md = re.sub(r"(?<=\S) {2,}", " ", md)
    return md.strip() + "\n"


# ---------------------------------------------------------------- subjects


def lsd():
    tex = prepare((MAT / "lsd/tex/body.tex").read_text())
    chunks = re.split(r"\\section\{", tex)[1:]
    out = {}
    for n, chunk in enumerate(chunks, 1):
        title, end = group("{" + chunk, 0)
        conv = Tex()
        body = conv.render(chunk[end - 1 :])
        out[f"c{n}"] = f"**Câu {n}. {inline(conv.render(title))}**\n\n{body}"
    return out


def tthcm():
    src = MAT / "tthcm/tex"
    out = {}
    conv = Tex()
    intro = prepare((src / "gioi_thieu.tex").read_text())
    out["intro"] = conv.render(re.sub(r"\\section\*\{[^}]*\}", "", intro, count=1))
    appendix = prepare((src / "ngan_hang.tex").read_text())
    out["appendix"] = conv.render(
        re.sub(r"\\section\*\{[^}]*\}", "", appendix, count=1)
    )
    number = 0
    for chapter in ("c2", "c3", "c4", "c5", "c6"):
        tex = prepare((src / f"{chapter}.tex").read_text())
        heading = re.search(r"\\section\{(.*?)\}", tex).group(1)
        tex = tex[tex.index("\\chude") :]
        for chunk in re.split(r"\\chude(?=\{)", tex)[1:]:
            number += 1
            title, end = group(chunk, 0)
            if number == 6:
                # The web follows the midterm outline for issue 6 (tự chỉnh đốn, tự đổi mới).
                gk = prepare((src / "tu_chinh_don.tex").read_text())
                title, end = group(gk[gk.index("\\chude") + 6 :], 0)
                chunk = gk[gk.index("\\chude") + 6 :]
            body = Tex().render(chunk[end:])
            chapter_no = int(chapter[1:])
            out[f"v{number}"] = (
                f"*Chương {chapter_no}. {inline(Tex().render(heading))}*\n\n"
                f"**Vấn đề {number}. {inline(Tex().render(title))}**\n\n{body}"
            )
    return out


# KTCT: rebuild paragraphs and lists from line positions in the PDF.
# Câu 1-6 and 14-20 come from the CLB 2025.2 outline; câu 7-13, which it dropped,
# from the CLB 2023.1 outline. Câu 21 is in no CLB outline.
KTCT_PDF = MAT / "ktct/KTCT_De_cuong_20252.pdf"
KTCT_PDF_OLD = MAT / "ktct/KTCT_De_cuong_20231.pdf"
KTCT_OLD = range(7, 14)


SUB = str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")
SUP = str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹")


def pdf_lines(pdf):
    """Text lines of a PDF with their position; each span is
    (left, width, text, bold, italic, offset from the line's widest span)."""
    xml = subprocess.run(
        ["pdftohtml", "-xml", "-i", "-q", "-stdout", str(pdf)],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    pages = {}
    page = 0
    for m in re.finditer(
        r'<page number="(\d+)"|<text top="(\d+)" left="(\d+)" width="(\d+)" '
        r'height="\d+" font="(\d+)">(.*?)</text>',
        xml,
    ):
        if m.group(1):
            page = int(m.group(1))
            continue
        top, left, width = int(m.group(2)), int(m.group(3)), int(m.group(4))
        if top < 75 or top > 1190:  # running header and page number
            continue
        raw = m.group(6)
        text = html.unescape(re.sub(r"<[^>]+>", "", raw))
        pages.setdefault(page, []).append(
            (top, left, width, text, "<b>" in raw, "<i>" in raw)
        )
    lines = []
    for page, spans in sorted(pages.items()):
        rows = []
        for span in sorted(spans):
            row = next((r for r in rows if abs(r["top"] - span[0]) <= 3), None)
            if row:
                row["spans"].append(span)
            else:
                rows.append({"page": page, "top": span[0], "spans": [span]})
        # Fraction parts, subscripts and primes sit a few pixels off their line:
        # measure every row from its widest span and attach the small ones.
        for row in rows:
            row["ref"] = max(row["spans"], key=lambda sp: sp[2])[0]
            row["small"] = all(len(sp[3].strip()) <= 2 for sp in row["spans"])
        base = [r for r in rows if not r["small"]]
        for row in rows:
            if not row["small"]:
                continue
            near = min(base, key=lambda b: abs(b["ref"] - row["ref"]), default=None)
            if near and abs(near["ref"] - row["ref"]) <= 13:
                near["spans"].extend(row["spans"])
            else:
                base.append(row)
        for row in sorted(base, key=lambda r: r["ref"]):
            row["spans"] = sorted(
                (left, width, text, bold, italic, top - row["ref"])
                for top, left, width, text, bold, italic in row["spans"]
            )
            row["left"] = row["spans"][0][0]
            row["right"] = max(sp[0] + sp[1] for sp in row["spans"])
            row["bold"] = all(sp[3] for sp in row["spans"] if sp[2].strip())
            lines.append(row)
    return lines


def paren(term):
    return f"({term})" if re.search(r"[ +−-]", term) else term


def math_spans(spans):
    """Write a numerator stacked over its denominator as "a/b" and small raised
    or lowered digits as super- or subscripts."""
    out = []
    i = 0
    while i < len(spans):
        run = []
        while i + len(run) < len(spans) and abs(spans[i + len(run)][5]) >= 10:
            run.append(spans[i + len(run)])
        num = "".join(sp[2].strip() for sp in run if sp[5] < 0)
        den = "".join(sp[2].strip() for sp in run if sp[5] > 0)
        if num and den:
            left, *_, bold, italic, _ = run[0]
            right = max(sp[0] + sp[1] for sp in run)
            out.append(
                (left, right - left, f"{paren(num)}/{paren(den)}", bold, italic, 0)
            )
            i += len(run)
            continue
        left, width, text, bold, italic, off = spans[i]
        if text.strip().isdigit() and 4 <= abs(off) <= 9:
            text = text.translate(SUB if off > 0 else SUP)
        out.append((left, width, text, bold, italic, off))
        i += 1
    return out


def spans_md(spans):
    out = ""
    prev_end = None
    for left, width, text, bold, italic, off in math_spans(spans):
        if (
            prev_end is not None
            and left - prev_end > 2
            and not (abs(off) >= 4 and len(text.strip()) <= 2)
            and text != "′"
            and not out.endswith(" ")
            and not text.startswith(" ")
        ):
            out += " "
        piece = text.replace("*", "\\*").replace("<", "&lt;")
        if bold and italic:
            piece = wrap(piece, "***")
        elif bold:
            piece = wrap(piece, "**")
        elif italic:
            piece = wrap(piece, "*")
        out += piece
        prev_end = left + width
    out = re.sub(
        r"\*\*\*\s*\*\*\*|\*\*\s*\*\*", lambda m: " " if " " in m.group(0) else "", out
    ).strip()
    # Markdown cannot close emphasis between punctuation and a letter ("**Về:**Nước").
    return re.sub(r"([.:;,)])(\*{1,3})(?=\w)", r"\1\2 ", out)


# The two tables, read cell by cell from the PDF (pages 15 and 21): text extraction
# interleaves their columns. Region = (page, first top, last top).
KTCT_TABLES = [
    (
        (15, 265, 1087),
        """| Nội dung | Nền KTTT định hướng XHCN | Nền KTTT TBCN |
|---|---|---|
| Mục đích | Hướng tới phát triển lực lượng sản xuất, xây dựng cơ sở vật chất kỹ thuật của CNXH, đặt lợi ích của nhân dân lên trên hết | Tạo ra sự phát triển kinh tế và tăng trưởng kinh tế bằng cách tạo ra lợi nhuận cho các chủ sở hữu tư nhân và doanh nghiệp |
| Quan hệ sở hữu | Được phân tán hơn, với sự tham gia của nhiều chủ sở hữu, bao gồm cả tư nhân, các doanh nghiệp nhà nước và các đối tác nước ngoài. Trong đó kinh tế nhà nước giữ vai trò chủ đạo nhằm đảm bảo rằng sự phát triển kinh tế được phân phối công bằng và bảo vệ môi trường. | Tập trung chủ yếu vào tay một số nhà tư sản giàu có, các công ty tư nhân và các tập đoàn đa quốc gia. |
| Quan hệ quản lý | Cơ chế thị trường tự điều tiết. Chính phủ có vai trò quyết định về các chính sách và biện pháp kinh tế nhằm đảm bảo sự phát triển kinh tế bền vững, công bằng và bảo vệ môi trường. | Cơ chế thị trường tự điều tiết. Được điều tiết bởi các doanh nghiệp tư nhân và sự chi phối của giới tài phiệt. |
| Quan hệ phân phối | Chính phủ trong nền kinh tế này có vai trò quan trọng trong việc quản lý và điều tiết phân phối kinh tế để đảm bảo tính công bằng trong việc phân phối tài nguyên và sản phẩm. Phân phối theo lao động, hiệu quả kinh tế, phân phối theo phúc lợi, trong đó phân phối theo lao động là chủ đạo. | Các doanh nghiệp tư nhân và cá nhân có quyền quyết định về việc sản xuất và phân phối sản phẩm của mình, và giá cả được xác định bởi sự cạnh tranh giữa các doanh nghiệp. Do đó, phân phối vốn góp là chủ đạo. Từ đó, việc phân phối kinh tế thường không đảm bảo tính công bằng và bình đẳng trong xã hội. |
| Kiến trúc thượng tầng | Bao gồm các cơ quan chính phủ và các tổ chức xã hội có trách nhiệm đảm bảo tính công bằng và bình đẳng trong phân phối kinh tế. Nhà nước do ĐCS cẩm quyền | Bao gồm các cơ quan chính phủ và các tổ chức kinh tế có trách nhiệm thực hiện việc phân phối tài nguyên và sản phẩm. Nhà nước do các đảng phái tranh cử cầm quyền. |""",
    ),
    (
        (21, 490, 971),
        """| Tiêu chí | CMCN 1.0 | CMCN 2.0 | CMCN 3.0 | CMCN 4.0 |
|---|---|---|---|---|
| Nơi khởi nguồn | Nước Anh | Nước Mỹ | Nước Mỹ | Dự báo bùng nổ ở nhiều trung tâm kinh tế |
| Thời gian bắt đầu | Giữa đến cuối thế kỷ XVIII | Cuối TK XIX đến đầu TK XX | Cuối TK XX | Dự báo khoảng giữa TK 21 |
| Thành tựu | Cơ khí hóa sản xuất, năng lượng đốt than, động cơ hơi nước | Điện khí hóa sản xuất, động cơ đốt trong, PP tổ chức SX dây chuyền,... | Kết nối không dây, điều khiển tự động, cá nhân hóa các thiết bị vi xử lý, Internet, công nghệ sinh học AND | Siêu CSDL (big data); siêu kết nối IoT, Trí tuệ nhân tạo AI,... |
| Kết quả | Khởi đầu Công nghiệp hóa, hình thành chủ nghĩa tư bản, nhưng vẫn dựa trên các phương pháp quản trị thủ công | Hạ tầng phát triển, hình thành chủ nghĩa tư bản độc quyền, thúc đẩy thương mại quốc tế | Bùng nổ thông tin, toàn cầu hóa | Siêu hạ tầng kỹ thuật, kinh tế tri thức thay cho kinh tế công nghiệp |""",
    ),
]
KTCT_TABLES_OLD = []
# Câu 13 of the 2023.1 outline draws the bars of P̄ and M̄ as lines and its ∑ in a
# math font, so these lines are typed from the rendered pages (None drops a line).
KTCT_FIXES_OLD = {
    (19, 890): None,  # the numerator row of the fraction below
    (19, 902): "+ Công thức: P̄′ = ∑Pi / ∑Ki",
    (19, 1050): "+ Công thức: P̄ = K.P̄′",
    (20, 156): "– *Trong tổng thể xã hội:* ta vẫn có ∑P̄ = ∑M̄.",
    (20, 299): "thực tế lại chính là lợi nhuận bình quân ( P̄)",
    (20, 405): "giá cả sản xuất (K + P̄ )",
    (20, 442): "– *Trong tổng thể xã hội:* ∑(K + P̄) = ∑(C + V + M)",
    (20, 585): "nhiên thực tế giá cả xoay quanh mức giá cả sản xuất (K+ P̄)",
}

MARKER = re.compile(r"^(–|•|\+|\\\*)\s*")
TEXT_COLUMN = {1: 129, 2: 168, 3: 200}  # where an item's wrapped lines start


def ktct():
    new = ktct_pdf(KTCT_PDF, KTCT_TABLES)
    old = ktct_pdf(KTCT_PDF_OLD, KTCT_TABLES_OLD, KTCT_FIXES_OLD)
    merged = {k: v for k, v in new.items() if int(k[1:]) not in KTCT_OLD}
    merged |= {f"q{n}": old[f"q{n}"] for n in KTCT_OLD}
    return dict(sorted(merged.items(), key=lambda kv: int(kv[0][1:])))


def ktct_pdf(pdf, tables, fixes=None):
    fixes = fixes or {}
    lines = [
        line
        for line in pdf_lines(pdf)
        if fixes.get((line["page"], line["top"]), "") is not None
    ]
    sections = {}
    blocks = None
    title = None
    for k, line in enumerate(lines):
        text = fixes.get((line["page"], line["top"])) or spans_md(line["spans"])
        plain = re.sub(r"[*\\]", "", text).strip()
        m = re.fullmatch(r"Câu (\d+)", plain)
        if m and line["bold"]:
            title, blocks = [], []
            sections[f"q{m.group(1)}"] = (title, blocks)
            continue
        if blocks is None:
            continue
        if not blocks and line["bold"] and 100 <= line["left"] <= 110:
            title.append(plain)
            continue
        table = next(
            (
                md
                for (page, top0, top1), md in tables
                if line["page"] == page and top0 <= line["top"] <= top1
            ),
            None,
        )
        if table is not None:
            if not blocks or blocks[-1].get("text") != table:
                blocks.append({"kind": "raw", "text": table})
            continue
        prev = lines[k - 1]
        gap = line["top"] - prev["top"] if prev["page"] == line["page"] else 28
        ended = prev["right"] < 790  # the previous line closed its paragraph
        last = blocks[-1] if blocks else {"kind": None}
        # a marker set in the same bold or italic as its item: "**– *x***" -> "– ***x***"
        text = re.sub(r"^(\*{1,3})(–|•|\+)\s+", r"\2 \1", text)
        marker = MARKER.match(text)
        if marker and line["left"] >= 105:
            level = 1 if line["left"] < 140 else 2 if line["left"] < 175 else 3
            blocks.append(
                {"kind": "item", "level": level, "paras": [text[marker.end() :]]}
            )
        elif (
            line["bold"]
            and (line["left"] <= 95 or (line["left"] <= 110 and line["right"] < 790))
            and (gap >= 33 or ended or last["kind"] == "h")
        ):
            if last["kind"] == "h" and gap < 33:
                last["text"] += " " + plain
            else:
                blocks.append({"kind": "h", "text": plain})
        elif last["kind"] == "item" and line["left"] >= TEXT_COLUMN[1] - 2:
            # belongs to the deepest open item whose text column it reaches
            level = max(l for l, col in TEXT_COLUMN.items() if line["left"] >= col - 2)
            level = min(level, last["level"])
            owner = last if level == last["level"] else None
            starts = line["left"] > TEXT_COLUMN[level] + 10 or ended or gap >= 35
            if owner is None:
                blocks.append(
                    {"kind": "item", "level": level, "paras": [text], "more": True}
                )
            elif starts:
                owner["paras"].append(text)
            else:
                owner["paras"][-1] = join(owner["paras"][-1], text)
        elif (
            last["kind"] == "p"
            and (line["left"] <= 90 or abs(line["left"] - last["left"]) <= 3)
            and not ended
            and gap < 35
        ):
            last["text"] = join(last["text"], text)
        else:
            blocks.append({"kind": "p", "text": text, "left": line["left"]})
    return {
        key: render_blocks(f"Câu {key[1:]}. " + " ".join(title), blocks)
        for key, (title, blocks) in sections.items()
    }


def join(a, b):
    """Join two wrapped lines; a line that ends in a hyphen continues the word."""
    return a + b if a.endswith("-") else a + " " + b


def render_blocks(title, blocks):
    out = []
    for b in blocks:
        if b["kind"] == "item":
            pad = "  " * b["level"]
            paras = [indent(p, pad, pad) for p in b["paras"]]
            if not b.get("more"):
                paras[0] = "  " * (b["level"] - 1) + "- " + paras[0].lstrip()
            out.append(("item", "\n\n".join(paras)))
        elif b["kind"] == "h":
            out.append(("block", f"### {b['text']}"))
        else:
            out.append(("block", b["text"]))
    md = ""
    for n, (kind, text) in enumerate(out):
        tight = (
            kind == "item"
            and n
            and out[n - 1][0] == "item"
            and "\n\n" not in text
            and "\n\n" not in out[n - 1][1]
        )
        md += ("\n" if tight else "\n\n") + text
    return f"**{title}**\n\n{md}"


# ---------------------------------------------------------------- check


FURNITURE = re.compile(
    r"(?m)^(Đề cương [^\n]*(Kỳ|Giữa kỳ) 2026\.1|Đề cương Lịch sử Đảng Cộng sản Việt Nam|"
    r"Hỗ trợ Sinh viên Bách Khoa|CLB Hỗ Trợ Học Tập|\d+)\s*$"
)


def words(text):
    return re.findall(r"\w+", text.lower())


def pdf_text(pdf, first=None, last=None):
    pages = ["-f", str(first), "-l", str(last)] if first else []
    text = subprocess.run(
        ["pdftotext", *pages, str(pdf), "-"], capture_output=True, text=True, check=True
    ).stdout
    return FURNITURE.sub("", text)


def compare(label, mds, pdf, first=None, last=None):
    """Print how much of the outline is found, in order, in the PDF and the runs that differ."""
    a = words(re.sub(r"<[^>]+>|&lt;", " ", "\n".join(mds)))
    b = words(pdf_text(pdf, first, last))
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    matched = sum(block.size for block in sm.get_matching_blocks())
    print(
        f"{label}: {matched / len(a):.1%} of {len(a)} outline words in the PDF, "
        f"{matched / len(b):.1%} of {len(b)} PDF words in the outline"
    )
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op in ("delete", "replace") and i2 - i1 >= 3:
            print("   only in web:", " ".join(a[i1:i2])[:160])
        if op in ("insert", "replace") and j2 - j1 >= 3:
            print("   only in PDF:", " ".join(b[j1:j2])[:160])


def main():
    targets = {"lsd": lsd(), "tthcm": tthcm(), "ktct": ktct()}
    for subject, files in targets.items():
        folder = CONTENT / subject / "outline"
        folder.mkdir(parents=True, exist_ok=True)
        for old in folder.glob("*.md"):
            if old.stem not in files:
                old.unlink()
        for name, md in files.items():
            (folder / f"{name}.md").write_text(tidy(md))
        print(f"{subject}: {len(files)} sections")
    if "--check" in sys.argv:
        check(targets)
    return 0


def check(targets):
    lsd_md, th = targets["lsd"], targets["tthcm"]
    compare(
        "lsd",
        [lsd_md[f"c{n}"] for n in range(1, 16)],
        MAT / "lsd/De_cuong_Lich_su_Dang.pdf",
        3,
        25,
    )
    # VĐ1-7 follow the current sources, which only the midterm PDF was built from.
    compare(
        "tthcm v1-v7",
        [th[f"v{n}"] for n in range(1, 8)],
        MAT / "tthcm/De_cuong_TTHCM_20261_giua_ky.pdf",
        4,
        34,
    )
    compare(
        "tthcm v8-v11",
        [th[f"v{n}"] for n in range(8, 12)],
        MAT / "tthcm/De_cuong_TTHCM_20261.pdf",
        28,
        41,
    )
    compare("tthcm intro", [th["intro"]], MAT / "tthcm/De_cuong_TTHCM_20261.pdf", 2, 3)
    compare(
        "tthcm appendix",
        [th["appendix"]],
        MAT / "tthcm/De_cuong_TTHCM_20261.pdf",
        42,
        44,
    )
    kt = targets["ktct"]
    new = [n for n in range(1, 21) if n not in KTCT_OLD]
    compare("ktct 2025.2", [kt[f"q{n}"] for n in new], KTCT_PDF)
    compare("ktct 2023.1", [kt[f"q{n}"] for n in KTCT_OLD], KTCT_PDF_OLD, 10, 20)


if __name__ == "__main__":
    sys.exit(main())
