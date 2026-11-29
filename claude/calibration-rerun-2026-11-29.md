# Calibration by band and sport, rerun (29 Nov 2026, Andrew)

Task: calibration by confidence band for football and by sport for the rest,
from history, bootstrapped. `python3 calibration_bands.py` (about 3 minutes);
no code changed. `record.json` not read (Rule 1); `calibration.json` and
`sports.json` untouched. Gap = landed minus quoted, 90% bootstrap (2000
resamples). Football = walk-forward replay on the live curve, now
a 1.085, b -0.2 (refitted 23 Nov; the 22 Nov run used 1.135 / -0.30). Previous
run: `claude/calibration-rerun-2026-11-22.md`.

## Football (check season 2026-27: 2,551 calls, 943 results filled from ESPN)

| Band | Check n | Check gap [90%] | Fit n | Fit gap [90%] |
|---|---|---|---|---|
| 55%+ | 547 | +4.5 [+1.4,+7.8] | 1,513 | +2.1 [+0.1,+4.0] |
| 62%+ | 272 | +4.5 [+0.3,+8.9] | 776 | -0.2 [-2.9,+2.5] |
| 70%+ | 93 | +4.1 [-2.7,+10.9] | 334 | +1.2 [-2.5,+4.8] |
| 75%+ | 43 | -0.5 [-10.4,+9.3] | 183 | -0.4 [-5.2,+4.3] |
| span 60-70% | 256 | +5.7 [+0.9,+10.5], P(gap<=0) 0.024 | 609 | +0.6 [-2.6,+3.8] |

Pooled: 55%+ +2.7 [+1.1,+4.4]; span 60-70% +2.1 [-0.5,+4.7]. The 85%+ tail is
over-confident in the fit season (36 calls, 66.7% v 88.8%, -22.2 [-35.6,-8.9])
and has 4 calls in the check season: still unconfirmable out of sample.

Reading: the new curve (flatter, b -0.2) removed most of the fit-season gap
(the 62%+ band went from +1.1 to -0.2), and the check season stays
under-confident at 60-70%. Under-confident is the safe side and the fit season
is now on quote, so there is no two-season over-quote to correct; nothing for
`tune.py --fit` to act on beyond its weekly gates.

## Other sports, check window (out of sample), 55+ / 62+ / 70+ / 75+

| Sport | n | Gaps | Reading |
|---|---|---|---|
| NFL | 318 | -1.4 / -3.2 / -5.4 / -3.5 | inside noise |
| Baseball | 3,626 | -1.8 / -0.8 / +2.8 / thin | span 60-70% -3.1 [-6.2,-0.3]; fit window on quote |
| NBA | 1,322 | +1.8 / +2.1 / +2.2 / +0.6 | calibrated |
| Rugby union | 744 | +2.5 / +1.5 / +2.1 / +1.3 | calibrated |
| Ice hockey | 1,394 | -6.1 / -6.1 / +2.2 / thin | over at 55-70% (span -8.3 [-12.5,-4.3]); fit window on quote |
| College football | 1,032 | +2.5 / +3.7 / +3.6 / +3.1 | conservative; off the list |
| College basketball | 5,814 | -1.7 / -1.6 / -1.4 / -0.7 | over at 55-70% (span -3.0 [-5.2,-0.9]); 85%+ +1.5; fit window on quote |
| WNBA | 519 | +1.0 / -1.7 / -2.7 / -4.6 [-9.7,+0.7] | inside noise |
| Rugby league | 296 | +0.5 / -0.4 / +3.7 / thin | calibrated; small |

Reading: unchanged from 22 Nov to within a point. Ice hockey and college
basketball remain under quote on the check window and on quote on the fit
window, the fit-versus-check split Rule 3 guards against; no refit proposed.
Both are `sports.py --tune` jobs by hand (Rule 5).

## Decision

Report by nature; the evidence fails the gates for any change. Gates: n/a.
Re-run when the hockey check window passes 2,000 calls or the football 85%+
check tail passes 20 calls.
