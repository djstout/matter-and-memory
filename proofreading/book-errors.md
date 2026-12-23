# Misprints in the 1911 edition

Each checked on the scan. "Corrected" ones are obvious typos fixed in this edition and listed in the note on the text:
those in the text by scripts/proofreading.py, those in the marginal notes in proofreading/margin-notes.md, those in the
index in proofreading/index.md. The others are left as printed.

| PDF | p. | printed | edition | where |
|---|---|---|---|---|
| 109 | 87 | indepen- / pendent | independent (corrected) | Chapter II, its opening summary: a syllable set twice across the line end |
| 155 | 133 | It re- / reveals | It reveals (corrected) | Chapter II: a syllable set twice across the line end |
| 351 | 329 | con- / ciousness | consciousness (corrected) | Summary and Conclusion |
| 261 | 239 | Objects and facts. have been carved | Objects and facts have been carved (corrected) | marginal note, Chapter IV |
| 272 | 250 | contradictions | contradictions. (corrected) | marginal note, Chapter IV: the stop missing at the note's end |
| 300 | 278 | necessity, | necessity. (corrected) | marginal note, Chapter IV: a comma for the note's closing stop |
| 315 | 293 | extra spatial | extra-spatial | marginal note, Chapter IV: the hyphen is very faint or clipped on the scan, and the text has *extra-spatial*; not a correction, so not listed in the note |
| 357 | 335 | and realism. have a common postulate | and realism, have a common postulate (corrected) | index, Idealism |
| 357 | 335 | general problem of,145 | general problem of, 145. (corrected) | index, Interpretation: the stop missing |
| 359 | 337 | 330 ff ; | 330 ff.; (corrected) | index, Necessity |
| 359 | 337 | of invidual objects | of individual objects (corrected) | index, Perception |
| 361 | 339 | strong and weak, 173, | strong and weak, 173. (corrected) | index, States: a comma for the closing stop |
| 361 | 339 | nervous system in, 17, | nervous system in, 17. (corrected) | index, Vertebrates: a comma for the closing stop |

The index's own page references are kept as printed: a few cite a page where the matter is treated without the
heading's word (scripts/index_check.py lists them).

The other entries in scripts/proofreading.py restore what is printed where every reading of the scan went wrong (primes
read as quotation marks, French elisions split in two, names in the notes, words of a marginal note read into the text
beside it); they do not change the book.
