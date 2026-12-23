#!/usr/bin/env python3
"""The marginal notes of *Matter and Memory*, set apart from the text.

The translators' marginal notes ("peculiar to the English edition") are cut into the type area: a few lines of small
bold type at the left of the column, on rectos and versos alike, with the lines of text beside them shortened to
start about a fifth of the way across. The OCR engines read them as lines of their own, or run their words into the
line of text beside them ("place and   by affections : it is my body"). Every reading is split here by the position
of its words, so the text can be compared without them and the notes read on their own.

    import margins
    body, notes = margins.split_hocr_page(lines)   # lines: [(size, [(bbox, word)])]
    body, notes = margins.split_boxes(rows)        # Vision: [((x0, y0, x1, y1), text)], fractions of the page
"""
import statistics

ZONE = 0.18          # a note lies within this share of the column's width from its left edge
INDENT = 0.14        # a line of text beside a note starts at least this far in
GAP = 0.03           # the gap between a note's words and the text beside them


def _column(lines):
    """(left, right, width, body size) of the column, from its full-width lines."""
    spans = [(ws[0][0][0], ws[-1][0][2], size) for size, ws in lines if ws]
    if not spans:
        return None
    widest = max(x1 - x0 for x0, x1, _ in spans)
    full = [(x0, x1, s) for x0, x1, s in spans if x1 - x0 >= 0.8 * widest]
    left = statistics.median(x0 for x0, _, _ in full)
    right = statistics.median(x1 for _, x1, _ in full)
    sizes = [s for _, _, s in full if s]
    return left, right, right - left, (statistics.median(sizes) if sizes else 0)


def _bands(starts, left, right, width, line):
    """Groups of lines that start late, beside a note: [(y0, y1, x where they start)]. starts: [(x0, x1, y0, y1)]."""
    late = sorted((y0, y1, x0) for x0, x1, y0, y1 in starts
                  if left + 0.16 * width < x0 < left + 0.235 * width and x1 > right - 0.12 * width)
    bands = []
    for y0, y1, x0 in late:
        if bands and y0 - bands[-1][1] < 3.5 * line:
            b = bands[-1]
            bands[-1] = (b[0], y1, b[2] + [x0])
        else:
            bands.append((y0, y1, [x0]))
    # a note stands beside two lines of text at least, and the lines it shortens all start at the same place
    return [(a - 0.1 * line, b + 0.1 * line, statistics.median(xs)) for a, b, xs in bands
            if len(xs) >= 2 and max(xs) - min(xs) < 0.045 * width]


def split_hocr_page(lines):
    """[(size, [(bbox, word)])] -> (body lines in the same form, note fragments [(y0, y1, [(bbox, word)])])."""
    col = _column(lines)
    if not col:
        return lines, []
    left, right, width, size = col
    tops = sorted(min(w[0][1] for w in ws) for s, ws in lines if ws and s == size)
    steps = [b - a for a, b in zip(tops, tops[1:]) if b - a > 0.02 * width]
    line = statistics.median(steps) if steps else width / 20       # the line pitch
    bands = _bands([(ws[0][0][0], ws[-1][0][2], min(w[0][1] for w in ws), max(w[0][3] for w in ws))
                    for _, ws in lines if ws], left, right, width, line)
    body, notes = [], []
    for s, ws in lines:
        if not ws:
            continue
        x0, x1 = ws[0][0][0], ws[-1][0][2]
        y0, y1 = min(w[0][1] for w in ws), max(w[0][3] for w in ws)
        band = next((b for b in bands if b[0] <= (y0 + y1) / 2 <= b[1]), None)
        if band and x1 < band[2] + 0.02 * width:
            notes.append((y0, y1, ws))                               # a line of the note on its own
            continue
        cut = None
        if band and x0 < left + 0.06 * width:
            for i in range(1, len(ws)):
                if abs(ws[i][0][0] - band[2]) < 0.015 * width:
                    cut = i
                    break
        if cut:
            notes.append((y0, y1, ws[:cut]))                         # a note's words run into the text
            body.append((s, ws[cut:]))
        else:
            body.append((s, ws))
    return body, notes


