# Calibration by band and sport, rerun (14 Dec 2026, Andrew)

Task: calibration by confidence band for football and by sport for the rest,
from history, bootstrapped. `python3 calibration_bands.py` (about 6 minutes in CI);
no code changed. `record.json` not read (Rule 1); `calibration.json` and
`sports.json` untouched. Gap = landed minus quoted, 90% bootstrap (2000 resamples).
Football = walk-forward replay on the live curve (a 1.085, b -0.2, unchanged since
23 Nov). Previous run: `claude/calibration-rerun-2026-12-07.md`.

## Football (check season 2026-27: 2,891 calls, fit 2025-26: 8,977)

| Band | Check n | Check gap [90%] | Pooled gap [90%] |
|---|---|---|---|
| 55%+ | 656 | +4.8 [+1.8,+7.8] | +2.2 [+0.8,+3.6] |
| 62%+ | 323 | +2.7 [-1.3,+6.7] | +0.7 [-1.2,+2.6] |
| 70%+ | 116 | +3.7 [-2.9,+9.9] | +1.3 [-1.7,+4.1] |
| 75%+ | 53 | +1.5 [-7.8,+9.9] | -0.0 [-3.9,+3.6] |
| span 60-70% | 296 | +5.1 [+0.5,+9.5], P(gap<=0) 0.030 | +1.4 [-1.0,+3.8] |

Own bands, check: 65-70% +7.5 [+0.4,+14.3] (n 115), 55-60% +4.9 [0.0,+10.0];
everything else inside its interval. Pooled 55-60% +3.5 and 65-70% +3.8 are the
only mid-band cells clear of zero, both on the under-confident (safe) side.
The 85%+ tail remains the one over-confident cell: 45 calls pooled, 68.9% v 88.6%,
-19.7 [-31.1,-8.5], but only 5 are in the check season (3 landed), so it is still
unconfirmable out of sample (trigger 20). Versus 7 Dec (+189 check calls): every
cumulative band moved by 2 points or less; the 60-70% span +4.5 to +5.1.

## Other sports, check window (out of sample), 55+ / 62+ / 70+ / 75+

| Sport | n | Gaps | Reading |
|---|---|---|---|
| NFL | 318 | -1.4 / -3.2 / -5.4 / -3.5 | inside noise |
| Baseball | 3,626 | -1.8 / -0.8 / +2.8 / thin | span 60-70% -3.1 [-6.2,-0.3] |
| NBA | 1,322 | +1.8 / +2.1 / +2.2 / +0.6 | calibrated |
| Rugby union | 744 | -0.9 / -0.7 / -1.3 / -1.9 | calibrated |
| Ice hockey | 1,394 | -6.1 / -6.1 / +2.2 / thin | over at 55-70% (span -8.3 [-12.5,-4.3]) |
| College football | 1,032 | +3.8 / +5.5 / +5.1 / +5.2 | conservative; off the list |
| College basketball | 5,814 | -1.9 / -1.8 / -1.5 / -0.9 | over at 55-70% (span -3.1 [-5.4,-1.0]) |
| WNBA | 519 | +1.0 / -1.7 / -2.7 / -4.6 | inside noise |
| Rugby league | 296 | +0.5 / -0.4 / +3.7 / thin | calibrated; small |

All identical to 7 Dec (the check windows have not moved for the Elo sports in
the off-season). Hockey and college basketball are under quote on the check
window and on quote on the fit window: the fit-versus-check split Rule 3 guards
against; both are `sports.py --tune` / `--refit` jobs (Rule 5).

## Decision

Report by nature; the evidence fails the gates for any change. Gates: n/a.
No pre-set trigger crossed (football 85%+ check tail 5 calls v 20; hockey check
1,394 calls v 2,000). Football's mid-band surplus is again a 2026-27 effect
absent in 2025-26 (fit span 60-70% +0.1), so no refit passes Rule 3.
