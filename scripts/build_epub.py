#!/usr/bin/env python3
"""Build the Anamnesis Edition EPUB of *The Idea of the Holy* (Rudolf Otto, translated by John W. Harvey; Humphrey
Milford, Oxford University Press, London, third impression, revised with additions, 1925).

    python3 scripts/build_epub.py      # writes build/The Idea of the Holy.epub

Sources, all made from free readings of the scan and settled on the scan itself (docs/plan.md):
  proofreading/text-final.md   the text, page by page (scripts/layout.py, notes.py, find_italics.py); its markup is
                               described in scripts/layout.py
  proofreading/index.md        the index, line by line (when it is ready)
  proofreading/about.html      the note on the text

Page numbers: the `<!-- Page N -->` markers are pages of the scan PDF. The printed page is N - 24 from Chapter I
(scan 25, p. 1) to the end of the index (scan 261, p. 237); the title to the Translator's Note (scans 5-24) are
pp. i-xx.
"""
import html
import re
import sys
import uuid
import zipfile
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import layout  # noqa: E402
import text as page_text  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
TEXT = ROOT / "proofreading" / "text-final.md"
INDEX_MD = ROOT / "proofreading" / "index.md"
ABOUT = ROOT / "proofreading" / "about.html"
COVER = ROOT / "artwork" / "cover.jpg"
CSS = Path(__file__).resolve().parent / "book.css"
OUT = ROOT / "build" / "The Idea of the Holy.epub"
BOOK_ID = "urn:uuid:" + str(uuid.uuid5(uuid.NAMESPACE_URL, "reader-edition/the-idea-of-the-holy/1923"))

# The Anamnesis Edition: its number (raise it for each release) and who prepared it
EDITION, EDITION_YEAR, EDITOR = "1.0", "2026", "Daniel Stout II"
REPO = "https://github.com/djstout/the-idea-of-the-holy"
SCAN = "https://archive.org/details/ideaofholy0000rudo_t8y9"

ROMAN = ["", "i", "ii", "iii", "iv", "v", "vi", "vii", "viii", "ix", "x", "xi", "xii", "xiii", "xiv", "xv", "xvi",
         "xvii", "xviii", "xix", "xx"]
INDEX_PAGES = range(259, 262)


def page_label(pdf):
    if 5 <= pdf <= 24:
        return ROMAN[pdf - 4]
    if 25 <= pdf <= 261:
        return str(pdf - 24)
    return None


def roman_value(r):
    v = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100}
    return sum(-v[a] if i + 1 < len(r) and v[a] < v[r[i + 1]] else v[a] for i, a in enumerate(r))


# The Contents as printed (pp. v-vi): the page each piece begins on. The build checks the text against it.
CONTENTS = {
    ("front", "Foreword by the Author"): "vii", ("front", "Translator’s Preface"): "ix",
    ("front", "Translator’s Note to the Third Impression"): "xx",
    **{("chapter", n): p for n, p in zip(
        "I II III IV V VI VII VIII IX X XI XII XIII XIV XV XVI XVII XVIII XIX XX XXI".split(),
        [1, 5, 8, 12, 25, 31, 42, 52, 62, 74, 85, 97, 113, 116, 121, 136, 140, 147, 159, 166, 179])},
    **{("appendix", n): p for n, p in zip(
        "I II III IV V VI VII VIII IX X XI XII".split(), [183, 191, 194, 198, 201, 209, 212, 216, 221, 222, 226, 233])},
}
SECTION_PAGES = {"1. The Element of Awefulness": 13, "2. The element of ‘Overpoweringness’ (‘majestas’)": 20,
                 "3. The Element of ‘Energy’ or Urgency": 23, "4. The ‘Wholly Other’": 25,
                 "The Law of the Association of Feelings": 43, "Schematization": 46, "1. Direct Means": 62,
                 "2. Indirect Means": 64, "3. Means by which the Numinous is expressed in Art": 68}


# ---------------------------------------------------------------------------------------------------------------
# Typesetting
# ---------------------------------------------------------------------------------------------------------------

