#!/usr/bin/env python3
"""Record every local material (pages, bytes) so CI can check refs without them.

Run after adding files under materials/. Needs pdfinfo (poppler) for PDF page counts.
"""

import json
import pathlib
import re
import subprocess

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "content" / "materials.manifest.json"


def pdf_pages(path):
    info = subprocess.run(
        ["pdfinfo", str(path)], capture_output=True, text=True, check=True
    ).stdout
    return int(re.search(r"^Pages:\s+(\d+)", info, re.MULTILINE).group(1))


def main():
    manifest = {}
    for path in sorted((ROOT / "materials").rglob("*")):
        if not path.is_file() or path.name.startswith("."):
            continue
        rel = path.relative_to(ROOT).as_posix()
        if rel.startswith("materials/fr/"):  # generated clips and work files, never cited
            continue
        pages = pdf_pages(path) if path.suffix == ".pdf" else 1
        manifest[rel] = {"pages": pages, "bytes": path.stat().st_size}
    OUT.write_text(json.dumps(manifest, ensure_ascii=False, indent=1) + "\n")
    print(f"{len(manifest)} files -> {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
