"""Lay out the settled text: headings, paragraphs, small type, verse and each page's notes.

Every line of proofreading/reconciled.md (with the corrections of scripts/proofreading.py, via scripts/text.py) has the
box and type size of the printed line it came from (proofreading/geometry.tsv, written by scripts/reconcile.py).

The book sets its body at a line pitch of about 62 pixels, its quotations, verse and notes in a smaller type at about
50–55. The readings' type size is noisy (a body line can read anywhere from 43 to 52), so the pitch decides, with the
size only to break ties. So, page by page:

  headings    from STRUCTURE (below): every heading, subtitle, epigraph and signature, each checked on the scan
  notes       the run of small type at the foot of the page, from the first of its lines that begins with a figure
  small       small type within the text: a quotation, or verse (a run whose lines are set in and mostly stop short)
  paragraphs  begin where a line is set in from the left edge (fitted per page: the scan is skewed), or after a line
              that ends a sentence well short of the right edge
  marks       the printer's gathering marks at the foot of a page (B, C2…) are dropped

Some passages the readings could not follow (the numbered verses of the Gita, the list of essays in Appendix XII) are
set by hand from the scan in proofreading/hand.md and stand in for those lines.

Lines are joined into paragraphs; a word broken at a line end is joined, keeping the hyphen only if the book never
prints the word unbroken. A paragraph that runs on from the page before starts with "+ ".

Output: proofreading/text.md (one block to a line, `<!-- Page N -->` between pages):

  # Foreword by the Author                    a piece of the front matter
  ## Chapter I: The Rational and …            a chapter (## Appendix I: … an appendix)
  {subtitle} Creature-Feeling                 the line set under a chapter's title
  {epigraph} text                             an epigraph, one line to a block
  ### 1. The Element of Awefulness            a section heading within a chapter
  text…                                       a paragraph ("+ text…" continues the paragraph before)
  > text…                                     a quotation in small type ("> + " continues one)
  | line                                      a line of verse (consecutive lines are one stanza)
  {verse 7} text                              a numbered verse of the Gita, set with a hanging figure
  {break}                                     a section break (* * *)
  {signature} J. W. H.                        a signature or date line, set to the right
  [n] text…                                   a note at the foot of the page, n its mark as read
  [+] text…                                   the end of a note carried on from the page before
"""
import csv
import re
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import text  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
GEOMETRY = ROOT / "proofreading" / "geometry.tsv"
HAND = ROOT / "proofreading" / "hand.md"
OUT = ROOT / "proofreading" / "text.md"



def measure(p):
    """The page's body pitch (about 99 pixels, the same throughout), and from it: the pitch at or below which a line is
    in the smaller type (the notes and quotations, about 79); the pitch up to which it is if the reading's size is
    small too, and that size; the space above the notes (wider than any pitch within the text); and the space above
    small type at the foot of a page that marks it as notes even with no figure."""
    pitch, size = 99, 76
    return {"small": pitch - 10, "tie": pitch - 7, "tie_size": size, "note_gap": pitch + 14, "continued_gap": pitch + 60}

VERSE_INDENT = 10 ** 6  # the book has no verse: a line set far in is cut in beside a marginal note or a figure
CUT_IN = 140           # pixels in from the fitted left edge: a line cut in beside a note or figure
SHORT = 240            # pixels short of the right edge: a paragraph's last line
INDENT = 45            # pixels in from the fitted left edge: a paragraph's first line (the indent is about 85)
FIRST, LAST = 7, 354   # the Translators' Note to the last page of the Summary and Conclusion
SKIP = {8, 20, 21, 22}  # the Archive's blank leaf, a blank page, the Contents (set from the headings)