PB_OPEN, PB_CLOSE = "\x03", "\x04"
NOTE_LINE = layout.NOTE_LINE


def pb(label):
    return (f'<span class="pb" id="p{label}" epub:type="pagebreak" role="doc-pagebreak" '
            f'aria-label="Page {label}" title="Page {label}"></span>')


def small_caps(s):
    """Words the book sets in capitals (RUDOLF OTTO, GOD, the first word of a chapter) as small capitals; a word in
    capitals after a lone I opening the paragraph (I TAKE) is small capitals throughout."""
    def sc(m):
        w = m.group(0)
        if re.fullmatch(r"[IVXLC]+", w):
            return w                                         # a numeral: XI, LXX
        lower = m.start() >= 2 and s[:m.start()].endswith("I ") and len(s[:m.start()].strip(" ‘(\x03\x04")) <= 1
        return f'<span class="sc">{w.lower() if lower else w[0] + w[1:].lower()}</span>'
    return re.sub(r"(?<![\w&;])[A-ZÄÖÜ][A-ZÄÖÜ’]*[A-ZÄÖÜ](?![\w’])", sc, s)


def typeset(s, refs=None):
    """Escape, then italics (*...*), capitals, page markers and note references ([^n])."""
    if s.count("*") % 2:
        sys.exit(f"unbalanced italics: {s[:120]!r}")
    s = html.escape(s, quote=False)
    s = re.sub(r"\*([^*]+)\*", r"<i>\1</i>", s)
    s = small_caps(s)
    s = re.sub(r"[ \t]{2,}", " ", s).strip()
    s = re.sub(PB_OPEN + r"([^" + PB_CLOSE + r"]+)" + PB_CLOSE, lambda m: pb(m.group(1)), s)
    s = re.sub(r"\[\^(\d+)\]", (lambda m: refs(int(m.group(1)))) if refs else (lambda m: ""), s)
    return s


def unmarked(s):
    """A heading without its page markers and note references, its italics kept."""
    return re.sub(r"\[\^\d+\]|" + PB_OPEN + "[^" + PB_CLOSE + "]*" + PB_CLOSE, "", s)


def plain(s):
    """A heading for the contents and the tab: no marks, notes or asterisks."""
    s = re.sub(r"\[\^\d+\]|" + PB_OPEN + "[^" + PB_CLOSE + "]*" + PB_CLOSE, "", s)
    return s.replace("*", "")


# ---------------------------------------------------------------------------------------------------------------
# The text: sections and their blocks
# ---------------------------------------------------------------------------------------------------------------

class Section:
    def __init__(self, kind, first, number=None, title="", file=""):
        self.kind, self.first, self.number, self.title, self.file = kind, first, number, title, file
        self.marks = ""
        self.subtitles, self.epigraph = [], []
        self.blocks = []          # [kind, text] or [kind, [lines]]
        self.notes = {}           # n: (text, pdf)


USED = []
ALL_NOTES = {}    # n: (text, pdf); each section takes those it refers to


FRONT_FILES = {"Foreword by the Author": "foreword.xhtml", "Translator’s Preface": "preface.xhtml",
               "Translator’s Note to the Third Impression": "third-impression.xhtml"}


def load_pages():
    t = TEXT.read_text(encoding="utf-8")
    return {int(n): [x for x in b.split("\n") if x.strip()]
            for n, b in re.findall(r"<!-- Page (\d+) -->\n(.*?)(?=<!-- Page |\Z)", t, re.S)}


