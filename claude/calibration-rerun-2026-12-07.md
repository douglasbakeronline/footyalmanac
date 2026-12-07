# Calibration by band and sport, rerun (7 Dec 2026, Andrew)

Task: calibration by confidence band for football and by sport for the rest,
from history, bootstrapped. `python3 calibration_bands.py` (about 3 minutes);
no code changed. `record.json` not read (Rule 1); `calibration.json` and
`sports.json` untouched. Gap = landed minus quoted, 90% bootstrap (2000
resamples). Football = walk-forward replay on the live curve (a 1.085,
b -0.2, unchanged since 23 Nov). Previous run:
`claude/calibration-rerun-2026-11-29.md`.

## Football (check season 2026-27: 2,708 calls, 1,077 results filled from ESPN)

| Band | Check n | Check gap [90%] |
|---|---|---|
| 55%+ | 600 | +4.0 [+0.9,+7.1] |
| 62%+ | 301 | +2.7 [-1.6,+7.0] |
| 70%+ | 102 | +2.9 [-4.4,+9.5] |
| 75%+ | 47 | -0.9 [-11.4,+8.4] |
| span 60-70% | 279 | +4.5 [-0.1,+9.1], P(gap<=0) 0.060 |

Pooled fit + check (fit part in-sample): 55%+ +2.6 [+1.0,+4.3], 62%+ +0.6
[-1.8,+2.9], 70%+ +1.6 [-1.8,+4.8], span 60-70% +1.8 [-0.7,+4.5]. The 85%+
tail is the one over-confident cell: 41 calls pooled, 65.8% v 88.5%, -22.7
[-34.9,-11.0], but only 5 of them are in the check season (3 landed), so it
is still unconfirmable out of sample. Versus 29 Nov (153 more check calls):
every band moved less than a point and a half; the 60-70% span edged towards
quote (+5.7 to +4.5). Under-confident is the safe side.

## Other sports, check window (out of sample), 55+ / 62+ / 70+ / 75+

| Sport | n | Gaps | Reading |
|---|---|---|---|
| NFL | 318 | -1.4 / -3.2 / -5.4 / -3.5 | inside noise |
| Baseball | 3,626 | -1.8 / -0.8 / +2.8 / thin | span 60-70% -3.1 [-6.2,-0.3] |
| NBA | 1,322 | +1.8 / +2.1 / +2.2 / +0.6 | calibrated |
| Rugby union | 744 | -0.9 / -0.7 / -1.3 / -1.9 | calibrated (29 Nov read +2.5 / +1.5 / +2.1 / +1.3: sign flips, so noise) |
| Ice hockey | 1,394 | -6.1 / -6.1 / +2.2 / thin | over at 55-70% (span -8.3 [-12.5,-4.3]) |
| College football | 1,032 | +3.8 / +5.5 / +5.1 / +5.2 | conservative; off the list |
| College basketball | 5,814 | -1.9 / -1.8 / -1.5 / -0.9 | over at 55-70% and 80-85% (-4.3 [-7.1,-1.6]); 85%+ +1.1 |
| WNBA | 519 | +1.0 / -1.7 / -2.7 / -4.6 | inside noise |
| Rugby league | 296 | +0.5 / -0.4 / +3.7 / thin | calibrated; small |

Rugby union's apparent flip against 29 Nov is the check window moving; its
own-band cells are all inside their intervals except a 50-55% cell (+13.1,
not a list band). Hockey and college basketball are the same as 29 Nov: under
quote on the check window and on quote on the fit window, the fit-versus-check
split Rule 3 guards against. Both are `sports.py --tune` jobs by hand (Rule 5).

## Decision

Report by nature; the evidence fails the gates for any change. Gates: n/a.
Nothing here has crossed a pre-set trigger: the football 85%+ check tail is 5
calls (trigger 20) and the hockey check window 1,394 calls (trigger 2,000).
Re-run when either does.
