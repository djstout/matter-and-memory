#!/usr/bin/env python3
"""Find and read the marginal notes: Apple Vision on the left strip of every page.

    python3 scripts/read_notes.py            # writes proofreading/readings/notes.tsv

Cut off at the place where the text beside a note starts, the strip holds the beginnings of the lines of text and the
notes' lines whole. The two are told apart by their spacing: the notes are set in small type, solid, a line of them
about half a line of text below the last (the footnotes, also small, are spaced wider). A run of two lines or more so
set is a note. A note of one line ("Recognition.") is found by the text beside it, which starts late
(margins.regions); its words are the small line in the strip there. Each note is checked on the scan
(proofreading/margin-notes.md), and a place found wrongly is set in settled.NOTE_PLACES.

notes.tsv: pdf, note number on the page, top and foot of the note, where the text beside it starts, the column's left
edge (fractions of the page), the note's lines joined by " / ".
"""
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import crops  # noqa: E402
import margins  # noqa: E402
import reconcile  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
HELPER = ROOT / "scripts" / "tools" / "vision_ocr.swift"
OUT = ROOT / "proofreading" / "readings" / "notes.tsv"
STRIPS = ROOT / "build" / "strips"          # the strips as read, kept so a second run need not cut them again
STRIP = 0.187        # the strip's right edge, as a share of the column's width: short of the text beside a note
SOLID = 0.65         # a note's lines follow each other closer than this share of the text's line pitch


def column(pdf):
    """(left, width, line pitch, body line height, top, foot) of the page's column, from Vision's lines."""
    rows = [b for b, _ in reconcile.vision_rows(pdf)]
    widest = max(b[2] - b[0] for b in rows)
    full = [b for b in rows if b[2] - b[0] >= 0.8 * widest]
    left = statistics.median(b[0] for b in full)
    width = statistics.median(b[2] for b in full) - left
    tops = sorted(b[1] for b in full)
    steps = [y - x for x, y in zip(tops, tops[1:]) if y - x > 0.005]
    line = statistics.median(steps) if steps else 0.024                   # a page of a line or two
    height = statistics.median(b[3] - b[1] for b in full)
    return left, width, line, height, min(tops), max(b[3] for b in full)


def notes_of(rows, left, width, line, height, bands):
    """The notes in a strip's lines [(y0, y1, x0, text)], page fractions: [(y0, y1, [text])]."""
    rows = sorted(r for r in rows if r[2] < left + 0.03 * width)              # lines that start at the column's edge
    found, run = [], []
    for r in rows:
        if run and r[0] - run[-1][0] < SOLID * line and r[1] - r[0] < 0.8 * height:
            run.append(r)
            continue
        if len(run) >= 2:
            found.append(run)
        run = [r] if r[1] - r[0] < 0.8 * height else []
    if len(run) >= 2:
        found.append(run)
    notes = [(run[0][0], run[-1][1], [r[3] for r in run]) for run in found]
    for y0, y1, _ in bands:                                                    # a note of one line
        if not any(a <= y1 and y0 <= b for a, b, _ in notes):
            small = [r for r in rows if y0 <= (r[0] + r[1]) / 2 <= y1 and r[1] - r[0] < 0.8 * height]
            if small:
                notes.append((small[0][0], small[-1][1], [r[3] for r in small]))
    return sorted(notes)


def main():
    pages = [p for p in reconcile.PAGES if p < 355]              # the index (pdf 355-361) is in two columns
    rows = {p: [] for p in pages}
    geo = {}
    STRIPS.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        exe = Path(tmp) / "vision_ocr"
        subprocess.run(["swiftc", "-O", str(HELPER), "-o", str(exe)], check=True)
        files = []
        for pdf in pages:
            left, width, line, height, top, foot = geo[pdf] = column(pdf)
            box = (round(left - 0.015, 4), round(top - 0.01, 4), round(left + STRIP * width, 4), round(foot + 0.01, 4))
            f = STRIPS / f"{pdf:03d} {' '.join(map(str, box))}.png"
            if not f.exists():
                im = crops.page_image(pdf)
                W, H = im.size
                c = im.crop((int(box[0] * W), int(box[1] * H), int(box[2] * W), int(box[3] * H)))
                c.resize((c.width * 2, c.height * 2)).save(f)      # small type reads better enlarged
            files.append(str(f))
            geo[pdf] += (box,)
        out = subprocess.run([str(exe), *files], capture_output=True, text=True, check=True).stdout
    pdf = None
    for l in out.splitlines():
        if l.startswith("== "):
            pdf = int(Path(l[3:].split(" FAILED")[0]).stem.split()[0])
            continue
        b, text = l.split("\t", 1)
        x0, y0, x1, y1 = map(float, b.split())
        box = geo[pdf][6]
        rows[pdf].append((box[1] + y0 * (box[3] - box[1]), box[1] + y1 * (box[3] - box[1]),
                          box[0] + x0 * (box[2] - box[0]), text.strip()))
    lines = ["pdf\tn\ty0\ty1\tx\tleft\ttext"]
    for pdf in pages:
        left, width, line, height = geo[pdf][:4]
        bands = [(y0, y1, x) for y0, y1, x, _ in margins.regions([b for b, _ in reconcile.vision_rows(pdf)])]
        for n, (y0, y1, text) in enumerate(notes_of(rows[pdf], left, width, line, height, bands), 1):
            beside = [x for a, b, x in bands if a <= y1 + line and y0 - line <= b]
            x = statistics.median(beside) if beside else left + margins.CUT * width
            lines.append(f"{pdf}\t{n}\t{y0:.4f}\t{y1:.4f}\t{x:.4f}\t{left:.4f}\t{' / '.join(text)}")
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{len(lines) - 1} notes on {len({l.split(chr(9))[0] for l in lines[1:]})} pages")


if __name__ == "__main__":
    main()