def sections_from_text(pages, words):
    secs = []
    sec = None
    pending = []                  # page labels not yet placed

    def mark():
        nonlocal pending
        s = "".join(f"{PB_OPEN}{l}{PB_CLOSE}" for l in pending)
        pending = []
        return s

    def new(s):
        nonlocal sec
        sec = s
        sec.marks = mark()
        secs.append(sec)

    for pdf in sorted(pages):
        label = page_label(pdf)
        pending.append(label)
        for line in pages[pdf]:
            m = re.match(r"# (.+)", line)
            if m:
                new(Section("front", pdf, title=m.group(1), file=FRONT_FILES[m.group(1)]))
                continue
            m = re.match(r"## (Chapter|Appendix) ([IVX]+): (.+)", line)
            if m:
                kind = m.group(1).lower()
                n = roman_value(m.group(2))
                new(Section(kind, pdf, m.group(2), m.group(3), f"{'ch' if kind == 'chapter' else 'app'}{n:02d}.xhtml"))
                continue
            m = re.match(r"\{(subtitle|epigraph)\} (.+)", line)
            if m and not sec.blocks:
                (sec.subtitles if m.group(1) == "subtitle" else sec.epigraph).append(mark() + m.group(2))
                continue
            if m and m.group(1) == "epigraph":
                if sec.blocks[-1][0] == "epigraph":
                    sec.blocks[-1][1].append(mark() + m.group(2))
                else:
                    sec.blocks.append(["epigraph", [mark() + m.group(2)]])
                continue
            if m:
                sec.blocks.append(["subtitle", mark() + m.group(2)])
                continue
            m = re.match(r"### (.+)", line)
            if m:
                sec.blocks.append(["section", mark() + m.group(1)])
                continue
            m = re.match(r"\[\^(\d+)\]: (.+)", line)
            if m:
                n = int(m.group(1))
                if n in ALL_NOTES:
                    sys.exit(f"note {n} twice")
                ALL_NOTES[n] = (m.group(2), pdf)      # a page's notes stand at its foot, after any new heading
                continue
            if line == "{break}":
                sec.blocks.append(["break", mark()])
                continue
            m = re.match(r"\{signature\} (.+)", line)
            if m:
                if sec.blocks and sec.blocks[-1][0] == "signature":
                    sec.blocks[-1][1].append(mark() + m.group(1))
                else:
                    sec.blocks.append(["signature", [mark() + m.group(1)]])
                continue
            m = re.match(r"\{(verse|item) (\d+)\} (.+)", line)
            if m:
                sec.blocks.append([m.group(1), mark() + m.group(3), m.group(2)])
                continue
            if line.startswith("| "):
                if sec.blocks and sec.blocks[-1][0] == "poem" and not pending:
                    sec.blocks[-1][1].append(line[2:])
                elif sec.blocks and sec.blocks[-1][0] == "poem":
                    sec.blocks[-1][1].append(mark() + line[2:])
                else:
                    sec.blocks.append(["poem", [mark() + line[2:]]])
                continue
            small = line.startswith("> ")
            if small:
                line = line[2:]
            if line.startswith("+ "):
                prev = next((b for b in reversed(sec.blocks) if b[0] in ("p", "small", "verse", "item")), None)
                if prev is None or sec.blocks[-1] is not prev:
                    sys.exit(f"page {pdf}: a line carries on, but nothing is open: {line[:60]!r}")
                rest = line[2:]
                joined = layout.join_lines(prev[1], rest, words)
                cut = len(joined) - len(rest)
                if joined.endswith(rest) and prev[1].endswith("-") and cut == len(prev[1]) - 1:
                    cut += re.match(r"[^\s]*", rest).end()          # after the word the page broke
                prev[1] = joined[:cut] + mark() + joined[cut:]
                continue
            if re.match(r"[{#\[]", line):
                sys.exit(f"page {pdf}: markup not understood: {line[:60]!r}")
            sec.blocks.append(["small" if small else "p", mark() + line])
    if pending:
        sys.exit(f"page markers with nowhere to go: {pending}")
    return secs


# ---------------------------------------------------------------------------------------------------------------
# Documents
# ---------------------------------------------------------------------------------------------------------------

def page_doc(title, body):
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" xml:lang="en" lang="en">
<head>
  <meta charset="UTF-8"/>
  <title>{html.escape(title)}</title>
  <link rel="stylesheet" type="text/css" href="style.css"/>