# The book's structure, each line checked on the scan: (PDF page, first line, how many lines, what they become).
# A heading the readings lost (it was taken for a running head) is put in with a count of 0.
STRUCTURE = [
    (7, 0, 0, ["# Translators’ Note"]),
    (7, 18, 2, ["{signature} N. M. P.", "{signature} W. S. P."]),
    (9, 0, 0, ["# Introduction"]),
    (19, 8, 3, ["{signature} H. BERGSON.", "{signature} Paris, October, 1910."]),
    (23, 0, 4, ["## Chapter I: Of the Selection of Images for Conscious Presentation. What our Body Means and Does"]),
    (108, 0, 3, ["## Chapter II: Of the Recognition of Images. Memory and the Brain"]),
    (192, 0, 3, ["## Chapter III: Of the Survival of Images. Memory and Mind"]),
    (255, 0, 3, ["## Chapter IV: The Delimiting and Fixing of Images. Perception and Matter. Soul and Body"]),
    (321, 0, 0, ["## Summary and Conclusion"]),
]
# The figures, each cut into the text: PDF page -> its number. Set after the paragraph in which it stands; its printed
# caption, where the readings have it, is left out (DROP).
FIGURES = {150: 1, 192: 2, 206: 3, 219: 4, 233: 5}
DROP = {(192, 16)}
HAND_LINES = {}
# Pages whose notes the space above them does not show: PDF page -> the line the notes begin at. Checked on the scan.
NOTES_AT = {133: 24, 144: 29, 174: 28, 178: 24, 223: 28, 252: 30, 275: 9}
VERSE_AT = {}
# Lines that carry on their paragraph though the line above seems to end one, and lines that begin one though their
# indent reads too small: (PDF page, start of the line). Each checked on the scan.
CARRY_ON = [(206, "Whence comes")]
NEW_PARAGRAPH = [(29, "A few cuts")]
GATHERING_MARK = re.compile(r"[A-Z]{1,2}\s?2?|[A-Z]\s?\d?")
MARK = r"(?:[*°®•†‡§¶]|\d{1,2})"
NOTE_START = re.compile(rf"^{MARK}(?:\s+(?=\S)|(?=[A-Z“‘(]))")
# The marginal notes (proofreading/margin-notes.md, checked on the scan), each set at the line it begins beside
MARGIN = ROOT / "proofreading" / "margin-notes.md"
NOTE_OPEN, NOTE_CLOSE = "⟦", "⟧"


def margin_notes():
    """{PDF page: [(top of the note in pixels, text)]}: the checked texts, placed by the found places."""
    sys.path.insert(0, str(ROOT / "scripts"))
    import reconcile
    texts = {}
    for line in MARGIN.read_text(encoding="utf-8").splitlines():
        m = re.match(r"\| (\d+) \| \d+ \| (.+) \|$", line)
        if m:
            texts.setdefault(int(m.group(1)), []).append(m.group(2))
    out = {}
    for p, ts in texts.items():
        places = sorted(reconcile.note_regions(p))
        tops = [y0 for y0, *_ in sorted(reconcile.found_notes().get(p, []))]
        if len(tops) != len(ts) or p in reconcile.NOTE_PLACES:              # a note whose place was set by hand: its region, or each in turn
            tops = [r[0] for r in places][:len(ts)]
            if len(tops) < len(ts):
                raise SystemExit(f"PDF {p}: {len(ts)} notes, {len(tops)} places")
        H = reconcile.base_words()[p][1]
        out[p] = [(y * H, t) for y, t in zip(tops, ts)]
    return out


def geometry():
    g = {}
    with GEOMETRY.open(encoding="utf-8") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            g[int(r["pdf"]), int(r["line"])] = (int(r["x0"]), int(r["y0"]), int(r["x1"]), int(r["y1"]), float(r["size"]))
    return g


def hand_pages():
    """{PDF page: [blocks]} from proofreading/hand.md (lines beginning with % are comments)."""
    if not HAND.exists():
        return {}
    out, cur = {}, None
    for line in HAND.read_text(encoding="utf-8").splitlines():
        m = re.fullmatch(r"<!-- Page (\d+) -->", line.strip())
        if m:
            cur = out.setdefault(int(m.group(1)), [])
        elif line.strip() and cur is not None and not line.startswith("%"):
            cur.append(line)
    return out


def left_edge(rows):
    """The left edge of the text as a line x = a + b*y, fitted to the lines that are not set in."""
    pts = [(y, x) for x, y in rows]
    for _ in range(3):
        if len(pts) < 3:
            break
        ys, xs = zip(*pts)
        my, mx = statistics.mean(ys), statistics.mean(xs)
        vy = sum((y - my) ** 2 for y in ys) or 1
        b = sum((y - my) * (x - mx) for y, x in pts) / vy
        a = mx - b * my
        res = [x - (a + b * y) for y, x in pts]
        keep = [(y, x) for (y, x), r in zip(pts, res) if r < 20]
        if len(keep) == len(pts):
            break
        pts = keep
    ys, xs = zip(*pts) if pts else ((0,), (0,))
    my, mx = statistics.mean(ys), statistics.mean(xs)
    vy = sum((y - my) ** 2 for y in ys) or 1
    b = sum((y - my) * (x - mx) for y, x in pts) / vy
    return lambda y: mx + b * (y - my)


