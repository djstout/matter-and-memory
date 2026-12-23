"""Corrections to the reconciled text (proofreading/reconciled.md), each checked on the scan.

PROOFREADING: (PDF page, text as reconciled, text as printed). Each old text must occur exactly once on its page.

Most are marks every reading got wrong the same way, so the vote could not see them: primes read as quotes, a full
stop and closing quote read as a slash, French elisions split in two, and names in the notes.
"""

PROOFREADING = [
    (9, 'aggregate of ‘images / And by’ image ‘we', 'aggregate of ‘images.’ And by ‘image’ we'),
    (10, 'the ‘representation / This', 'the ‘representation.’ This'),
    (122, 'unity / 3', 'unity.’3'),
    (143, 'the mind / 1 or again of an’ apperceptive’ 2', 'the mind,’1 or again of an ‘apperceptive’2'),
    (12, 'that of’ parallelism,’', 'that of ‘parallelism,’'),
    (12, 'range ‘;', 'range;'),
    (128, 'renewed A ‘,', 'renewed A′,'),
    (128, 'A’, but with A', 'A′, but with A'),
    (128, 'that A ‘should', 'that A′ should'),
    (128, 'that A’ is identical', 'that A′ is identical'),
    (128, 'A ‘is a perception', 'A′ is a perception'),
    (150, 'B ‘, C’, D ‘,', 'B′, C′, D′,'),
    (150, 'in B’, C’, D’ deeper', 'in B′, C′, D′ deeper'),
    (233, 'A ‘B’, A “B”,', 'A′B′, A″B″,'),
    (235, 'image A ‘which', 'image A′ which'),
    (235, 'recollection A’, and', 'recollection A′, and'),
    (235, 'term A ‘bears', 'term A′ bears'),
    (17, 'L’ Aphasie', 'L’Aphasie'),
    (142, 'de l ‘attention', 'de l’attention'),
    (143, 'de I ‘attention', 'de l’attention'),
    (163, 'à l ‘étude', 'à l’étude'),
    (164, 'à l ‘étude', 'à l’étude'),
    (166, 'De l’ Aphasie', 'De l’Aphasie'),
    (166, 'à l ‘étude', 'à l’étude'),
    (171, 'dans l ‘alcoolisme', 'dans l’alcoolisme'),
    (171, 'd’ aphasie d ‘origine', 'd’aphasie d’origine'),
    (171, 'de l’ Est', 'de l’Est'),
    (173, 'L ‘Automatisme', 'L’Automatisme'),
    (174, 'De l ‘aphasie', 'De l’aphasie'),
    (175, 'De l’ aphasie', 'De l’aphasie'),
    (178, 'De l ‘aphasie', 'De l’aphasie'),
    (252, 'L’ automatisme', 'L’automatisme'),
    (308, 'L ‘espace visuel et I’ espace', 'L’espace visuel et l’espace'),
    (163, 'Amaud,', 'Arnaud,'),
    (166, 'Strieker ‘s', 'Stricker’s'),
    (222, '—Mauro,', '—Maury,'),
    (174, 'Grundziige', 'Grundzüge'),
    (138, 'Eigenthiimlicher', 'Eigenthümlicher'),
    # the italic l’ read as V, and a figure misread
    (123, "De V aphasie", "De l’aphasie"), (133, "de V attention", "de l’attention"),
    (143, "dans V attention", "dans l’attention"), (121, "véflexe", "réflexe"),
    (341, "* virtual state ‘which", "‘virtual state’ which"),
    # words of a marginal note read into the text beside it
    (30, "is trifugal nerves", "trifugal nerves"),
    (39, "of external\nand..\nstimulation", "of external\nstimulation"),
    (199, "present This is to say", "This is to say"),
    (241, "at least, a\nextremes,.\npurely", "at least, a\npurely"),
    (249, "and We were speaking", "We were speaking"),
    (205, "an un ~", "an un-"),
    # misprints in the book, corrected (listed in book-errors.md)
    (351, "ciousness, something akin", "sciousness, something akin"),   # con-ciousness
    (109, "pendent recollections", "dent recollections"),             # indepen-pendent
    (155, "It re-", "It"),                                            # It re-reveals
    (143, "6 Psychologie de l’attention", "5 Psychologie de l’attention"),
]