</head>
<body>
{body}
</body>
</html>
"""


def header(h, kicker=None, marks="", subtitles=(), refs=None):
    out = '<div class="chapter-header">'
    if kicker:
        out += f'<p class="chapter-kicker">{marks}{kicker}</p>'
    out += f'<h1 class="chapter-title">{"" if kicker else marks}{h}</h1>'
    for s in subtitles:
        out += f'<p class="chapter-subtitle">{typeset(s, refs)}</p>'
    return out + '<p class="chapter-fleuron" aria-hidden="true">❦</p></div>'


class Notes:
    """A section's notes. The book numbers them afresh on each page; this edition numbers them through each chapter,
    and gives the page of each."""

    def __init__(self):
        self.notes, self.used = ALL_NOTES, []

    def ref(self, n):
        if n not in self.notes:
            sys.exit(f"reference {n} but no such note")
        if n in self.used:
            sys.exit(f"note {n} referred to twice")
        self.used.append(n)
        k = len(self.used)
        return (f'<a class="fn-ref" id="fnref-{k}" href="#fn-{k}" epub:type="noteref" role="doc-noteref">'
                f'<sup>{k}</sup></a>')

    @staticmethod
    def body(t):
        """A note's text; its verse, after a line separator and a bar, a line to a line."""
        parts = t.split(NOTE_LINE)
        if len(parts) > 1 and parts[1].startswith("| ") and len(parts[0]) < 60 and not parts[0].endswith(":"):
            parts[0] = "| " + parts[0]                       # the note opens with the verse
        out = []
        for k, p in enumerate(parts):
            if p.startswith("| "):
                out.append(f'<span class="note-line">{typeset(p[2:])}</span>')
            elif k:
                out.append(f'<span class="note-prose">{typeset(p)}</span>')
            else:
                out.append(typeset(p))
        return "".join(out)

    def html(self):
        if self.used != sorted(self.used):
            sys.exit(f"notes out of order: {self.used}")
        if not self.used:
            return ""
        rows = []
        for k, n in enumerate(self.used, 1):
            t, pdf = self.notes[n]
            back = f'<a class="fn-back" href="#fnref-{k}" title="Back to the text">{k}</a> '
            body = self.body(t)
            if body.startswith('<span class="note-line">'):      # a note that opens with verse: the number on its line
                body = body.replace('<span class="note-line">', '<span class="note-line">' + back, 1)
                back = ""
            rows.append(f'<aside class="footnote" epub:type="footnote" role="doc-footnote" id="fn-{k}"><p>'
                        f'{back}{body} <span class="fn-page">(p. {page_label(pdf)})</span></p></aside>')
        return ('<section class="footnotes" epub:type="footnotes" role="doc-endnotes">'
                '<h2 class="footnotes-heading">Notes</h2>' + "\n".join(rows) + "</section>")


def epigraph_html(lines, refs=None):
    return '<div class="epigraph">' + "".join(f"<p>{typeset(l, refs)}</p>" for l in lines) + "</div>"


def body_html(sec, notes):
    out = []
    opening = True
    for b in sec.blocks:
        kind = b[0]
        if kind == "section":
            out.append(f'<h2 class="section-heading">{typeset(b[1], notes.ref)}</h2>')
        elif kind == "subtitle":
            out.append(f'<p class="chapter-subtitle">{typeset(b[1], notes.ref)}</p>')
        elif kind == "epigraph":
            out.append(epigraph_html(b[1], notes.ref))
        elif kind == "p":
            out.append(f'<p class="first">{typeset(b[1], notes.ref)}</p>' if opening else
                       f"<p>{typeset(b[1], notes.ref)}</p>")
        elif kind == "small":
            out.append(f'<p class="small-print">{typeset(b[1], notes.ref)}</p>')
        elif kind == "poem":
            out.append('<div class="poem">' + "".join(f'<p class="line">{typeset(l, notes.ref)}</p>' for l in b[1])
                       + "</div>")
        elif kind == "verse":
            out.append(f'<p class="numbered-verse"><span class="verse-num">{b[2]}.</span> '
                       f'{typeset(b[1], notes.ref)}</p>')
        elif kind == "item":
            out.append(f'<p class="list-item"><span class="item-num">{b[2]}.</span> {typeset(b[1], notes.ref)}</p>')
        elif kind == "break":
            out.append(f'<p class="scene-break">{typeset(b[1])}*   *   *</p>')
        elif kind == "signature":
            out.append('<div class="signature">' + "".join(f"<p>{typeset(l)}</p>" for l in b[1]) + "</div>")
        opening = kind in ("section", "subtitle", "epigraph", "break")
    return out


