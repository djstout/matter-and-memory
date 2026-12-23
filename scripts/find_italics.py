#!/usr/bin/env python3
"""Find the book's italics from the slant of each word on the scan, and mark them in the text.

    python3 scripts/find_italics.py

read_slant.py scores every hOCR word on the scan by how much it leans. A word is italic when it scores HIGH, or LOW
next to an italic word; words the text has in capitals are not (small capitals lean a little). The hOCR's words are
aligned with the settled text of the page (scripts/text.py) so the flags fall on its words, and each run of italic
words becomes a phrase. The phrases are then found, in order, in the page as proofreading/text-notes.md has it, and set
between asterisks.

Writes proofreading/italics.md (| PDF | phrase | found | mark |): a proofreading list. Put `drop` in the last column
of a wrong row, or add a missed phrase with `keep`; a rerun remembers both. And writes proofreading/text-final.md, the
text with its italics: the source of the build.
"""
import re
import sys
import unicodedata
from difflib import SequenceMatcher
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import text as page_text  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SLANT = ROOT / "proofreading" / "readings" / "slant"
SOURCE = ROOT / "proofreading" / "text-notes.md"
LIST = ROOT / "proofreading" / "italics.md"
OUT = ROOT / "proofreading" / "text-final.md"

HIGH, LOW = 1.05, 1.0
LEANING = 1.25
LOW_CAPITAL = 0.93   # italic capitals (W, M, V) lean less: 0.94-1.01 beside italics, upright names 0.83-0.91
GREEK = re.compile(r"[α-ωΑ-Ωἀ-ῼ]")     # the Greek is upright: its letters lean as they are drawn
TOKEN = re.compile(r"[A-Za-zÀ-žĀ-ſḀ-ỿœæ0-9α-ωἀ-ῼ]+")


def norm(w):
    """For aligning the hOCR's words with the text's: lower case, without accents (ā, š, ū, ö)."""
    return "".join(c for c in unicodedata.normalize("NFKD", w.lower()) if not unicodedata.combining(c))


def slant(pdf):
    f = SLANT / f"{pdf:03d}.tsv"
    if not f.exists():
        return []
    out = []
    for row in f.read_text(encoding="utf-8").splitlines():
        sc, x0, y0, x1, y1, w = row.split("\t", 5)
        out.append((None if sc == "-" else float(sc), w))
    return out


def flags(words):
    """Italic flags on (score, token) pairs: high scorers, then fairly high neighbours."""
    n = len(words)
    # capitals are small capitals; "Cf" leans because the note's figure stands in its box; figures are never italic
    caps = [t.isupper() and len(t) > 1 or t == "Cf" or t.isdigit() or GREEK.search(t) is not None for _, t in words]
    # a short word in A or W (A, As, We, Awe) leans by its diagonal strokes, and so does a lone a or we: they seed a
    # phrase only when they lean far more
    f = [sc is not None and sc >= (LEANING if t[:1] in "AW" and len(t) <= 3 or t in ("a", "we") else HIGH) and not caps[i]
         for i, (sc, t) in enumerate(words)]
    changed = True
    while changed:
        changed = False
        for i in range(n):
            sc = words[i][0]
            low = LOW_CAPITAL if words[i][1][:1].isupper() else LOW
            if f[i] or sc is None or sc < low or caps[i]:
                continue
            if (i and f[i - 1]) or (i + 1 < n and f[i + 1]):
                f[i] = changed = True
    return f


