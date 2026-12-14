#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy", "pillow", "boto3"]
# ///
"""Build the French vocabulary list from the two videos in data/.

Each video shows one word per slide: an illustration and the Vietnamese meaning on the
left, the article, the French word and a Vietnamese-style pronunciation on the right.

    uv run scripts/french_vocab.py segment   # find where each slide starts and ends

numpy differences about 190k sampled frames; pillow crops the illustrations. Both are
only needed here, so they are inline script dependencies, not project ones.
"""

import itertools
import json
import os
import pathlib
import re
import subprocess
import sys

import numpy as np
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
WORK = ROOT / "materials" / "fr" / "work"
PARTS = (1, 2)
FPS = 10

# Regions of a 1280x720 slide (x, y, width, height).
TEXT = (720, 160, 540, 400)  # article, French word, pronunciation; below the flag
SIG = (36, 27)  # the text region shrunk to a signature, one per sampled frame
STILL = 0.5  # mean change (0-255) under which the text is standing still
HOLD = 15  # frames (1.5 s) the text must stand still to count as a slide
SAME = 2.0  # mean difference under which two holds show the same text


def video(part):
    return DATA / f"List từ vựng part {part}.mp4"


def signatures(part):
    """The text region of every sampled frame, shrunk to SIG pixels, in grey."""
    x, y, w, h = TEXT
    vf = (
        f"fps={FPS},crop={w}:{h}:{x}:{y},scale={SIG[0]}:{SIG[1]}:flags=area,format=gray"
    )
    cmd = ["ffmpeg", "-v", "error", "-i", str(video(part)), "-an", "-vf", vf]
    cmd += ["-f", "rawvideo", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, SIG[1], SIG[0])