def doc_title(sec):
    if sec.kind == "chapter":
        return f"Chapter {sec.number}: {plain(sec.title)}"
    if sec.kind == "appendix":
        return f"Appendix {sec.number}: {plain(sec.title)}"
    return sec.title


def section_doc(sec):
    notes = Notes()
    kicker = {"chapter": f"Chapter {sec.number}", "appendix": f"Appendix {sec.number}"}.get(sec.kind)
    head = header(typeset(sec.title, notes.ref), kicker, typeset(sec.marks), sec.subtitles, notes.ref)
    if sec.epigraph:
        head += epigraph_html(sec.epigraph, notes.ref)
    body = body_html(sec, notes)
    USED.extend(notes.used)
    return page_doc(doc_title(sec), head + "\n".join(body) + notes.html())


def index_doc(page_file):
    """The index as printed, each page number linked to its page."""
    linked = 0

    def link(m):
        nonlocal linked
        n = m.group(1)
        if n not in page_file:
            sys.exit(f"index: page {n} is not in the book")
        linked += 1
        return f'<a class="idx-link" href="{page_file[n]}#p{n}">{n}</a>'

    rows, letters, letter = [], [], None
    marks = ""
    src = re.sub(r"<!--(?! Page \d+ -->).*?-->", "", INDEX_MD.read_text(encoding="utf-8"), flags=re.S)
    for line in src.splitlines():
        m = re.match(r"<!-- Page (\d+) -->", line)
        if m:
            marks += pb(page_label(int(m.group(1))))
            continue
        if not line or line.startswith("<!--"):
            continue
        c = re.sub(r"^[‘*]+", "", line)[0].upper().replace("Ā", "A").replace("Ö", "O")
        if c != letter:
            letter = c
            letters.append(c)
            rows.append(f'<h2 class="idx-letter" id="idx-{c}">{c}</h2>')
        body = typeset(line)
        body = re.sub(r"(?<=\d)-(?=\d)", "–", body)                         # ranges: 183–90
        body = re.sub(r"(?<![\w.;&#–])(\d{1,3})(?!\w)", link, body)        # a range links its first page
        rows.append(f'<p class="idx-entry">{marks}{body}</p>')
        marks = ""
    out = [header("Index"),
           '<p class="readers-note first">The book’s index. Tap a page number to go to that page.</p>',
           '<p class="az-bar">' + " ".join(f'<a href="#idx-{c}">{c}</a>' for c in letters) + "</p>", *rows]
    return page_doc("Index", "\n".join(out)), linked


def title_page():
    return page_doc("The Idea of the Holy", f"""<div class="title-page" epub:type="titlepage">
  <p class="edition-tag">{pb("i")}1923 · Anamnesis Edition</p>
  <h1 class="book-title">The Idea of the Holy</h1>
  <p class="book-subtitle">An Inquiry into the Non-Rational Factor in the Idea of the Divine and its Relation to the
  Rational</p>
  <hr class="ornament-rule"/>
  <p class="book-by">By</p>
  <p class="book-author">Rudolf Otto</p>
  <p class="colophon-small"><i>Professor of Theology in the University of Marburg</i></p>
  <p class="book-by">Translated by</p>
  <p class="book-author-sub">John W. Harvey</p>
  <p class="colophon-small"><i>Lecturer in Philosophy in the University of Birmingham</i></p>
  <p class="colophon-small">Third Impression, Revised with Additions</p>
  <p class="colophon-small">Humphrey Milford · Oxford University Press · London · 1925</p>
  <p class="colophon-small">{pb("ii")}Anamnesis Edition {EDITION} · Prepared by {EDITOR}</p>
</div>""")


def dedication_page():
    return page_doc("Dedication", f"""<div class="dedication-page">
  <p class="centre">{pb("iii")}Dedicated to</p>
  <p class="centre"><span class="sc">Theodor von Häring</span></p>
</div>""")


