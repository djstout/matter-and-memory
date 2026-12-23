"""Number the notes and tie each to its reference mark in the text.

The book numbers its notes with superior figures, afresh on each page. The readings garble the small figures, often
into !, ?, *, °, ® or •, and set them off from the word as a separate token. So, in proofreading/text.md (from
scripts/layout.py):

  - the notes are numbered through the book (the EPUB's note numbers), and each figure read is checked against its
    place on its page; a note carried over from the page before ("[+] …") is joined to it;
  - on each page, the marks in the text are found in order: a symbol, or a figure equal to the number of a note on the
    page, standing after a word or a closing mark; there must be as many as the page has notes. MARKS (below), checked
    on the scan, gives the mark's exact text where this finds the wrong one or none.

Writes proofreading/text-notes.md: the text with each mark as [^n] and each note as "[^n]: text".
Reports problems in proofreading/notes-check.md.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEXT = ROOT / "proofreading" / "text.md"
OUT = ROOT / "proofreading" / "text-notes.md"
REPORT = ROOT / "proofreading" / "notes-check.md"

SYMBOL = r"[*°®•]"
PUNCT_SYMBOL = r"[!?]"     # a figure read as ! or ?: only after a stop or a closing mark
# Marks settled on the scan, where the search finds the wrong ones or none: PDF page -> [(text as read, text with ⟨⟩
# where the mark stands)], one for each note on the page, in order. The readings often take a superior figure for a
# closing quotation mark, or drop it.
MARKS = {
    15: [("justly noted! that", "justly noted⟨⟩ that")],
    22: [("this way of thinking, ‘from", "this way of thinking,⟨⟩ ‘from"), ("hailed divine’? To", "hailed divine’.⟨⟩ To")],
    20: [("ethical import. A", "ethical import.⟨⟩ A")],
    34: [("outside the self.", "outside the self.⟨⟩")],
    47: [("passing into it.’", "passing into it.⟨⟩"), ("movement, 2 excitement", "movement,⟨⟩ excitement")],
    51: [("frankly excluded.’ Both", "frankly excluded.⟨⟩ Both")],
    59: [("efficit, unit.", "efficit, unit.⟨⟩")],
    79: [("‘sin’ is! Mere", "‘sin’ is.⟨⟩ Mere")],
    87: [("personal contact.", "personal contact.⟨⟩")],
    93: [("of a sea.’ 1", "of a sea.’⟨⟩")],
    100: [("commonly done. }", "commonly done.⟨⟩"), ("supposition? is", "supposition⟨⟩ is")],
    102: [("‘passions’ generally.’ It", "‘passions’ generally.⟨⟩ It")],
    112: [("experiences of Mysticism. But", "experiences of Mysticism.⟨⟩ But")],
    115: [("upon Religion’: ‘Every", "upon Religion⟨⟩: ‘Every")],
    120: [("it; 1 and", "it;⟨⟩ and")],
    122: [("for all to understand.’", "for all to understand.’⟨⟩")],
    132: [("Arnold? have", "Arnold⟨⟩ have")],
    133: [("ch. 11’—in", "ch. 11⟨⟩—in"), ("the Godhead,’?", "the Godhead.’⟨⟩"), ("heart and soul.’ *", "heart and soul.’⟨⟩"),
          ("and refreshment.’ *", "and refreshment.’⟨⟩"), ("Glory of God.’ ®", "Glory of God.’⟨⟩")],
    135: [("ideograms?! If", "ideograms?⟨⟩ If")],
    143: [("successive addition.", "successive addition.⟨⟩")],
    157: [("old definition.!", "old definition.⟨⟩"), ("reach of speech.?", "reach of speech.⟨⟩"),
          ("Andrew Lang? rightly", "Andrew Lang⟨⟩ rightly")],
    174: [("his Discourses, and", "his Discourses,⟨⟩ and")],
    180: [("recommend them.’ But", "recommend them.⟨⟩ But")],
    196: [("responsive to it. 1", "responsive to it.⟨⟩")],
    208: [("κτίσει.’ 1 (Migne", "κτίσει.’⟨⟩ (Migne")],
    210: [("wondrous’, 1 and", "wondrous’,⟨⟩ and"), ("Depth? of", "Depth⟨⟩ of")],
    212: [("ergründen mag.’", "ergründen mag.⟨⟩")],
    218: [("the third person.’", "the third person.⟨⟩")],
    222: [("already considered.’", "already considered.⟨⟩")],
    230: [("more even than this.’ In", "more even than this.⟨⟩ In"), ("heart of religion. 2", "heart of religion.⟨⟩")],
    232: [("self-feeling’ by", "self-feeling⟨⟩ by")],
    234: [("spiritus cum eo.’?", "spiritus cum eo.’⟨⟩"), ("sperantem’? (op.", "sperantem’⟨⟩ (op."),
          ("adhaerere Deo’ 3 (ch. 6)", "adhaerere Deo’⟨⟩ (ch. 6)"), ("reficitur’ ‘(ch. 7)", "reficitur’⟨⟩ (ch. 7)"),
          ("adhaesio et unio.’ ®", "adhaesio et unio.’⟨⟩")],
    240: [("these lines’ from", "these lines⟨⟩ from"), ("Silent Worship? which", "Silent Worship⟨⟩ which")],
    246: [("in English 1\n", "in English⟨⟩\n")],
    255: [("state of death,’ the", "state of death,⟨⟩ the")],
}


def candidates(body, numbers):
    """(start, end) of each likely mark in a page's text, in order."""
    found = []
    for m in re.finditer(rf"(?<=[\w.,;:’”)\]])\s?(\d\s?{SYMBOL}|{SYMBOL}(?: ?{SYMBOL})?|(?<=[.,;:’”)]){PUNCT_SYMBOL}|\d{{1,2}})"
                         rf"(?=[\s.,;:’”)—]|$)", body):
        tok = m.group(1)
        if tok == "*" and not m.group(0).startswith(" "):
            continue        # the asterisk of an italic phrase
        if re.fullmatch(r"\d{1,2}", tok) and (m.start() == 0 or body[m.start() - 1] == "\n" or m.group(0)[0] == "\n"):
            continue        # the figure of a numbered paragraph
        if re.fullmatch(rf"\d\s?{SYMBOL}", tok) and int(tok[0] + "0") // 10 not in {n // 10 for n in numbers if n >= 10}:
            continue
        if re.fullmatch(r"\d{1,2}", tok):
            if int(tok) not in numbers:
                continue
            before = body[max(0, m.start() - 12):m.start()]
            # a figure in a reference (Part I, 52; Ch. II, 15) or a date is not a mark
            if re.search(r"(?:Part|Ch|Sect|Bk|Book|[IVX]+|\d)[.,]?\s?$", before):
                continue
        found.append((m.start(), m.end()))
    return found


