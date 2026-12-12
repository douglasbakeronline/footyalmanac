# Reserve (other sports) below quote, fourth read (12 Dec 2026)

HQ planner task, 28 days: 188 of 295 landed v 215.1 (z -3.6). Read from `sports-graded.json` non-list rows at 62%+, 14 Nov to 11 Dec (876 picks, 66.8% v 73.4%, z -4.5). Tally only, nothing fitted (Rule 1). Follows `reserve-other-sports-gap-2026-12-04.md` and `-third-read-2026-12-05.md`.

| Cut | n | landed | quoted | z |
|---|---|---|---|---|
| College basketball | 1,022 | 65.6% | 73.5% | -5.8 (pick counts overlap by band, read as shape) |
| ... neutral | 136 | 58.8% | 71.5% | -3.3 |
| ... published from 29 Nov (after the neutral fix) | 229 | 64.2% | 73.4% | -3.2 |
| ... of those, neutral | 21 | 71.4% | 73.0% | -0.2 |
| ... of those, not neutral | 208 | 63.5% | 73.4% | -3.3 |
| ... from 3 Dec / from 7 Dec | 160 / 60 | 65.0% / 70.0% | 73.6% / 73.9% | -2.5 / -0.7 |
| ... re-rated by the learning loop (9 Dec on) | 34 | 67.6% | 74.3% | -0.9 |
| NBA | 200 | 62.0% | 70.2% | -2.5 (the 65-70% band 14 of 32) |
| College football | 314 | 77.7% | 76.6% | +0.5 |
| NFL / rugby | 56 / 22 | 60.7% / 72.7% | 69.3% / 71.7% | -1.4 / +0.1 |

Whole-record replay (`tools/confidence_review.py --replay`): college basketball Daily List picks 92.4% v 92.0% (604), reserve picks 68.9% v 73.6% (870, z -3.2), 70%+ overall 83.0% v 84.9%, 80%+ 89.3% v 89.8%. So the fault is the 62-80% band of college basketball, not the top of the list, the same 60-80% band `model-reevaluation-2026-11-28.md` left for a January re-read.

Reading: the neutral fault is fixed (21 picks since, on quote). What is left is non-neutral college basketball at 62-80%, 3 points per band over, improving week on week (z -2.5 from 3 Dec, -0.7 from 7 Dec, and the first picks re-rated from the bookmakers' line on 9 Dec are within one SE). No band or competition within it is isolated enough to exclude, and a calibration refit of the college basketball curve needs the fit-on-last-season, check-on-current gates (250+ games, p(worse) <= 0.30, gain >= 0.0005), which the 28 Nov refit already ran and the 9 Dec learning loop now corrects live (`learn.py`, weekly `--refit`). Excluding the band from the reserve on a live-record slice is Rule 1's forbidden move, and no history test supports it.

Result: no change passes a gate, so none shipped. Nothing here was tested on history beyond the existing replay. Re-read at 150 re-rated (9 Dec on) college basketball reserve picks; if they still sit 2 SE under, run the `--refit` replay for the 62-80% band before any exclusion.