def epigraph_page():
    return page_doc("Epigraph", f"""<div class="epigraph-page"><div class="epigraph">
  <p>{pb("iv")}Das Schaudern ist der Menschheit bestes Teil.<br/>Wie auch die Welt ihm das Gefühl verteuere,<br/>
  Ergriffen fühlt er tief das Ungeheuere.</p>
</div></div>""")


def sections_of(sec):
    """The section heads of a chapter, for the contents: (text, page)."""
    out = []
    for b in sec.blocks:
        if b[0] == "section":
            out.append(plain(b[1]))
    return out


def contents_page(secs, has_index):
    rows = ['<ul class="toc-list">']
    rows += [f'<li><a href="{s.file}">{html.escape(s.title)}</a> <span class="toc-pg">p. {page_label(s.first)}</span>'
             f'</li>' for s in secs if s.kind == "front"]
    rows.append("</ul>")
    for kind, heading in (("chapter", "Chapters"), ("appendix", "Appendixes")):
        rows.append(f'<h2 class="toc-group">{heading}</h2><ul class="toc-list">')
        for s in secs:
            if s.kind != kind:
                continue
            sub = "".join(f'<br/><span class="toc-sub">{typeset(x)}</span>'
                          for x in [*map(plain, s.subtitles), *sections_of(s)])
            rows.append(f'<li><a href="{s.file}">{s.number}. {typeset(unmarked(s.title))}</a> '
                        f'<span class="toc-pg">p. {page_label(s.first)}</span>{sub}</li>')
        rows.append("</ul>")
    rows.append('<ul class="toc-list">' + ('<li><a href="index.xhtml">Index</a> <span class="toc-pg">p. 235</span></li>'
                                           if has_index else "") + "</ul>"
                '<h2 class="toc-group">Anamnesis Edition</h2><ul class="toc-list">'
                '<li><a href="about.xhtml">About This Edition</a></li></ul>')
    body = "\n".join(rows)
    body = body.replace('<li>', f'<li>{pb("v")}', 1)
    body = body.replace('<li><a href="ch17.xhtml">', f'<li>{pb("vi")}<a href="ch17.xhtml">', 1)
    return page_doc("Contents", header("Contents") + body)