def holds(sig):
    """Runs of frames where the text stands still, merged when they show the same text.

    Words change with a cut or a one-second cross-fade; animated pictures stay outside
    the text region, so a run ends only when the text itself changes."""
    f = sig.astype(np.int16)
    step = np.abs(np.diff(f, axis=0)).mean(axis=(1, 2))
    moving = np.concatenate([[True], step >= STILL]) | np.concatenate(
        [step >= STILL, [True]]
    )
    runs = []
    start = None
    for i, m in enumerate(np.append(moving, True)):
        if not m and start is None:
            start = i
        elif m and start is not None:
            if i - start >= HOLD:
                runs.append([start, i])
            start = None
    merged = []
    for a, b in runs:
        if merged:
            pa, pb = merged[-1]
            if np.abs(f[(pa + pb) // 2] - f[(a + b) // 2]).mean() < SAME:
                merged[-1][1] = b
                continue
        merged.append([a, b])
    return merged


def segment():
    """Slides as [start, end) in seconds: each runs from the end of the change into it to
    the start of the change out of it, so cross-fades belong to neither neighbour."""
    WORK.mkdir(parents=True, exist_ok=True)
    out = {}
    for part in PARTS:
        sig = signatures(part)
        runs = holds(sig)
        out[part] = [[round(a / FPS, 2), round(b / FPS, 2)] for a, b in runs]
        lengths = np.array([b - a for a, b in runs]) / FPS
        print(
            f"part {part}: {len(sig) / FPS / 60:.1f} min, {len(runs)} slides, "
            f"seconds p5/p50/p95 {np.percentile(lengths, [5, 50, 95]).round(1)}"
        )
    (WORK / "slides.json").write_text(json.dumps(out))


def frames():
    """One full-size PNG from the middle of every slide, for reading and cropping."""
    slides = json.loads((WORK / "slides.json").read_text())
    for part in PARTS:
        folder = WORK / f"frames_p{part}"
        folder.mkdir(exist_ok=True)
        for n, (a, b) in enumerate(slides[str(part)], 1):
            out = folder / f"{n:04d}.png"
            if out.exists():
                continue
            t = f"{(a + b) / 2:.2f}"
            cmd = ["ffmpeg", "-v", "error", "-ss", t, "-i", str(video(part))]
            subprocess.run([*cmd, "-frames:v", "1", str(out)], check=True)
        print(f"part {part}: {len(slides[str(part)])} frames")


def masks(rgb):
    """Pixels of each kind of text on a slide: black French text on the right, the
    orange-red pronunciation under it, the yellow meaning under the picture."""
    a = rgb.astype(np.int16)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    spread = a.max(axis=2) - a.min(axis=2)
    h, w = r.shape
    ys, xs = np.mgrid[0:h, 0:w]
    right = (xs >= 640) & (ys >= 100) & ~((xs >= 1060) & (ys < 170))  # not the flag
    return {
        "french": right & (a.max(axis=2) < 110) & (spread < 50),
        "pronunciation": right & (r > 170) & (g > 40) & (g < 150) & (b < 110),
        "meaning": (ys >= 430) & (r > 190) & (g >= 150) & (g < 225) & (b < 120),
    }


def text_image(mask, pad=12):
    """Black-on-white crop of the mask, doubled, as tesseract reads best."""
    rows, cols = np.flatnonzero(mask.any(axis=1)), np.flatnonzero(mask.any(axis=0))
    if len(rows) == 0 or mask.sum() < 40:
        return None
    y0, y1 = max(rows[0] - pad, 0), rows[-1] + pad
    x0, x1 = max(cols[0] - pad, 0), cols[-1] + pad
    img = Image.fromarray(np.where(mask[y0:y1, x0:x1], 0, 255).astype(np.uint8))
    return img.resize((img.width * 2, img.height * 2), Image.LANCZOS)


def tesseract(img, lang, psm):
    proc = subprocess.run(
        ["tesseract", "stdin", "stdout", "-l", lang, "--psm", str(psm)],
        input=_png(img),
        capture_output=True,
        check=True,
    )
    return " ".join(proc.stdout.decode().split())


def _png(img):
    import io

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def read_slide(path):
    m = masks(np.asarray(Image.open(path).convert("RGB")))
    out = {}
    for kind, lang, psm in (
        ("french", "fra", 6),
        ("pronunciation", "vie", 7),
        ("meaning", "vie", 6),
    ):
        img = text_image(m[kind])
        out[kind] = tesseract(img, lang, psm) if img else ""
    return out


def ocr():
    """Tesseract reading of every slide, cached in ocr.json."""
    from concurrent.futures import ThreadPoolExecutor

    cache = WORK / "ocr.json"
    done = json.loads(cache.read_text()) if cache.exists() else {}
    paths = sorted(WORK.glob("frames_p*/*.png"))
    todo = [p for p in paths if f"{p.parent.name}/{p.stem}" not in done]
    with ThreadPoolExecutor(8) as pool:
        for path, res in zip(todo, pool.map(read_slide, todo)):
            done[f"{path.parent.name}/{path.stem}"] = res
    cache.write_text(json.dumps(done, ensure_ascii=False, indent=0, sort_keys=True))
    print(f"{len(done)} slides read")


MEDIA = ROOT / "materials" / "fr" / "media"


def clip_one(job):
    """One slide as a small MP4: 640x360 H.264 for a still picture, HE-AAC mono."""
    src, a, b, out = job
    if out.exists():
        return
    cmd = ["ffmpeg", "-v", "error", "-y", "-ss", f"{a:.2f}", "-to", f"{b:.2f}"]
    cmd += ["-i", str(src), "-vf", "scale=640:360", "-c:v", "libx264", "-crf", "32"]
    cmd += [
        "-preset",
        "slow",
        "-tune",
        "stillimage",
        "-g",
        "300",
        "-pix_fmt",
        "yuv420p",
    ]
    cmd += ["-c:a", "aac_at", "-profile:a", "4", "-b:a", "32k", "-ac", "1"]
    cmd += ["-movflags", "+faststart", str(out)]
    subprocess.run(cmd, check=True)


def silences(part):
    """Quiet stretches of the soundtrack as (start, end) seconds, cached."""
    cache = WORK / f"silence_p{part}.json"
    if not cache.exists():
        cmd = ["ffmpeg", "-nostats", "-i", str(video(part)), "-vn"]
        cmd += ["-af", "silencedetect=noise=-40dB:d=0.25", "-f", "null", "-"]
        log = subprocess.run(cmd, capture_output=True, text=True, check=True).stderr
        starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", log)]
        ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", log)]
        cache.write_text(json.dumps(list(zip(starts, ends))))
    return json.loads(cache.read_text())


def ranges(part):
    """Clip times: neighbouring slides meet at a cut in the middle of the longest
    quiet stretch around the change between them, so no word is clipped and the
    cross-fade is shared; the first and last slide keep their outer edges."""
    slides = json.loads((WORK / "slides.json").read_text())[str(part)]
    quiet = silences(part)
    cuts = []
    for (_, end), (start, _) in itertools.pairwise(slides):
        near = [
            (
                min(b, start + 0.5) - max(a, end - 0.5),
                max(a, end - 0.5),
                min(b, start + 0.5),
            )
            for a, b in quiet
            if a < start + 0.5 and b > end - 0.5
        ]
        if near:
            _, a, b = max(near)
            cuts.append(round((a + b) / 2, 2))
        else:
            cuts.append(round((end + start) / 2, 2))
    starts = [slides[0][0], *cuts]
    ends = [*cuts, slides[-1][1]]
    return list(zip(starts, ends))


def clips():
    """Encode every slide; a clip whose times changed since last run is redone."""
    from concurrent.futures import ThreadPoolExecutor

    folder = MEDIA / "clips"
    folder.mkdir(parents=True, exist_ok=True)
    made_file = WORK / "clip_ranges.json"
    made = json.loads(made_file.read_text()) if made_file.exists() else {}
    jobs, now = [], {}
    for part in PARTS:
        for n, (a, b) in enumerate(ranges(part), 1):
            out = folder / f"p{part}-{n:04d}.mp4"
            now[out.stem] = [a, b]
            if made.get(out.stem) != [a, b]:
                out.unlink(missing_ok=True)
            jobs.append((video(part), a, b, out))
    with ThreadPoolExecutor(6) as pool:
        list(pool.map(clip_one, jobs))
    made_file.write_text(json.dumps(now))
    size = sum(f.stat().st_size for f in folder.glob("*.mp4"))
    print(f"{len(jobs)} clips, {size / 2**20:.1f} MiB")


def picture_one(path):
    """The illustration: what differs from the background left of the text, above
    the meaning, cropped and saved as a small WebP."""
    out = MEDIA / "img" / f"{path.parent.name[-2:]}-{path.stem}.webp"
    if out.exists():
        return
    rgb = np.asarray(Image.open(path).convert("RGB"))
    a = rgb.astype(np.int16)
    m = masks(rgb)
    rows = np.flatnonzero(m["meaning"].sum(axis=1) > 3)
    bottom = rows[0] - 8 if len(rows) else 560
    ink = np.abs(a - a[-1, 640]).sum(axis=2) > 40
    text = np.pad(m["french"] | m["pronunciation"], 6)
    text = np.lib.stride_tricks.sliding_window_view(text, (13, 13)).any(axis=(2, 3))
    ink &= ~text  # the text and its anti-aliased edge
    ink[:, 900:] = False
    ink[bottom:] = False
    # The picture is the block of columns with the most ink; text sits apart from it.
    cols = np.append(ink.sum(axis=0) > 2, False)
    runs, start, last = [], None, None
    for x, on in enumerate(cols):
        if on:
            if start is None or x - last > 30:
                if start is not None:
                    runs.append((start, last + 1))
                start = x
            last = x
    if start is not None:
        runs.append((start, last + 1))
    if not runs:
        return
    x0, x1 = max(runs, key=lambda r: ink[:, r[0] : r[1]].sum())
    ys = np.flatnonzero(ink[:, x0:x1].sum(axis=1) > 2)
    if len(ys) == 0:
        return
    img = Image.fromarray(rgb[ys[0] : ys[-1] + 1, x0:x1])
    img.thumbnail((240, 240), Image.LANCZOS)
    img.save(out, "WEBP", quality=72, method=6)


def pictures():
    from concurrent.futures import ThreadPoolExecutor

    (MEDIA / "img").mkdir(parents=True, exist_ok=True)
    paths = sorted(WORK.glob("frames_p*/*.png"))
    with ThreadPoolExecutor(8) as pool:
        list(pool.map(picture_one, paths))
    size = sum(f.stat().st_size for f in (MEDIA / "img").glob("*.webp"))
    print(f"{len(paths)} pictures, {size / 2**20:.1f} MiB")


BUCKET = "web-on-thi-ck-media"
MEDIA_URL = "https://pub-4dd556ac378a41d7be32aeb4d7c4ffd0.r2.dev"
VOCAB = ROOT / "content" / "fr" / "vocab.json"


def r2():
    """S3 client for R2 from the Cloudflare API token in .env: the access key is the
    token's id and the secret is the SHA-256 of its value (Cloudflare R2 docs)."""
    import hashlib
    import os
    import urllib.request

    import boto3

    env = dict(
        line.split("=", 1)
        for line in (ROOT / ".env").read_text().splitlines()
        if "=" in line and not line.startswith("#")
    )
    token = os.environ.get("API_KEY_CLOUDFLARE") or env[
        "API_KEY_CLOUDFLARE"
    ].strip().strip("\"'")

    def api(path):
        req = urllib.request.Request(
            "https://api.cloudflare.com/client/v4" + path,
            headers={"Authorization": f"Bearer {token}"},
        )
        with urllib.request.urlopen(req, timeout=30) as res:
            return json.load(res)["result"]

    token_id = api("/user/tokens/verify")["id"]
    account = api("/accounts")[0]["id"]
    return boto3.client(
        "s3",
        endpoint_url=f"https://{account}.r2.cloudflarestorage.com",
        aws_access_key_id=token_id,
        aws_secret_access_key=hashlib.sha256(token.encode()).hexdigest(),
        region_name="auto",
    )


def upload():
    """Put the clip and picture of every listed word in the bucket, skipping those
    already there with the same size. Served as immutable for a year: a re-cut
    file changes size and is replaced, and only early samples were ever re-cut."""
    from concurrent.futures import ThreadPoolExecutor

    s3 = r2()
    have = {}
    for page in s3.get_paginator("list_objects_v2").paginate(Bucket=BUCKET):
        have.update((o["Key"], o["Size"]) for o in page.get("Contents", []))
    words = json.loads(VOCAB.read_text())["words"]
    jobs = []
    for w in words:
        for key, path, kind in (
            (f"clips/{w['id']}.mp4", MEDIA / "clips" / f"{w['id']}.mp4", "video/mp4"),
            (f"img/{w['id']}.webp", MEDIA / "img" / f"{w['id']}.webp", "image/webp"),
        ):
            if path.exists() and have.get(key) != path.stat().st_size:
                jobs.append((key, path, kind))

    def put(job):
        key, path, kind = job
        s3.upload_file(
            str(path),
            BUCKET,
            key,
            ExtraArgs={
                "ContentType": kind,
                "CacheControl": "public, max-age=31536000, immutable",
            },
        )

    with ThreadPoolExecutor(8) as pool:
        list(pool.map(put, jobs))
    print(f"uploaded {len(jobs)} files, {len(have)} were already there")


READ_PROMPT = """You are reading slides of a French vocabulary video made for Vietnamese
learners. Open and look at each of these image files (paths relative to the current
folder):

{files}

A word slide shows a picture on the left with the Vietnamese meaning (yellow) under it,
and on the right an article in parentheses, the French word in bold black and, under it
in orange-red, how a Vietnamese speaker says it. Any other slide (channel intro, title,
list of contents, a section title such as "Substantif - Nom") is "other".

Copy text exactly as shown: same spelling, capitals, accents, Vietnamese diacritics,
spaces and punctuation, even when it looks wrong. Do not translate or correct anything.

Reply with only one JSON object, no prose, mapping each file path to either
{{"kind": "word", "article": "<text inside the parentheses, or null>", "french": "...",
"pronunciation": "...", "meaning": "..."}} or {{"kind": "other", "text": "<the main text>"}}."""

READERS = {
    "neon": "Gemini 4 Neon (Medium)",
    "carbon": "Gemini 4 Carbon (Medium)",
    "hydrogen": "Gemini 4 Hydrogen (High)",
}


def agy_run(cmd):
    """Run agy without a terminal; stop everything rather than open a sign-in page or
    keep asking once the quota is gone."""
    proc = subprocess.run(
        cmd,
        cwd=WORK,
        capture_output=True,
        text=True,
        check=False,
        stdin=subprocess.DEVNULL,
    )
    out = proc.stdout + proc.stderr
    if "Authentication required" in out or "quota reached" in out:
        print("agy stopped:", out.strip().splitlines()[0][:120], flush=True)
        os._exit(3)
    return proc


def read_batch(model, files):
    prompt = READ_PROMPT.format(files="\n".join(files))
    cmd = ["agy", "-p", prompt, "--model", model, "--output-format", "json"]
    cmd += ["--print-timeout", "900s"]
    proc = agy_run(cmd)
    try:
        reply = json.loads(proc.stdout)["response"]
        found = json.loads(reply[reply.index("{") : reply.rindex("}") + 1])
    except (ValueError, KeyError):
        return {}
    return {f: found[f] for f in files if isinstance(found.get(f), dict)}


def read(reader, batch=25, workers=2, only=None):
    """Ask a Gemini agent (agy) to transcribe every slide; cached per reader, so a
    rerun only asks again for slides it has no answer for."""
    from concurrent.futures import ThreadPoolExecutor, as_completed

    cache = WORK / f"read_{reader}.json"
    done = json.loads(cache.read_text()) if cache.exists() else {}
    files = [str(p.relative_to(WORK)) for p in sorted(WORK.glob("frames_p*/*.png"))]
    todo = [f for f in files if f not in done and (only is None or f in only)]
    batches = [todo[i : i + batch] for i in range(0, len(todo), batch)]
    with ThreadPoolExecutor(workers) as pool:
        futures = [pool.submit(read_batch, READERS[reader], b) for b in batches]
        for n, fut in enumerate(as_completed(futures), 1):
            done.update(fut.result())
            cache.write_text(
                json.dumps(done, ensure_ascii=False, indent=0, sort_keys=True)
            )
            print(
                f"{reader}: {n}/{len(batches)} batches, {len(done)}/{len(files)} slides",
                flush=True,
            )


FIELDS = ("article", "french", "pronunciation", "meaning")


def norm(entry):
    if entry.get("kind") != "word":
        return ("other", " ".join(str(entry.get("text", "")).split()))
    out = [" ".join(str(entry.get(k) or "").split()) for k in FIELDS]
    out[0] = out[0].strip("() ").lower()
    return ("word", *out)


def build(settle=None):
    """Merge the readers into content/fr/vocab.json. Two readers that agree win; a
    third settles disagreements by majority; anything still split is marked low."""
    reads = {
        r: json.loads((WORK / f"read_{r}.json").read_text())
        for r in READERS
        if (WORK / f"read_{r}.json").exists()
    }
    files = [str(p.relative_to(WORK)) for p in sorted(WORK.glob("frames_p*/*.png"))]
    split = [
        f
        for f in files
        if len({norm(reads[r][f]) for r in ("neon", "carbon") if f in reads[r]}) != 1
    ]
    if settle is None:
        settle = "--settle" in sys.argv
    if split and settle:
        read("hydrogen", only=set(split))
        return build(settle=False)
    old = json.loads(VOCAB.read_text()) if VOCAB.exists() else {}
    examples = {w["id"]: w.get("example") for w in old.get("words", [])}
    words, sections, section, low = [], [], None, []
    for f in files:
        votes = [norm(reads[r][f]) for r in READERS if f in reads.get(r, {})]
        best = max(set(votes), key=votes.count) if votes else ("other", "")
        sure = votes.count(best) >= 2
        if best[0] == "other":
            if " - " in best[1] and len(best[1]) < 40:  # a section title
                section = best[1]
                sections.append({"id": f"s{len(sections) + 1}", "label": section})
            continue
        wid = f"p{f[8]}-{pathlib.Path(f).stem}"
        _, article, french, pron, meaning = best
        if words and (words[-1]["word"], words[-1]["meaning"]) == (french, meaning):
            continue  # the same slide split in two
        if not sure:
            low.append(wid)
        words.append(
            {
                "id": wid,
                "section": sections[-1]["id"] if sections else "s0",
                "article": article or None,
                "word": french,
                "pron": pron,
                "meaning": meaning,
                "example": examples.get(wid),
                **({} if sure else {"confidence": "low"}),
            }
        )
    VOCAB.write_text(
        json.dumps(
            {"media": MEDIA_URL, "sections": sections, "words": words},
            ensure_ascii=False,
            indent=1,
        )
        + "\n"
    )
    print(
        f"{len(words)} words, {len(sections)} sections, {len(split)} split, {len(low)} low"
    )


EXAMPLE_PROMPT = """For each French word below, write ONE short, natural, everyday French
sentence (A1-A2 level, 5-12 words) that uses the word in exactly the sense given by its
Vietnamese meaning, and its Vietnamese translation. Keep the article/gender shown.
Input is JSON lines of id, word and meaning:

{items}

Reply with only one JSON object mapping each id to {{"fr": "...", "vi": "..."}}."""

CHECK_PROMPT = """Check these French example sentences for Vietnamese learners. For each,
the sentence must be correct French, use the word in the sense of the given Vietnamese
meaning, and the Vietnamese translation must be accurate. Input JSON lines:

{items}

Reply with only one JSON object mapping each id to {{"ok": true}} or, if anything is
wrong, {{"ok": false, "fr": "<fixed sentence>", "vi": "<fixed translation>"}}."""


def agy_json(prompt, model):
    cmd = ["agy", "-p", prompt, "--model", model, "--output-format", "json"]
    cmd += ["--print-timeout", "900s"]
    proc = agy_run(cmd)
    try:
        reply = json.loads(proc.stdout)["response"]
        return json.loads(reply[reply.index("{") : reply.rindex("}") + 1])
    except (ValueError, KeyError):
        return {}


def example_batch(words):
    line = lambda w, extra=None: json.dumps(
        {
            "id": w["id"],
            "word": " ".join(filter(None, [w["article"], w["word"]])),
            "meaning": w["meaning"],
            **(extra or {}),
        },
        ensure_ascii=False,
    )
    made = agy_json(
        EXAMPLE_PROMPT.format(items="\n".join(line(w) for w in words)),
        READERS["neon"],
    )
    made = {k: v for k, v in made.items() if isinstance(v, dict) and v.get("fr")}
    ready = [w for w in words if w["id"] in made]
    checked = agy_json(
        CHECK_PROMPT.format(items="\n".join(line(w, made[w["id"]]) for w in ready)),
        READERS["carbon"],
    )
    out = {}
    for w in ready:
        c = checked.get(w["id"])
        if not isinstance(c, dict):
            continue
        ex = made[w["id"]] if c.get("ok") else {"fr": c.get("fr"), "vi": c.get("vi")}
        if ex.get("fr") and ex.get("vi"):
            out[w["id"]] = {"fr": ex["fr"], "vi": ex["vi"], "by": "Gemini"}
    return out


def examples(batch=40, workers=4):
    """Example sentences written by one Gemini model and checked by another."""
    from concurrent.futures import ThreadPoolExecutor, as_completed

    data = json.loads(VOCAB.read_text())
    todo = [w for w in data["words"] if not w.get("example")]
    batches = [todo[i : i + batch] for i in range(0, len(todo), batch)]
    got = {}
    with ThreadPoolExecutor(workers) as pool:
        for n, fut in enumerate(
            as_completed([pool.submit(example_batch, b) for b in batches]), 1
        ):
            got.update(fut.result())
            print(f"examples: {n}/{len(batches)} batches, {len(got)} made", flush=True)
            for w in data["words"]:
                if w["id"] in got:
                    w["example"] = got[w["id"]]
            VOCAB.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")


def main():
    if sys.argv[1:2] == ["read"]:
        read(sys.argv[2])
        return 0
    steps = {
        "build": build,
        "examples": examples,
        "upload": upload,
        "segment": segment,
        "frames": frames,
        "ocr": ocr,
        "clips": clips,
        "pictures": pictures,
    }
    if len(sys.argv) < 2 or sys.argv[1] not in steps:
        print(__doc__)
        return 2
    steps[sys.argv[1]]()
    return 0


if __name__ == "__main__":
    sys.exit(main())