def gaps(rows):
    """For each row, the pitch to the row before and after (None where a row has no box or the boxes are merged).
    A run of merged boxes takes the pitch above and below the run."""
    ys = [x[1] if x else None for _, _, x in rows]
    before = [ys[j] - ys[j - 1] if j and ys[j] is not None and ys[j - 1] is not None and ys[j] > ys[j - 1] else None
              for j in range(len(ys))]
    return before, before[1:] + [None]


def small_flags(rows, m, skip=()):
    """For each row, whether it is set in the smaller type. A line in the smaller type stands closer to its neighbour
    (about 53 pixels against 62); but a short line's box often starts lower than the type (no capital or ascender),
    so one close pitch proves nothing: it takes a run of three such lines, or two that also read small."""
    before, after = gaps(rows)
    cand = [j not in skip and (any(d is not None and d <= m['small'] for d in (b, a))
                               or (b is None and a is None and x is not None and x[4] < m['tie_size']))   # merged boxes
            for j, ((_, _, x), b, a) in enumerate(zip(rows, before, after))]
    flags = [False] * len(rows)
    j = 0
    while j < len(rows):
        if not cand[j]:
            j += 1
            continue
        k = j + 1
        while k < len(rows) and cand[k] and (before[k] is None or before[k] < m['note_gap']):   # a space ends a run
            k += 1
        sizes = [rows[i][2][4] for i in range(j, k) if rows[i][2]]
        inner = [before[i] for i in range(j + 1, k) if before[i] is not None]
        close = not inner or sum(inner) / len(inner) <= m['small']     # pitches that only alternate are noise
        quoted = rows[j][1][:1] in "‘“" and j > 0 and rows[j - 1][1].rstrip().endswith(":")    # an introduced quotation
        if close and (k - j >= 3 or (k - j == 2 and (quoted or all(s < m['tie_size'] for s in sizes)))):
            for i in range(j, k):
                flags[i] = True
        j = k
    return flags


