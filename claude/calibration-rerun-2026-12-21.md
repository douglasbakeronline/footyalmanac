# Calibration by band and sport, rerun (21 Dec 2026, Andrew)

Task: calibration by confidence band for football and by sport for the rest,
from history, bootstrapped. `python3 calibration_bands.py` (3.5 minutes); no code
changed. `record.json` not read (Rule 1); `calibration.json` and `sports.json`
untouched. Gap = landed minus quoted, 90% bootstrap. Football = walk-forward
replay on the live curve (a 1.085, b -0.2, unchanged since 23 Nov). Previous:
`claude/calibration-rerun-2026-12-14.md`.

## Football (check 2026-27: 3,015 calls, fit 2025-26: 8,977; +124 check calls)

| Band | Check n | Check gap [90%] | Pooled gap [90%] |
|---|---|---|---|
| 55%+ | 693 | +4.8 [+1.9,+7.8] | +2.3 [+0.8,+3.7] |
| 62%+ | 340 | +3.1 [-0.8,+6.9] | +0.8 [-1.1,+2.8] |
| 70%+ | 125 | +4.3 [-1.7,+9.9] | +1.5 [-1.4,+4.3] |
| 75%+ | 57 | +2.6 [-6.1,+10.5] | +0.2 [-3.7,+4.0] |
| span 60-70% | 305 | +5.3 [+0.8,+9.6], P(gap<=0) 0.026 | +1.5 [-0.9,+3.8] |

Own bands, check: 65-70% +7.1 [+0.5,+13.6] (n 121); the rest inside their
intervals. Pooled clear of zero: 55-60% +3.5, 65-70% +3.7, 80-85% +6.2 (all
under-confident, the safe side). 85%+ stays the one over-confident cell: 47
pooled, 70.2% v 88.5%, -18.2 [-29.2,-7.6], but 7 in the check season, so still
unconfirmable out of sample (trigger 20). Versus 14 Dec every cumulative band
moved by 1.5 points or less. The 2026-27 mid-band surplus is again absent in
2025-26 (fit span 60-70% +0.1), so Rule 3 gives no refit.

## Other sports, check window (out of sample), gaps at 55+ / 62+ / 70+ / 75+

| Sport | n | Gaps | Reading |
|---|---|---|---|
| NFL | 318 | as 14 Dec | inside noise |
| Baseball | 3,626 | -1.8 / -0.8 / +2.8 / thin | span 60-70% -3.1 [-6.2,-0.3] |
| NBA | 1,322 | +1.8 / +2.1 / +2.2 / +0.6 | calibrated |
| Rugby union | 744 | -0.9 / -0.7 / -1.3 / -1.9 | calibrated |
| Ice hockey | 1,394 | -6.1 / -6.1 / +2.2 / thin | over at 55-70% (span -8.3 [-12.5,-4.3]) |
| College football | 1,032 | +3.8 / +5.5 / +5.1 / +5.2 | conservative; off the list |
| College basketball | 5,814 | -1.9 / -1.8 / -1.5 / -0.9 | over at 55-70% (span -3.1 [-5.4,-1.0]) |
| WNBA | 519 | +1.0 / -1.7 / -2.7 / -4.6 | inside noise |
| Rugby league | 296 | +0.5 / -0.4 / +3.7 / -7.1 (thin) | calibrated; small |

Identical to 14 Dec (Elo sports' windows have not moved). Hockey and college
basketball are under quote on the check window and on quote on the fit window;
both are `sports.py --tune` / `--refit` jobs (Rule 5), not hand edits.

## Decision

Report by nature; the evidence fails the gates for any change. Gates: n/a.
No pre-set trigger crossed (football 85%+ check tail 7 calls v 20; hockey check
1,394 v 2,000). Nothing changed.
