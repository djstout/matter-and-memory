"""Readings of passages the vote leaves open, decided on the scan.

(PDF page, the base reading or Vision's, tokens joined by spaces, line breaks as ⏎) -> the reading the scan prints.
"""
SETTLED = {}


# Marginal notes whose place scripts/read_notes.py finds wrongly, by pdf page: [(top, foot, where the text beside
# them starts, the column's left edge)], fractions of the page, in place of what it found there.
NOTE_PLACES = {
    178: [(0.405, 0.488, 0.293, 0.147)],     # Vision splits lines of text below the note at a wide space
    332: [(0.172, 0.262, 0.294, 0.159)],     # the same
    44: [(0.200, 0.318, 0.2818, 0.1493)],    # its first two lines are missed
    142: [(0.636, 0.739, 0.2758, 0.1322)],   # its first line is missed
    241: [(0.461, 0.577, 0.2339, 0.0848)],   # its last line is missed
    325: [(0.799, 0.853, 0.2569, 0.1072)],   # its last two lines are missed
    349: [(0.840, 0.860, 0.2525, 0.1047)],   # "Tension.", a note of one line, missed
}