def nav_doc(secs, page_targets, has_index):
    toc = ['<li><a href="title.xhtml">Title Page</a></li>', '<li><a href="contents.xhtml">Contents</a></li>']
    toc += [f'<li><a href="{s.file}">{html.escape(s.title)}</a></li>' for s in secs if s.kind == "front"]
    for kind, heading, first in (("chapter", "Chapters", "ch01.xhtml"), ("appendix", "Appendixes", "app01.xhtml")):
        toc.append(f'<li><a href="{first}">{heading}</a><ol>' + "".join(
            f'<li><a href="{s.file}">{s.number}. {html.escape(plain(s.title))}</a></li>'
            for s in secs if s.kind == kind) + "</ol></li>")
    if has_index:
        toc.append('<li><a href="index.xhtml">Index</a></li>')
    toc.append('<li><a href="about.xhtml">About This Edition</a></li>')
    plist = "\n".join(f'<li><a href="{f}#p{l}">{l}</a></li>' for l, f in page_targets)
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" xml:lang="en" lang="en">
<head><meta charset="UTF-8"/><title>Contents</title><link rel="stylesheet" type="text/css" href="style.css"/></head>
<body>
<nav epub:type="toc" id="toc"><h1>Contents</h1><ol>
{chr(10).join(toc)}
</ol></nav>
<nav epub:type="page-list" id="page-list" hidden="hidden"><h1>Pages</h1><ol>
{plist}
</ol></nav>
<nav epub:type="landmarks" id="landmarks" hidden="hidden"><h1>Landmarks</h1><ol>
<li><a epub:type="titlepage" href="title.xhtml">Title Page</a></li>
<li><a epub:type="toc" href="contents.xhtml">Contents</a></li>
<li><a epub:type="bodymatter" href="ch01.xhtml">Chapter I</a></li>
{'<li><a epub:type="index" href="index.xhtml">Index</a></li>' if has_index else ""}
</ol></nav>
</body>
</html>
"""


def edition_credit():
    return (f'<h2 class="section-heading">This Edition</h2>'
            f'<p class="first">Anamnesis Edition {EDITION}, {EDITION_YEAR}. Prepared by {EDITOR}.</p>'
            f'<p>The latest version, the scan it was made from and the scripts that build it are at '
            f'<a href="{REPO}">{REPO.removeprefix("https://")}</a>, where you can also report a mistake.</p>')


def about_page():
    body = ABOUT.read_text(encoding="utf-8") if ABOUT.exists() else ""
    return page_doc("About This Edition", header("About This Edition") + body + edition_credit())


def opf(files, images):
    modified = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    items = ['<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>',
             '<item id="css" href="style.css" media-type="text/css"/>']
    for f in files:
        items.append(f'<item id="x-{Path(f).stem}" href="{f}" media-type="application/xhtml+xml"/>')
    for img in images:
        props = ' properties="cover-image"' if img == "cover.jpg" else ""
        items.append(f'<item id="img-{Path(img).stem}" href="images/{img}" media-type="image/jpeg"{props}/>')
    spine = "\n".join(f'<itemref idref="x-{Path(f).stem}"/>' for f in files)
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="bookid" xml:lang="en">
<metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
<dc:identifier id="bookid">{BOOK_ID}</dc:identifier>
<dc:title>The Idea of the Holy</dc:title>
<dc:creator id="author">Rudolf Otto</dc:creator>
<dc:contributor id="translator">John W. Harvey</dc:contributor>
<meta refines="#translator" property="role" scheme="marc:relators">trl</meta>
<dc:contributor id="editor">{EDITOR}</dc:contributor>
<meta refines="#editor" property="role" scheme="marc:relators">edt</meta>
<dc:language>en</dc:language>
<dc:date>1923</dc:date>
<dc:publisher>Anamnesis Edition</dc:publisher>
<dc:description>An Inquiry into the Non-Rational Factor in the Idea of the Divine and its Relation to the Rational. John W. Harvey's translation of Das Heilige, in its third impression, revised with additions (Oxford University Press, 1925), rebuilt from a scan, keeping its page numbers, with its notes linked.</dc:description>
<dc:source>{SCAN}</dc:source>
<meta property="dcterms:modified">{modified}</meta>
<meta property="schema:accessMode">textual</meta>
<meta property="schema:accessModeSufficient">textual</meta>
<meta property="schema:accessibilityFeature">structuralNavigation</meta>
<meta property="schema:accessibilityFeature">printPageNumbers</meta>
<meta property="schema:accessibilityHazard">none</meta>
<meta property="schema:accessibilitySummary">Headings, linked notes, and the printed page numbers.</meta>
<meta property="pageBreakSource">The Idea of the Holy, Oxford University Press, London, 1925 (third impression)</meta>
</metadata>
<manifest>
{chr(10).join(items)}
</manifest>
<spine>
{spine}
</spine>
</package>
"""


def check_contents(secs):
    bad = []
    for s in secs:
        key = (s.kind, s.title if s.kind == "front" else s.number)
        if str(CONTENTS.get(key)) != page_label(s.first):
            bad.append(f"{key}: begins p. {page_label(s.first)}, the Contents say {CONTENTS.get(key)}")
        if s.kind in ("chapter", "appendix"):
            pdf = s.first
            for b in s.blocks:
                for l in re.findall(PB_OPEN + "([^" + PB_CLOSE + "]+)" + PB_CLOSE, b[1] if isinstance(b[1], str)
                                    else "".join(b[1])):
                    pdf = int(l) + 24 if l.isdigit() else pdf
                if b[0] == "section":
                    head = plain(b[1])
                    if head in SECTION_PAGES and SECTION_PAGES[head] != pdf - 24:
                        bad.append(f"{head}: p. {pdf - 24}, the Contents say {SECTION_PAGES[head]}")
    if len(secs) != len(CONTENTS):
        bad.append(f"{len(secs)} pieces, the Contents have {len(CONTENTS)}")
    if bad:
        sys.exit("the text is not the Contents:\n  " + "\n  ".join(bad))


