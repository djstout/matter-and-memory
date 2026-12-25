<p align="center">
  <img src="artwork/cover.jpg" alt="Cover of the Anamnesis Edition: Matter and Memory, by Henri Bergson, 1911" width="260">
</p>

<h1 align="center">Matter and Memory</h1>

<p align="center">
  <em>by Henri Bergson, authorized translation by Nancy Margaret Paul and W. Scott Palmer · Swan Sonnenschein,
  London, 1911</em><br>
  An Anamnesis Edition for phones, e-readers and print
</p>

<p align="center">
  <a href="https://github.com/djstout/matter-and-memory/releases/latest/download/Matter.and.Memory.epub"><b>Anamnesis Edition EPUB</b></a> ·
  <a href="https://github.com/djstout/matter-and-memory/releases/latest/download/Matter.and.Memory.pdf"><b>Anamnesis Edition PDF</b></a> ·
  <a href="https://github.com/djstout/matter-and-memory/releases/latest/download/Matter.and.Memory.mobi"><b>Kindle MOBI</b></a><br>
  <a href="https://archive.org/download/mattermemor00berg/mattermemor00berg.pdf">Original book (PDF)</a> ·
  <a href="https://github.com/djstout/matter-and-memory/releases">All releases</a>
</p>

---

*Matter and Memory* is Henri Bergson's *Matière et mémoire* (1896), his study of how mind and body meet. Taking
memory as the test case, Bergson argues that the brain does not store recollections but selects among actions; that
perception is a choice made in matter itself; and that the past survives whole, as pure memory, pressing on the
present through the body. The cone of memory standing on the moving plane of action, which the book draws, became one
of the images of twentieth-century philosophy, and the book shaped William James, Deleuze and the philosophy of
mind after them. The English translation of 1911 was revised by Bergson in proof, with a new Introduction he wrote for
it. This Anamnesis Edition rebuilds it from a scan, so you can read it comfortably on a phone or e-reader, or print it.

## Downloads

### The Anamnesis Edition