def page_phrases(pdf, text):
    """The italic phrases of a page, in order, as runs of the settled text's tokens."""
    sw = []
    for sc, w in slant(pdf):
        for t in TOKEN.findall(w):
            sw.append((sc, t))
    if not sw:
        return []
    fl = flags(sw)
    # the settled text's tokens, with the words broken at line ends joined
    joined = re.sub(r"(\w)-\n(\w)", r"\1\2", text)
    toks = [(m.group(), m.start(), m.end()) for m in TOKEN.finditer(joined)]
    a = [norm(t) for _, t in sw]
    b = [norm(t) for t, _, _ in toks]
    # a hyphenated word is one token in the text but two in the hOCR: let either half carry the flag
    tf = [False] * len(toks)
    sm = SequenceMatcher(None, a, b, autojunk=False)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            for k in range(i2 - i1):
                tf[j1 + k] = fl[i1 + k]
        elif tag == "replace" and i2 - i1 == j2 - j1:       # misread words, one for one ("Hw" for "Hu")
            for k in range(i2 - i1):
                tf[j1 + k] = fl[i1 + k]
        elif tag == "replace":
            for j in range(j1, j2):
                tf[j] = any(fl[i1:i2]) and all(fl[i1:i2]) and len(b[j]) > 0 and any(
                    b[j].startswith(a[i]) or b[j].endswith(a[i]) for i in range(i1, i2))
    tf = [f and not GREEK.search(t) for f, (t, _, _) in zip(tf, toks)]
    phrases, run = [], []
    for (t, s, e), f in zip(toks, tf):
        if f and not (t.isupper() and len(t) > 1) and not re.fullmatch(r"[IVX]+\.?", t.strip()):   # V's strokes lean
            if run and re.search(r"[.;:!?—)(\"“”]|\n\n", joined[run[-1][2]:s]):   # an italic run stops at a sentence
                phrases.append(run)
                run = []
            run.append((t, s, e))
        elif run:
            phrases.append(run)
            run = []
    if run:
        phrases.append(run)
    # each phrase with the words beside it on the page, to place a short one (as, is, not) where the scan has it
    out = []
    for r in phrases:
        k0 = next(k for k, t in enumerate(toks) if t[1] == r[0][1])
        k1 = k0 + len(r) - 1
        out.append((re.sub(r"\s+", " ", joined[r[0][1]:r[-1][2]]),
                    toks[k0 - 1][0] if k0 else "", toks[k1 + 1][0] if k1 + 1 < len(toks) else ""))
    return out


def phrase_rx(phrase):
    # a word the hOCR reads whole may be hyphenated in the text (Table-Talk)
    parts = ["-?".join(re.escape(c) for c in p) if "-" not in p else re.escape(p) for p in phrase.split(" ")]
    return re.compile(r"(?<![\w*])" + r"(?:\s+|\s*\[\^\d+\]\s*|\s*⟦[^⟧]*⟧\s*)".join(parts) + r"(?![\w*])")


class _Span:
    """A match's group as a match: start(), end(), group()."""
    def __init__(self, m, g):
        self.m, self.g = m, g

    def start(self):
        return self.m.start(self.g)

    def end(self):
        return self.m.end(self.g)

    def group(self):
        return self.m.group(self.g)


def read_marks():
    marks = {}
    if LIST.exists():
        for row in LIST.read_text(encoding="utf-8").splitlines():
            c = [x.strip() for x in row.strip("|").split("|")]
            if len(c) == 4 and c[0].isdigit() and c[3] in ("drop", "keep"):
                marks[int(c[0]), c[1]] = c[3]
    return marks