def main():
    raw = page_text.load()
    words = layout.unbroken_words(raw)
    secs = sections_from_text(load_pages(), words)
    check_contents(secs)
    has_index = INDEX_MD.exists()

    docs = {}
    if COVER.exists():
        docs["cover.xhtml"] = page_doc("Cover", '<div class="cover"><img src="images/cover.jpg" alt="Cover" '
                                       'width="832" height="1248"/></div>')
    docs["title.xhtml"] = title_page()
    docs["dedication.xhtml"] = dedication_page()
    docs["epigraph.xhtml"] = epigraph_page()
    docs["contents.xhtml"] = contents_page(secs, has_index)
    for s in secs:
        docs[s.file] = section_doc(s)
    nnotes = len(USED)
    if sorted(USED) != sorted(ALL_NOTES) or USED != sorted(USED):
        sys.exit(f"notes without a reference: {sorted(set(ALL_NOTES) - set(USED))}")
    nlinks = 0
    if has_index:
        page_file = {}
        for f, x in docs.items():
            for l in re.findall(r'<span class="pb" id="p([^"]+)"', x):
                page_file[l] = f
        docs["index.xhtml"], nlinks = index_doc(page_file)
    docs["about.xhtml"] = about_page()

    page_targets = []
    for f, x in docs.items():
        page_targets += [(l, f) for l in re.findall(r'<span class="pb" id="p([^"]+)"', x)]
    order = {l: i for i, l in enumerate([*ROMAN[1:], *map(str, range(1, 300))])}
    page_targets.sort(key=lambda t: order[t[0]])
    labels = [l for l, _ in page_targets]
    if len(set(labels)) != len(labels):
        sys.exit(f"page markers in the book twice: {sorted({l for l in labels if labels.count(l) > 1}, key=order.get)}")
    expected = [page_label(p) for p in range(5, 262) if p not in layout.SKIP and (has_index or p not in INDEX_PAGES)]
    lost = [l for l in expected if l not in set(labels)]
    if lost:
        sys.exit(f"pages with no marker: {lost}")
    if not has_index:
        print("No index yet: pp. 235-237 are left out.")

    files = list(docs)
    images = ["cover.jpg"] if COVER.exists() else []
    OUT.parent.mkdir(exist_ok=True)
    tmp = OUT.with_suffix(".tmp.epub")
    with zipfile.ZipFile(tmp, "w") as z:
        z.writestr(zipfile.ZipInfo("mimetype"), "application/epub+zip", compress_type=zipfile.ZIP_STORED)
        z.writestr("META-INF/container.xml", """<?xml version="1.0" encoding="UTF-8"?>
<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
<rootfiles><rootfile full-path="OEBPS/package.opf" media-type="application/oebps-package+xml"/></rootfiles>
</container>
""", compress_type=zipfile.ZIP_DEFLATED)
        z.writestr("OEBPS/package.opf", opf(files, images), compress_type=zipfile.ZIP_DEFLATED)
        z.writestr("OEBPS/nav.xhtml", nav_doc(secs, page_targets, has_index), compress_type=zipfile.ZIP_DEFLATED)
        z.writestr("OEBPS/style.css", CSS.read_text(encoding="utf-8"), compress_type=zipfile.ZIP_DEFLATED)
        for f, d in docs.items():
            z.writestr(f"OEBPS/{f}", d, compress_type=zipfile.ZIP_DEFLATED)
        for img in images:
            z.write(COVER, f"OEBPS/images/{img}", compress_type=zipfile.ZIP_STORED)
    tmp.replace(OUT)
    print(f"Built {OUT.relative_to(ROOT)} ({OUT.stat().st_size / 1e6:.1f} MB): {len(secs)} sections, "
          f"{nnotes} notes, {len(page_targets)} page markers, {nlinks} index links")


if __name__ == "__main__":
    main()
