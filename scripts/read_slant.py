#!/usr/bin/env python3
"""Measure how much each word on the scan leans, to find the italics the readings lose.

    python3 scripts/read_slant.py            # every page of the text
    python3 scripts/read_slant.py 120 140    # some pages

The word boxes are the Archive's hOCR of the scan. Each word is un-sheared by italic angles: italic letters lean about
12°, so un-shearing makes their strokes stand straighter and the column profile of the ink sharper. The score is the
best sharpness un-sheared over the sharpness as printed: about 0.9 for upright type, over 1.1 for italic. (The method
of the Mysticism edition's read_slant.py, with the hOCR's boxes in place of a second Vision pass.)

Writes proofreading/readings/slant/NNN.tsv: one row per word, "score x0 y0 x1 y1 word". find_italics.py uses them.
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import crops  # noqa: E402
import reconcile  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "proofreading" / "readings" / "slant"
SHEARS = (0.15, 0.2, 0.25, 0.3)
FIRST, LAST = 7, 354


def column_sharpness(img):
    cols = list(img.resize((img.width, 1), Image.BOX).getdata())
    s = sum(cols)
    return sum(v * v for v in cols) / (s * s) * len(cols) if s else 0


def slant_score(page, box):
    x0, y0, x1, y1 = box
    word = page.crop((x0 - 4, y0, x1 + 4, y1)).point(lambda v: 255 if v < 128 else 0)
    w, h = word.size
    if h < 10 or w < 10:
        return None
    base = Image.new("L", (w + 2 * h, h), 0)
    base.paste(word, (h, 0))
    upright = column_sharpness(base)
    if not upright:
        return None
    leaning = max(column_sharpness(base.transform(base.size, Image.AFFINE, (1, -a, a * h / 2, 0, 1, 0),
                                                  resample=Image.NEAREST)) for a in SHEARS)
    return leaning / upright


def one(pdf):
    page = crops.page_image(pdf)
    rows = []
    for (x0, y0, x1, y1), w in [w for _, ws in reconcile.base_words()[pdf][2] for w in ws]:
        sc = slant_score(page, (x0, y0, x1, y1))
        rows.append(f"{sc:.3f}" if sc else "-")
        rows[-1] += f"\t{x0}\t{y0}\t{x1}\t{y1}\t{w}"
    (OUT / f"{pdf:03d}.tsv").write_text("\n".join(rows) + "\n", encoding="utf-8")
    return pdf, len(rows)


def main():
    args = [int(a) for a in sys.argv[1:]]
    first, last = (args + [FIRST, LAST])[:2] if len(args) != 1 else (args[0], args[0])
    OUT.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor() as ex:
        for pdf, n in ex.map(one, range(first, last + 1)):
            print(f"PDF {pdf}: {n} words", flush=True)


if __name__ == "__main__":
    main()
