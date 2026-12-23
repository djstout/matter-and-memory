#!/usr/bin/env python3
"""Check the index (pp. 235-237) against the text: for each page an entry cites, look for its heading word on that
page (or on the pages a range or "ff." covers). A miss is worth a look on the scan; it is not always a mistake, since
an entry can name a matter the page treats without its word.

    python3 scripts/index_check.py     # lists the misses
"""
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEXT = ROOT / "proofreading" / "text-final.md"
INDEX = ROOT / "proofreading" / "index.md"


def fold(s):
    s = unicodedata.normalize("NFKD", s)
    return re.sub(r"[^a-z]", "", "".join(c for c in s if not unicodedata.combining(c)).lower())


def pages():
    t = TEXT.read_text(encoding="utf-8")
    return {int(n) - 24: fold(b) for n, b in re.findall(r"<!-- Page (\d+) -->\n(.*?)(?=<!-- Page |\Z)", t, re.S)
            if int(n) >= 25}


def main():
    text = pages()
    misses = []
    for line in INDEX.read_text(encoding="utf-8").splitlines():
        if not line or line.startswith("<!--"):
            continue
        head = re.match(r"[‘*]*([^,;:(*’]+)", line).group(1).strip()
        key = fold(head if head.startswith(("De ", "St.")) else head.split()[0])[:6]
        for m in re.finditer(r"(?<![\w.])(\d{1,3})(?:-(\d{1,3}))?( ff\.)?( n\.)?", line):
            a = int(m.group(1))
            b = m.group(2) and int(str(a)[:len(str(a)) - len(m.group(2))] + m.group(2))
            last = b or (a + 3 if m.group(3) else a)
            if not any(key in text.get(p, "") for p in range(a, last + 1)):
                misses.append(f"{head}: {m.group(0)}")
    print(f"{len(misses)} references where the heading's word isn't found:")
    for x in misses:
        print("  " + x)


if __name__ == "__main__":
    main()
