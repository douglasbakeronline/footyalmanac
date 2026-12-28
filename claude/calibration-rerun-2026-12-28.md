# Calibration by band and sport, rerun (28 Dec 2026, Andrew)

Task: calibration by confidence band for football and by sport for the rest,
from history, bootstrapped. `python3 calibration_bands.py` (2m46s); no code
changed. `record.json` not read (Rule 1); `calibration.json` and `sports.json`
untouched. Gap = landed minus quoted, 90% bootstrap. Football = walk-forward
replay on the live curve. Previous: `claude/calibration-rerun-2026-12-21.md`.

## Football (check 2026-27: 3,074 calls, +59 on 21 Dec; fit 2025-26: 8,977)

| Band | Check n | Check gap [90%] | Pooled gap [90%] |
|---|---|---|---|
| 55%+ | 703 | +4.7 [+1.8,+7.5] | +2.2 [+0.8,+3.8] |
| 62%+ | 345 | +2.8 [-1.1,+6.9] | +0.7 [-1.2,+2.7] |
| 70%+ | 128 | +4.7 [-1.2,+10.4] | +1.6 [-1.3,+4.4] |
| 75%+ | 60 | +3.5 [-4.7,+11.3] | +0.4 [-3.3,+4.2] |
| span 60-70% | 309 | +5.0 [+0.8,+9.4], P(gap<=0) 0.035 | +1.5 [-0.9,+3.8] |

Own bands, check: 65-70% +6.7 [+0.2,+13.1] (n 123), the only own band clear of
zero. 85%+ stays the one over-confident cell (pooled 47, 70.2% v 88.5%, -18.2
[-29.2,-7.6]) but has 7 check calls, so it is still unconfirmable out of sample.
Versus 21 Dec every cumulative band moved by 0.4 points or less. The mid-band
surplus is again absent on the fit season (span 60-70% +0.1), so Rule 3's
two-season agreement fails: no refit.

## Other sports, check window (out of sample)

| Sport | n | Reading |
|---|---|---|
| NFL | 318 | inside noise (70%+ -5.4 [-12.9,+1.4]) |
| Baseball | 3,626 | span 60-70% -3.1 [-6.2,-0.3]; 55%+ -1.8 [-3.6,0.0]; fit window on quote |
| NBA | 1,322 | calibrated (+1.8 / +2.1 / +2.2 / +0.6) |
| Rugby union | 744 | calibrated (-0.9 to -2.6, all inside noise) |
| Ice hockey | 1,394 | over at 55-70%: 55%+ -6.1 [-8.8,-3.4], span -8.3 [-12.5,-4.3]; on quote on the fit window |
| College football | 1,032 | under-confident: 55%+ +3.3, 75%+ +5.9 [+3.4,+8.2], 85%+ +4.5 [+1.6,+6.8] (safe side; the list bar is 90%) |
| College basketball | 5,814 | over at 55-70%: 55%+ -1.9 [-2.9,-1.0], span -3.1 [-5.4,-1.0]; 75%+ and above on quote |
| WNBA | 519 | inside noise |
| Rugby league | 296 | inside noise, thin |

Identical in shape to 21 Dec: the Elo sports' windows have not moved. Hockey
and college basketball are under quote on the check window and on quote on the
fit window; both are `sports.py --tune` / `--refit` jobs (Rule 5), not hand edits.
College football's check-window surplus is now clear of zero at every
cumulative band; it errs the cautious way and the fit window is on quote, so
it is for the weekly refit's two passes to decide, not a hand edit.

## Decision

Report by nature; the evidence fails the gates for any change. Gates: n/a.
No pre-set trigger crossed (football 85%+ check tail 7 calls v 20; hockey
check 1,394 v 2,000). Nothing changed.