| File | Description |
|---|---|
| [**EPUB**](https://github.com/djstout/matter-and-memory/releases/latest/download/Matter.and.Memory.epub) | For a phone, tablet or e-reader: Apple Books, KOReader, Kobo, Moon+ Reader, ReadEra, Thorium and others. This is the edition at its best: the notes pop up, and every page number in the index is a link. |
| [**PDF**](https://github.com/djstout/matter-and-memory/releases/latest/download/Matter.and.Memory.pdf) | For a computer, or for printing: 238 pages at 6 × 9 inches, with every link working. |
| [**MOBI**](https://github.com/djstout/matter-and-memory/releases/latest/download/Matter.and.Memory.mobi) | For a Kindle: its web browser downloads this file straight to the Kindle (a Kindle's browser will not download an EPUB). It reads like the EPUB, with the same links and notes. |

### The original book

| File | Description |
|---|---|
| [**PDF**](https://archive.org/download/mattermemor00berg/mattermemor00berg.pdf) | The book as scanned, page by page. Use it to check anything in this edition. |

It comes from the [Internet Archive's copy](https://archive.org/details/mattermemor00berg).

## Why this edition

The 1911 translation is the one English readers and scholars have cited for a century, and it is in the public
domain in the United States. But it is not on Project Gutenberg, Standard Ebooks, Wikisource or Faded Page: there are
only scans with their raw OCR, and a web transcription without the page numbers, notes or index.

The book is hard going without its apparatus. The translators wrote marginal notes that sum up the argument paragraph
by paragraph; Bergson's reasoning turns on italicized words (*pure* perception, *virtual* action); and its diagrams,
its footnotes to the psychology and neurology of the 1880s and 1890s, and the page numbers the literature cites all
matter.

## What the edition adds

- **The translators' marginal notes.** All 145, each read from the scan and checked there, set in small bold type
  before the paragraph they stand beside, so the summary of the argument reads alongside it.
- **Notes that pop up.** All 113 footnotes, linked both ways and numbered through each chapter (the book numbers them
  afresh on each page). Each gives the page it is printed on.
- **The five figures**, from the scan, at their printed size, each with a description for screen readers.
- **The Contents' topics, linked.** The printed Contents list each chapter's topics with their pages; each is a link.
- **The index, linked.** All 796 of its page numbers are links to their pages.
- **The italics.** None of the readings keeps them. They were recovered by measuring the slant of every word on the
  scan and checked by eye.
- **The 1911 page numbers.** Each original page is marked, so "go to page" in your reader uses the printed numbers,
  and the index and the Contents match them.
- **A layout that adapts.** Your reader's font, size and day, sepia and dark modes are respected.

## How accurate is it?

No paid OCR was used. The text was read from the scan by seven free readings: the Internet Archive's OCR of this copy
and of five other scanned copies printed from the same plates, and Apple Vision. Where they differ, the reading most
of them share was taken, and every place that did not settle it was checked on the scan.

- The corrections live in [`scripts/proofreading.py`](scripts/proofreading.py), each checked against the scan:
  misreadings all the readings shared (primes read as quotation marks, French elisions, names in the notes, words of a
  marginal note read into the text beside it) and the book's few obvious misprints. Those are listed in
  [`proofreading/book-errors.md`](proofreading/book-errors.md) with the words as printed. The translators' spellings,
  *connexion* and *reflexion* among them, are kept.
- Paragraphs and notes were laid out from the position and size of every printed line; every paragraph break was
  compared with another copy's and the differences checked on the scan.
- The index was read from the scan and every page number checked against the text.

A misreading that all the readings share can still slip through. Before you quote the book, check the scan: every
page is marked.

### Found a mistake?

[Open an issue](https://github.com/djstout/matter-and-memory/issues) with the page number, what the edition says, and
what the scan says. Corrections confirmed against the scan go into the next release.

## Building it yourself

Everything is built from the readings of the scan in `proofreading/readings/` and `original/`, which are never
edited. All corrections live in the scripts and the lists in `proofreading/`, so every change to the text can be
traced.

You'll need Python 3 and Pillow. The PDF needs [WeasyPrint](https://weasyprint.org), and checking needs
[EPUBCheck](https://www.w3.org/publishing/epubcheck/). Remaking the readings of the scan needs macOS (for Apple
Vision), OpenJPEG and the scan's page images (see `scripts/read_scan.py`).

```sh
python3 scripts/layout.py        # the text laid out from the settled readings and the line geometry
python3 scripts/notes.py         # the footnotes, tied to their marks
python3 scripts/find_italics.py  # the italics, from the slant of each word
python3 scripts/build_epub.py    # the EPUB, in a few seconds
python3 scripts/check_epub.py    # XML errors, broken links and leftovers
python3 scripts/build_pdf.py     # the PDF (brew install weasyprint)
epubcheck "build/Matter and Memory.epub"   # the official validator (brew install epubcheck)
```

### What's where

```
original/        the scan, its OCR (the Internet Archive's hOCR) and its page numbers
artwork/         the cover, and the five figures cut from the scan (scripts/figures.py)
scripts/
  read_scan.py         the Apple Vision reading of every page
  read_notes.py        finds and reads the marginal notes, in a strip down the left of every page
  reconcile.py         the seven readings compared and settled, word by word (settled.py: the places decided by eye)
  margins.py           where the text is cut in beside a marginal note
  proofreading.py      every correction, checked against the scan
  text.py              the settled text with those corrections, which the other scripts read
  layout.py            paragraphs, headings, notes and figures, from the position of each line
  notes.py             ties each footnote to its mark
  read_slant.py        measures how much every word on the scan leans
  find_italics.py      turns that into the italics (italics_mark.py records each check)
  index_draft.py       a first reading of the index (index_check.py checks the finished one against the text)
  figures.py           cuts the figures from the scan
  build_epub.py        turns all that into the EPUB
  build_pdf.py         typesets the EPUB as a PDF
  check_epub.py        checks a build and counts known problems
  make_release.py      builds, checks and publishes a GitHub release
  tools/               the Apple Vision helpers the scripts compile
proofreading/    the readings, the settled text, the marginal notes and the index as read, the italics, the book's
                 own mistakes, and the note on the text
docs/            the plan
build/           the EPUB (the PDF is attached to releases instead)
```

## Copyright and sources

**This edition is in the public domain in the United States.** The translation was published in 1911. Bergson died
in 1941, so his text is free wherever copyright lasts seventy years from the author's death. The translators' dates
of death are not known to this edition: W. Scott Palmer was the pen name of Mary Emily Dowson, born in 1848, and
Nancy Margaret Paul's dates have not been found. If you are outside the US, check your own country's rules before
downloading or sharing it.

The scan comes from the [Internet Archive](https://archive.org/details/mattermemor00berg).