def printed_style(s):
    """As the book sets them: ellipses spaced (". . .", after a sentence ". . . .")."""
    s = re.sub(r"(?<=\w)\.\.\.\.", ". . . .", s)
    s = re.sub(r"“\s?\.\.\.\s?", "“. . . ", s)
    s = re.sub(r"\s?\.\.\.(?=\S)(?![”’.])", " . . . ", s)
    s = re.sub(r"\s?\.\.\.", " . . .", s)
    return s


def main():
    lines = TEXT.read_text(encoding="utf-8").split("\n")
    # pass 1: number the notes
    seq, on_page, chapter, page = 0, 0, "Foreword", None
    notes = {}        # line index -> (page, number, chapter, text)
    report = []
    last = None       # the line index of the last note, which a "[+]" line carries on
    for i, l in enumerate(lines):
        m = re.match(r"<!-- Page (\d+)", l)
        if m:
            page, on_page = int(m.group(1)), 0
        elif re.match(r"#{1,2} ", l):
            chapter = l.lstrip("# ")
        elif l.startswith("[+] "):
            if last is None:
                sys.exit(f"page {page}: a note carried on with no note before it")
            p0, n0, ch0, b0 = notes[last]
            notes[last] = (p0, n0, ch0, (b0[:-1] + l[4:]) if b0.endswith("-") else b0 + " " + l[4:])
            lines[i] = None
        elif re.match(r"\[[^\]]*\] ", l):
            seq += 1
            on_page += 1
            mark, body = re.match(r"\[([^\]]*)\] (.*)", l).groups()
            body = re.sub(rf"^(?:{SYMBOL}\s?)+", "", body)   # a mark read twice ("1 ° Cf.")
            if mark.isdigit() and int(mark) != on_page:
                report.append(f"| {page} | {chapter} | note {on_page} on the page | figure read as {mark} |")
            notes[i] = (page, seq, chapter, body)
            last = i
    # pass 2: the marks, page by page
    by_page = {}
    for i, (p, n, ch, _) in notes.items():
        by_page.setdefault(p, []).append(n)
    out, page, cur_chapter = [], None, "Foreword"
    unmatched = 0
    page_lines = []

    def emit_page():
        nonlocal unmatched
        if page is None:
            return
        nums = by_page.get(page, [])
        # a mark settled in MARKS may stand in a heading (Appendix X's title)
        body_idx = [j for j, l in enumerate(page_lines)
                    if l and not l.startswith(("<!--", "[^", "{")) and (page in MARKS or not l.startswith("#"))]
        joined = "\n".join(page_lines[j] for j in body_idx)
        if page in MARKS:
            fixes = MARKS[page]
            if len(fixes) != len(nums):
                sys.exit(f"MARKS[{page}]: {len(fixes)} marks for notes {nums}")
            for (old, new), n in zip(fixes, nums):
                if joined.count(old) != 1:
                    sys.exit(f"MARKS[{page}]: {old!r} occurs {joined.count(old)} times")
                joined = joined.replace(old, new.replace("⟨⟩", f"[^{n}]"))
            spans = []
        else:
            spans = candidates(joined, set(range(1, len(nums) + 1))) if nums else []   # figures as printed: per page
        if nums and page not in MARKS and len(spans) != len(nums):
            unmatched += 1
            report.append(f"| {page} | {cur_chapter} | notes {', '.join(map(str, nums))} | "
                          f"{len(spans)} marks found: {'; '.join(repr(joined[max(0, a - 15):b]) for a, b in spans)} |")
            spans = []
        for (a, b), n in sorted(zip(spans, nums), reverse=True):
            joined = joined[:a] + f"[^{n}]" + joined[b:]
        new = joined.split("\n") if body_idx else []
        for j, k in enumerate(body_idx):
            page_lines[k] = new[j]
        out.extend(page_lines)

    for i, l in enumerate(lines):
        if l is None:
            continue
        if l.startswith("<!-- Page"):
            emit_page()
            page = int(re.match(r"<!-- Page (\d+)", l).group(1))
            page_lines = [l]
            continue
        if re.match(r"#{1,2} ", l):
            cur_chapter = l.lstrip("# ")
        if i in notes:
            _, n, _, body = notes[i]
            l = f"[^{n}]: {body}"
        page_lines.append(l)
    emit_page()
    OUT.write_text(printed_style("\n".join(out)), encoding="utf-8")
    REPORT.write_text("# Notes to check on the scan\n\n| PDF | chapter | notes | problem |\n|---|---|---|---|\n"
                      + "\n".join(report) + "\n", encoding="utf-8")
    print(f"{len(notes)} notes; {unmatched} pages with marks to settle; {len(report)} lines in {REPORT.name}")


if __name__ == "__main__":
    main()
