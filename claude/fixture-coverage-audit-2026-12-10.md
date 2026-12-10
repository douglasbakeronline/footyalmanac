# Fixture coverage and Daily List eligibility audit (10 Dec 2026)

Douglas: "is [it] still getting the maximum amount of sports fixtures scraped
each day? and every fixture has a chance of making the daily list? I want to
make sure there's no bugs here".

## Volume: steady

Football rows archived per UK day, 13 Nov to 10 Dec: 46 to 150 on weekdays,
400 to 657 on Saturdays and Sundays, no fall-off. The other sports' file holds
321 to 462 games each build. Tennis is in its off-season (2 to 33 a day).

## Bug 1: tennis players ESPN spells another way, unrated for months

`build_tennis.py --unrated-report`: since June, 51 ATP and 166 WTA results
had a side the ratings could not find. Most were spellings, not new players:
Christopher O'Connell (archive "Oconnell"), Wang Xinyu ("Xin Yu Wang"),
Ma YeXin, Daniel Merida ("Daniel Merida Aguilar"), Irene Burillo
("Irene Burillo Escorihuela"), Iva Primorac Pavicic ("Iva Primorac"),
Francesca Dell'Edera, Nicole Melichar-Martinez and others. Each was dropped
from the board ("no rating on file") and their results never moved a rating.

`match_player` now also reads the name with its spaces taken out (in the
given order and with the family name moved either end) and a double surname
(one name's words all in the other's, the two one word apart, the first
name shared unless the shorter has three words), always only when one rated
player fits. On the full history: 14 more players matched (3 ATP, 11 WTA),
every one the same person; no existing match changed. Unmatched results
fall from 51 to 11 (ATP) and 166 to 79 (WTA); what is left are players
genuinely missing from the June archive (Caroline Werner, Anastasiia
Sobolieva...), the open "seed a provisional rating" question (bug 14, needs
`tools/tennis_gap_eval.py` evidence first).

Seen and left: the older "first initial + last name" fallback can read two
different players as one when only one shares the initial (Junhan Zhang ->
Jeremy Zhang, Jiayi Wang -> Jiaji Wang in the ATP history). None of those
put an other-tour result into a rating (checked: 0 on either tour). Worth a
tightening of its own, with its own check.

## Bug 2 (observability): football's unrated drops were a count, never names

Every build drops 47 to 81 football fixtures because a side has no rating
on file, and printed only the number. A club a source spells another way
than its table would vanish there unseen, against rule 6. The build log now
names them by competition ("unrated sides:", `build.unrated_line`). Read the
first CI build's line: a known club named there is a spelling for
`sources.LIVE_NAMES`.

## By design, not bugs: what can never reach the Daily List

From 5,986 football rows (13 Nov to 10 Dec), 97 listed. Kept off by rule:
below the bar 5,100; domestic cups 291 (replay not passed); English step 3
199; draw picks 106; `new` 106 (Croatia, Hungary, Serbia, Ukraine, Korea,
`sources.AF_NEW`, board only since 21 Oct: no two prior seasons in
`history/`, so no replay); thin 32; Celtic's Law 27; ranking-only 15; U21 13.
Of the 80%+ picks kept off, 18 were Celtic's Law, 16 thin, 5 ranking-only,
3 new (Crvena Zvezda v Radnik 81%, Shakhtar v Kryvbas 81%, Karpaty v
Obolon 82%). Live record of the five AF_NEW leagues at 75%+: 16 picks,
13 won (ukr.1 8 of 10, srb.1 4 of 4, hrv.1 1 of 1, kr.1 0 of 1): too few to
list them without the replay.

Other sports: college football off the list (`sports.LIST_OFF`), college
basketball shown on the list only at a price of 1.05+ (graded either way),
tennis qualifying rounds out.

## Files

`build_tennis.py` (`match_player`, `build_index`, `_double_surname`),
`build.py` (`unrated_line`, `UNRATED_KEEP`), `tests/test_tennis_names.py`,
`tests/test_unrated_line.py`.
