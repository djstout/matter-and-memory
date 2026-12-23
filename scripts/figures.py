#!/usr/bin/env python3
"""Cut the five figures from the scan: artwork/figure-N.jpg, each without its printed caption (the edition sets its
own), the paper whitened and the lines darkened, as baseline RGB JPEG (Kindle readers want baseline).

    python3 scripts/figures.py
"""
import sys
from pathlib import Path

from PIL import Image, ImageOps

sys.path.insert(0, str(Path(__file__).resolve().parent))
import crops  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
# figure -> (PDF page, box in the scan's pixels), each checked on the page
BOXES = {1: (150, (370, 850, 1195, 2270)), 2: (192, (330, 2000, 1390, 2640)), 3: (206, (290, 1030, 1275, 1540)),
         4: (219, (1390, 770, 2130, 1390)), 5: (233, (1090, 2170, 2070, 3290))}


def main():
    for n, (pdf, box) in BOXES.items():
        im = crops.page_image(pdf).convert("L").crop(box)
        im = ImageOps.autocontrast(im, cutoff=(2, 8))
        im = im.point(lambda v: 255 if v > 200 else int(v * 0.85))
        out = ROOT / "artwork" / f"figure-{n}.jpg"
        im.convert("RGB").save(out, "JPEG", quality=90, progressive=False, optimize=True)
        print(out.relative_to(ROOT), im.size)


if __name__ == "__main__":
    main()