def classify(p, lines, g, taken):
    """{line: (kind, text, geometry, indent, ends)} for a page's lines not in `taken` (headings and hand-set lines,
    laid out elsewhere); kinds: body, small, verse, note. The gathering mark at the page's foot is left out."""
    rows = [(i, l, g.get((p, i))) for i, l in enumerate(lines) if i not in taken and l.strip()]
    while rows and (GATHERING_MARK.fullmatch(rows[-1][1].strip()) or len(rows[-1][1].strip()) <= 4):
        rows.pop()
    m = measure(p)
    boxed = [r[2] for r in rows if r[2]]
    widest = max((x[2] - x[0] for x in boxed), default=0)
    edge = left_edge([(x[0], x[1]) for x in boxed if x[2] - x[0] >= 0.85 * widest] or [(x[0], x[1]) for x in boxed])
    # verse (and lines set like it: a centred attribution): set in well beyond a paragraph's indent
    verse = {j for j, (i, _, x) in enumerate(rows) if x and x[0] - edge(x[1]) > VERSE_INDENT
             or p in VERSE_AT and VERSE_AT[p][0] <= i <= VERSE_AT[p][1]}
    flags = small_flags(rows, m, verse)
    body = [(x[0], x[1]) for j, ((i, l, x), s) in enumerate(zip(rows, flags)) if x and not s and j not in verse]
    edge = left_edge(body or [(r[2][0], r[2][1]) for r in rows if r[2]])
    widths = sorted(x[2] for j, ((i, l, x), s) in enumerate(zip(rows, flags)) if x and not s and j not in verse)
    right = widths[len(widths) * 3 // 4] if widths else max((r[2][2] for r in rows if r[2]), default=0)
    # the notes: the foot of the page below a space (wider than any pitch within the text), every line of it in the
    # smaller type and at least one beginning a note; lines above its first figure carry on a note from the page before
    before, _ = gaps(rows)
    smallish = [f or j in verse or (x is not None and x[4] < m['tie_size']) or NOTE_START.match(l) is not None
                for j, (f, (_, l, x)) in enumerate(zip(flags, rows))]
    notes_from = len(rows)
    for j in range(len(rows) - 1, -1, -1):
        if not smallish[j]:
            break
        if NOTE_START.match(rows[j][1]) and (before[j] is None or before[j] >= m['note_gap']):
            notes_from = j
        elif before[j] is not None and before[j] >= m['continued_gap'] and (flags[j] or j in verse) and j and \
                rows[j - 1][0] == rows[j][0] - 1 and not rows[j - 1][1].rstrip().endswith(":") and \
                any(NOTE_START.match(rows[k][1]) for k in range(j + 1, len(rows))):     # (after a colon: a quotation)
            notes_from = j
    if p in NOTES_AT:
        notes_from = next(j for j, r in enumerate(rows) if r[0] == NOTES_AT[p])
    for j in range(notes_from, len(rows)):
        flags[j] = True
    out, prev_line, prev_short = {}, "", False
    raw = [(x[0] - edge(x[1])) if x else 0 for _, _, x in rows]
    for j, (i, l, x) in enumerate(rows):
        kind = "note" if j >= notes_from else "verse" if j in verse else "small" if flags[j] else "body"
        ind = raw[j]
        if ind > CUT_IN:        # cut in: measured from the other lines cut in beside the same note or figure
            near = [raw[k] for k in range(max(0, j - 4), min(len(rows), j + 5)) if k != j and raw[k] > CUT_IN]
            ind = ind - min(near) if near and ind - min(near) > 0 else 0
        # a line cut short by a figure at its right is not a paragraph's last line unless the next line runs full
        nxt = rows[j + 1][2] if j + 1 < len(rows) else None
        short = bool(x) and right - x[2] > SHORT and not (nxt and right - nxt[2] > SHORT and j + 1 < notes_from)
        ends = short and re.search(r"[.?!:’”)\]]\W*$", l) is not None
        # a line set in after a full line that breaks off mid-sentence is not a new paragraph
        if kind != "note" and prev_line and not prev_short and re.search(r"[A-Za-zà-ž,;-]$", prev_line):
            ind = 0
        prev_line, prev_short = l, short
        out[i] = (kind, l, x, ind, ends)
    return out


def unbroken_words(pages):
    """The words the book prints whole, and the compounds it prints with a hyphen within a line."""
    whole = {w.lower() for x in pages.values() for w in re.findall(r"(?<![-\w’])[A-Za-zÀ-žāēīōū]+(?![-\w’])", x)}
    compounds = {c.lower() for x in pages.values() for c in re.findall(r"[A-Za-zÀ-žāēīōū]+-[A-Za-zÀ-žāēīōū]+", x)}
    return whole, compounds


_DICT = None
SUFFIXES = ("s", "es", "ed", "d", "ing", "ly", "al", "ally", "ness", "ity", "ities", "ism", "ist", "ists", "ion", "ions",
            "ive", "ively", "ies", "ied", "er", "ers", "ment", "ments", "ical", "ically", "ize", "izes", "ized", "ization",
            "able", "ability", "ibility", "ous", "ously")


LOOKUPS = ROOT / "proofreading" / "dictionary.tsv"   # every answer the word list gave, so a build needs no word list
_SEEN = None


def in_dictionary(w):
    """The system's word list, with the common endings. Each answer is kept in proofreading/dictionary.tsv, which
    is all a machine without the word list (the CI) has to go on."""
    global _DICT, _SEEN
    w = w.lower()
    if _SEEN is None:
        _SEEN = {}
        if LOOKUPS.exists():
            for line in LOOKUPS.read_text(encoding="utf-8").splitlines()[1:]:
                k, v = line.split("\t")
                _SEEN[k] = v == "yes"
    if w in _SEEN:
        return _SEEN[w]
    words = Path("/usr/share/dict/words")
    if not words.exists():
        sys.exit(f"{w!r} is not in {LOOKUPS.name}, and there is no word list here: run the scripts on macOS and "
                 "commit what they write")
    if _DICT is None:
        _DICT = {x.strip().lower() for x in open(words, encoding="utf-8")}
    found = False
    for v in {w, w.replace("our", "or"), w.replace("ll", "l")}:      # British spellings
        if v in _DICT or any(v.endswith(x) and (v[:-len(x)] in _DICT or v[:-len(x)] + "e" in _DICT
                                                or v[:-len(x)] + "y" in _DICT) for x in SUFFIXES):
            found = True
            break
    _SEEN[w] = found
    LOOKUPS.write_text("word\tin the word list\n" + "".join(f"{k}\t{'yes' if v else 'no'}\n" for k, v in sorted(_SEEN.items())),
                       encoding="utf-8")
    return found


NOTE_LINE = "\u2028"    # a line break within a note (notes are one line each): before each line of verse in a note
                        # ("| " then the line) and before the prose that follows it


# Words broken at a line end that the dictionary does not know (Latin, German, names), checked on the scan: JOIN
# are one word, KEEP are hyphenated. proofreading/hyphens.md lists every hyphen kept at a line end.
JOIN = {"aufmerk-samkeit", "aus-drucksbewegungen", "bewegungs-antriebe", "méta-physique", "untersu-chung",
        "psy-chische"}     # German and French words broken at a line end, joined
KEEP = set()
KEPT = []
HYPHENS = ROOT / "proofreading" / "hyphens.md"


def join_lines(a, b, words):
    """Join a printed line to the next; a word broken at the line end loses its hyphen unless the book prints it
    with one within a line, or neither the book nor the dictionary has it whole."""
    if not a:
        return b
    if a.endswith("-") and not a.endswith("--"):
        whole, compounds = words
        m1 = re.search(r"([A-Za-zÀ-žāēīōū]+)-$", a)
        m2 = re.match(r"([A-Za-zÀ-žāēīōū]+)", b)
        if m1 and m2:
            w1, w2 = m1.group(1).lower(), m2.group(1).lower()
            if f"{w1}-{w2}" in JOIN or f"{w1}-{w2}" not in compounds and f"{w1}-{w2}" not in KEEP and \
                    (w1 + w2 in whole or in_dictionary(w1 + w2)):
                return a[:-1] + b
            KEPT.append(f"{m1.group(1)}-{m2.group(1)}")
        return a + b
    if a.endswith("—"):
        return a + b
    return a + " " + b


def split_notes(t):
    """Short notes are set two or three to a line ("2 Suso, … pp. 289 ff. 3 Ibid., p. 291."): split a note where the
    next figure in order follows the end of a sentence."""
    m = re.match(r"\[(\d+)\] ", t)
    if not m:
        return [t]
    n, out = int(m.group(1)), []
    while True:
        nxt = re.search(rf"(?<=[.)’”])\s+{n + 1} (?=[A-Z‘“(])", t)
        if not nxt:
            return out + [t]
        out.append(t[:nxt.start()])
        n += 1
        t = f"[{n}] " + t[nxt.end():]


def main():
    pages = text.load()
    g = geometry()
    words = unbroken_words(pages)
    hand = hand_pages()
    structure = {}
    for p, first, n, blocks in STRUCTURE:
        structure.setdefault(p, []).append((first, n, blocks))
    notes = margin_notes()
    figure_waiting = []
    out = []
    cur = None      # the open block: [kind, text]
    ended = False   # the last body line ended a paragraph short of the right edge

    def flush():
        nonlocal cur
        if cur:
            k, t = cur
            if k == "note":
                out.extend(split_notes(t))
            else:
                out.append({"body": "", "small": "> ", "cont": "+ ", "smallcont": "> + "}[k] + t)
        cur = None

    for p in range(FIRST, LAST + 1):
        if p in SKIP or p not in pages:
            continue
        out.append(f"\n<!-- Page {p} -->\n")
        lines = pages[p].splitlines()
        taken, at = set(), {}
        for first, n, blocks in structure.get(p, []):
            taken.update(range(first, first + n))
            at[first] = blocks
        taken.update(i for q, i in DROP if q == p)
        # each marginal note at the first line of text whose foot is below the note's top
        beside = {}
        for top, t in notes.get(p, []):
            i = next((i for i in range(len(lines)) if i not in taken and (p, i) in g and g[p, i][3] > top + 10),
                     len(lines) - 1)
            beside.setdefault(i, []).append(t)
        if p in FIGURES:
            figure_waiting.append(FIGURES[p])
        if p in HAND_LINES:
            a, b = HAND_LINES[p]
            b = len(lines) if b is None else b
            taken.update(range(a, b))
            at[a] = ["{hand}"]
        rows = classify(p, lines, g, taken)
        first_on_page = True
        for i in range(len(lines)):          # in printed order, so a heading falls where it stood
            if i in at:
                flush()
                ended = False
                for b in at[i]:
                    out.extend(hand.get(p, []) if b == "{hand}" else [b])
                first_on_page = False
                chapter_opens = any(b.startswith("#") for b in at[i])
            else:
                chapter_opens = False
            if i not in rows:
                continue
            kind, l, x, ind, ends = rows[i]
            if chapter_opens or (i == 0 and p in (7, 321)):     # the first word in small capitals: THIS, WE, ONE
                l = re.sub(r"^((?:[IVX]+\. )?)([A-Z])([A-Z]+)\b", lambda m: m[1] + m[2] + m[3].lower(), l)
            if i in beside:
                mark = "".join(f"{NOTE_OPEN}{t}{NOTE_CLOSE}" for t in beside[i])
                if cur and cur[1].endswith("-") and " " in l:   # a word broken at the line end stays whole
                    w, rest = l.split(" ", 1)
                    l = f"{w} {mark}{rest}"
                else:
                    l = mark + l
            if re.fullmatch(r"[*\s]+", l):
                flush()
                out.append("{break}")
                continue
            if kind == "note":
                if NOTE_START.match(l) and (ind > 20 or not (cur and cur[0] == "note")):
                    flush()
                    m = NOTE_START.match(l)
                    cur = ["note", f"[{m.group(0).strip()}] {l[m.end():]}"]
                elif cur and cur[0] == "note" and ind > VERSE_INDENT:
                    # verse in a note: each line after a line separator and a bar, as "| " in the text
                    cur[1] = cur[1].rstrip() + NOTE_LINE + "| " + l.strip()
                elif cur and cur[0] == "note" and cur[1].rsplit(NOTE_LINE, 1)[-1].startswith("| "):
                    cur[1] = cur[1].rstrip() + NOTE_LINE + l.strip()        # the prose again after the verse
                elif cur and cur[0] == "note":
                    cur[1] = join_lines(cur[1], l, words)
                else:
                    flush()
                    cur = ["note", "[+] " + l]
                continue
            if kind == "verse":
                flush()
                if re.match(r"[a-z]", l) and out and out[-1].startswith("| "):      # a turnover
                    out[-1] += " " + l.strip()
                else:
                    out.append("| " + l.strip())
                first_on_page = False
                continue
            # a line beginning in lower case carries on its paragraph, whatever its box says
            bare = re.sub(rf"{NOTE_OPEN}[^{NOTE_CLOSE}]*{NOTE_CLOSE}", "", l)      # the line without its notes
            starts = (ind > INDENT or ended or any(p == q and bare.startswith(w) for q, w in NEW_PARAGRAPH)) and \
                not re.match(r"[a-z]", bare) and not any(p == q and bare.startswith(w) for q, w in CARRY_ON)
            ended = ends
            block = "small" if kind == "small" else "body"
            if cur and cur[0] != "note" and re.match(r"[a-z]", bare):  # a lower-case line carries on the open block
                block = "small" if cur[0] in ("small", "smallcont") else "body"
            if cur and cur[0] in ("body", "cont") and block == "body" and not starts:
                cur[1] = join_lines(cur[1], l, words)
            elif cur and cur[0] in ("small", "smallcont") and block == "small" and not starts:
                cur[1] = join_lines(cur[1], l, words)
            else:
                prev = next((o for o in reversed(out) if o.strip() and "<!--" not in o and not re.match(r"\[\S+\] ", o)), "")
                cont = first_on_page and not starts and prev and not prev.startswith(("#", "{", "|"))
                flush()
                if figure_waiting and not cont:             # a figure, after the paragraph in which it stands
                    out.extend(f"{{figure {n}}}" for n in figure_waiting)
                    figure_waiting.clear()
                if block == "body":
                    cur = ["cont" if cont else "body", l]
                else:
                    cur = ["smallcont" if cont else "small", l]
            first_on_page = False
        flush()
    flush()
    OUT.write_text("\n".join(out).lstrip() + "\n", encoding="utf-8")
    HYPHENS.write_text("# Hyphens kept at a line end\n\nBy scripts/layout.py: check each on the scan; a word to join goes in "
                       "JOIN.\n\n" + "".join(f"- {w}\n" for w in sorted(set(KEPT))), encoding="utf-8")
    print(OUT.relative_to(ROOT), sum(1 for o in out if o and not o.startswith(("<!--", "\n"))), "blocks")


if __name__ == "__main__":
    main()