def main():
    marks = read_marks()
    pages = page_text.load()
    src = SOURCE.read_text(encoding="utf-8")
    parts = re.split(r"(<!-- Page \d+ -->)", src)
    rows, out, found_n, missed = [], [parts[0]], 0, 0
    for k in range(1, len(parts), 2):
        pdf = int(re.search(r"\d+", parts[k]).group())
        body = parts[k + 1]
        found = page_phrases(pdf, pages.get(pdf, ""))
        phrases = [ph for ph, _, _ in found]
        context = [(prev, nxt) for _, prev, nxt in found]
        phrases += [ph for (p, ph), m in marks.items() if p == pdf and m == "keep" and ph not in phrases]
        context += [("", "")] * (len(phrases) - len(context))
        pos = 0
        for ph, (prev, nxt) in zip(phrases, context):
            mark = marks.get((pdf, ph), "")
            if mark == "drop":
                rows.append((pdf, ph, "", "drop"))
                continue
            if "⟨" in ph:          # a keep with context: only the part in ⟨⟩ is italic
                before, inner, after = re.match(r"(.*)⟨(.*)⟩(.*)", ph).groups()
                hits = [h for h in re.finditer(re.escape(before) + "(" + re.escape(inner) + ")" + re.escape(after), body)]
                if len(hits) != 1:
                    rows.append((pdf, ph, f"{len(hits)} found", mark))
                    missed += 1
                    continue
                a, b = hits[0].span(1)
                body = body[:a] + "*" + body[a:b] + "*" + body[b:]
                found_n += 1
                rows.append((pdf, ph, "", mark))
                continue
            m = None
            if prev or nxt:         # first where the words beside it on the scan stand beside it here
                rx = re.compile((re.escape(prev) + r"\W{1,12}" if prev else "") + "(" + phrase_rx(ph).pattern + ")"
                                + (r"\W{1,12}" + re.escape(nxt) if nxt else ""))
                hits = [h for h in rx.finditer(body)]
                hits = [h for h in hits if h.start(1) >= pos] or hits
                if hits:
                    m = _Span(hits[0], 1)
            if not m:
                m = phrase_rx(ph).search(body, pos)
            if not m:
                m = phrase_rx(ph).search(body)
            if not m and out[-1].count("\n[^") and phrase_rx(ph).search(out[-1]):
                # in a note carried over from the page before: its end is joined to that page
                prev_body = out[-1]
                mm = list(phrase_rx(ph).finditer(prev_body))[-1]
                out[-1] = prev_body[:mm.start()] + "*" + mm.group() + "*" + prev_body[mm.end():]
                found_n += 1
                rows.append((pdf, ph, "", mark))
                continue
            if not m:
                rows.append((pdf, ph, "not found", mark))
                missed += 1
                continue
            body = body[:m.start()] + "*" + m.group() + "*" + body[m.end():]
            pos = m.end() + 2
            found_n += 1
            rows.append((pdf, ph, "", mark))
        out += [parts[k], body]
    text = "".join(out)
    text = re.sub(r"\* +\*", " ", text)              # two phrases side by side: one
    text = re.sub(r"\b(\w{1,4})\*\. \*(?=[a-z])", r"\1. ", text)     # an abbreviation in italic: op. cit.
    # "a priori" and "a posteriori" are always italic but where they are quoted as words ('a priori'); the slant finds
    # the priori and misses the a
    text = re.sub(r"(?<![‘*\w])a \*(priori|posteriori)\*", r"*a \1*", text)
    text = re.sub(r"(?<![‘*\w])a (priori|posteriori)(?![’*\w])", r"*a \1*", text)
    # an italic phrase that opens a quotation closes after its closing quote: *The Analysis of ‘Tremendum’*
    text = re.sub(r"\*([^*\n]*‘[^’*\n]*)\*’", r"*\1’*", text)
    text = re.sub(r"\*(op\. cit|loc\. cit)\*\.", r"*\1.*", text)      # the stop of op. cit. is italic too
    text = re.sub(r"\b(idea|feeling) x\b", r"\1 *x*", text)       # the letters of Chapter VII's law, italic as y is
    # a marginal note (⟦…⟧) standing within an italic phrase is not italic: close the phrase before it, open it after
    def split_at_notes(line):
        out, italic, i = [], False, 0
        while i < len(line):
            c = line[i]
            if c == "⟦":
                j = line.index("⟧", i) + 1
                note = line[i:j]
                if italic:
                    out[-1] = out[-1].rstrip() if out and out[-1] == " " else out[-1] if out else ""
                    out.append("* " + note + "*")
                else:
                    out.append(note)
                i = j
                continue
            if c == "*":
                italic = not italic
            out.append(c)
            i += 1
        return re.sub(r"\* (⟦[^⟧]*⟧)\*\s+", r"* \1*", "".join(out))
    text = "\n".join(split_at_notes(l) if "⟦" in l else l for l in text.split("\n"))
    OUT.write_text(text, encoding="utf-8")
    LIST.write_text("# Italics found on the scan\n\nBy scripts/find_italics.py from the slant of each word. Mark a wrong "
                    "row `drop`, add a missed phrase as `keep`.\n\n| PDF | phrase | found | mark |\n|---|---|---|---|\n"
                    + "\n".join(f"| {p} | {ph} | {f} | {m} |" for p, ph, f, m in rows) + "\n", encoding="utf-8")
    print(f"{found_n} italic phrases set; {missed} not found in the text")


if __name__ == "__main__":
    main()
