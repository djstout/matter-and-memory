#!/usr/bin/env python3
"""Make two independent readings of the scan, to check the main OCR against.

    python3 scripts/read_scan.py              # every page that has no reading yet
    python3 scripts/read_scan.py 12 120-130   # these PDF pages (again)

For each PDF page (= scan leaf) it writes
    proofreading/readings/ia/NNN.txt       the Internet Archive's OCR of the page, from its hOCR
    proofreading/readings/vision/NNN.txt   Apple Vision's reading of the full-resolution page image
    proofreading/readings/vision-boxes/NNN.tsv   the same, each line with its box on the page (x0 y0 x1 y1, fractions)

A word all three readings agree on is almost certainly what the page prints; where they differ, look at the scan.

The Vision reading needs the page images (original/…page images.zip, not committed: download
mattermemor00berg_jp2.zip from https://archive.org/details/mattermemor00berg) and macOS with Xcode's
command-line tools: the helper scripts/tools/vision_ocr.swift is compiled on first use. A few of the images are a
JPEG 2000 variant macOS can't decode; those go through OpenJPEG first (`brew install openjpeg`).
"""
import html
import re
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ORIG = ROOT / "original"
HOCR = ORIG / "Matter and Memory (1911) - Internet Archive hOCR.html"
IMAGES = ORIG / "Matter and Memory (1911) - page images.zip"
OUT = ROOT / "proofreading" / "readings"
HELPER_SRC = ROOT / "scripts" / "tools" / "vision_ocr.swift"


def hocr_pages():
    """The hOCR's text, one string per page, lines in reading order."""
    doc = HOCR.read_text(encoding="utf-8")
    pages = []
    for page in re.split(r'<div class="ocr_page"', doc)[1:]:
        lines = []
        for line in re.findall(r'<span class="ocr_line".*?</span>\s*</span>', page, re.S):
            words = re.findall(r'<span class="ocrx_word"[^>]*>(.*?)</span>', line, re.S)
            lines.append(" ".join(html.unescape(re.sub(r"<[^>]+>", "", w)).strip() for w in words))
        pages.append("\n".join(l for l in lines if l.strip()) + "\n")
    return pages


def parse_pages(args, last):
    if not args:
        return list(range(1, last + 1))
    pages = []
    for a in args:
        lo, _, hi = a.partition("-")
        pages += range(int(lo), int(hi or lo) + 1)
    return pages


def main():
    # The scan has 368 leaves; the first and last (0 and 367) are colour cards the PDF leaves out, so PDF page p is
    # leaf p, in both the hOCR and the page images.
    ia = hocr_pages()
    pages = parse_pages(sys.argv[1:], len(ia) - 2)
    redo = bool(sys.argv[1:])
    for kind in ("ia", "vision", "vision-boxes"):
        (OUT / kind).mkdir(parents=True, exist_ok=True)
    images = zipfile.ZipFile(IMAGES)
    jp2 = sorted(n for n in images.namelist() if n.endswith(".jp2"))   # leaf 0 first
    assert len(jp2) == len(ia), (len(jp2), len(ia))
    with tempfile.TemporaryDirectory() as tmp:
        exe = None
        for n, p in enumerate(pages, 1):
            out_ia, out_vi = OUT / "ia" / f"{p:03d}.txt", OUT / "vision" / f"{p:03d}.txt"
            if redo or not out_ia.exists():
                out_ia.write_text(ia[p], encoding="utf-8")
            if redo or not out_vi.exists() or not (OUT / "vision-boxes" / f"{p:03d}.tsv").exists():
                if exe is None:
                    exe = Path(tmp) / "vision_ocr"
                    subprocess.run(["swiftc", "-O", str(HELPER_SRC), "-o", str(exe)], check=True)
                img = Path(tmp) / "page.jp2"
                img.write_bytes(images.read(jp2[p]))
                out = subprocess.run([str(exe), str(img)], capture_output=True, text=True, check=True).stdout
                if "FAILED" in out.splitlines()[0]:     # a JPEG 2000 variant macOS can't decode: convert it first
                    png = Path(tmp) / "page.png"
                    subprocess.run(["opj_decompress", "-i", str(img), "-o", str(png)], capture_output=True, check=True)
                    out = subprocess.run([str(exe), str(png)], capture_output=True, text=True, check=True).stdout
                    if "FAILED" in out.splitlines()[0]:
                        sys.exit(f"Vision could not read PDF page {p}")
                boxed = out.splitlines()[1:]                     # drop the "== file" line
                (OUT / "vision-boxes" / f"{p:03d}.tsv").write_text("\n".join(boxed) + "\n", encoding="utf-8")
                out_vi.write_text("\n".join(l.split("\t", 1)[-1] for l in boxed) + "\n", encoding="utf-8")
            if n % 25 == 0 or n == len(pages):
                print(f"{n}/{len(pages)} pages", flush=True)


if __name__ == "__main__":
    main()