def split_boxes(rows):
    """Vision's lines, [((x0, y0, x1, y1), text)] -> (body rows, note rows)."""
    if not rows:
        return rows, []
    widest = max(b[2] - b[0] for b, _ in rows)
    full = [b for b, _ in rows if b[2] - b[0] >= 0.8 * widest]
    left = statistics.median(b[0] for b in full)
    right = statistics.median(b[2] for b in full)
    width = right - left
    tops = sorted(b[1] for b in full)
    steps = [y - x for x, y in zip(tops, tops[1:]) if y - x > 0.005]
    line = statistics.median(steps) if steps else 0.03
    bands = _bands([(b[0], b[2], b[1], b[3]) for b, _ in rows], left, right, width, line)
    body, notes = [], []
    for b, t in rows:
        band = next((x for x in bands if x[0] <= (b[1] + b[3]) / 2 <= x[1]), None)
        if band and b[2] < band[2] + 0.02 * width:
            notes.append((b, t))
        else:
            body.append((b, t))
    return body, notes


CUT = 0.19           # where the text beside a note starts, as a share of the column's width from its left edge


def regions(rows):
    """Where the notes of a page stand: [(y0, y1, x where the text beside them starts, column left)], from line boxes
    [(x0, y0, x1, y1)] as fractions of the page. Two signs, either enough: lines of text that start late, together,
    and lines of small type in the left of the column."""
    if not rows:
        return []
    widest = max(b[2] - b[0] for b in rows)
    full = [b for b in rows if b[2] - b[0] >= 0.8 * widest]
    left = statistics.median(b[0] for b in full)
    right = statistics.median(b[2] for b in full)
    width = right - left
    tops = sorted(b[1] for b in full)
    steps = [y - x for x, y in zip(tops, tops[1:]) if y - x > 0.005]
    line = statistics.median(steps) if steps else 0.03
    height = statistics.median(b[3] - b[1] for b in full)
    regs = [(y0, y1, x, left) for y0, y1, x in _bands([(b[0], b[2], b[1], b[3]) for b in rows], left, right,
                                                      width, line)]
    # a band is a note's only when there is small type beside it: a line of text that Vision split at a wide space
    # starts late too, but what stands left of it is in the body's size
    beside = [b for b in rows if b[0] < left + 0.04 * width and b[2] < left + (CUT + 0.02) * width]
    regs = [r for r in regs if any(r[0] <= (b[1] + b[3]) / 2 <= r[1] and b[3] - b[1] < 0.8 * height
                                   for b in beside)]
    first, last = min(b[1] for b in full), max(b[3] for b in full)    # not the running head, nor the signature
    small = sorted(b for b in rows if b[0] < left + 0.04 * width and b[2] < left + (CUT + 0.01) * width
                   and b[3] - b[1] < 0.75 * height and first - 0.5 * line < b[1] and b[3] < last + 0.5 * line)
    groups = []
    for b in small:
        if groups and b[1] - groups[-1][-1][3] < 4.5 * line:
            groups[-1].append(b)
        else:
            groups.append([b])
    for g in groups:
        y0, y1 = min(b[1] for b in g), max(b[3] for b in g)
        if len(g) < 2 and not any(a <= y1 + line and y0 - line <= c for a, c, _, _ in regs):
            continue                                   # one small line alone: a speck or a page number
        if any(a - line <= y1 and y0 <= c + line for a, c, _, _ in regs):
            regs = [(min(a, y0), max(c, y1), x, l) if a - line <= y1 and y0 <= c + line else (a, c, x, l)
                    for a, c, x, l in regs]
        else:
            regs.append((y0 - 0.1 * line, y1 + 0.1 * line, left + CUT * width, left))
    return sorted(regs)


def inside(box, regs, pad=0.004):
    """Whether a box (fractions) lies in a note's place: left of where the text beside it starts."""
    cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
    return any(y0 <= cy <= y1 and box[2] <= x + pad and cx < x for y0, y1, x, _ in regs)
