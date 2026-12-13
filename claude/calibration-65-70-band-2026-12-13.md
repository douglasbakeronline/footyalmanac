# Football 65-70% band lands over its quote (13 Dec 2026, Andrew)

Planner flag: 65-70% calls 3605 of 5204 landed (69%) v 3516.5 expected, z +2.6.
Report by nature; gates n/a. Nothing in code or `calibration.json` moved (Rules 1 and 5).

## Two readings of "landed"

The planner counts pick-or-draw where the predicted score is a draw (`ok`). On the
strict test (the pick won), `tools/midband_calibration.py` on 18,767 graded win
picks (21 Aug to 13 Dec 2026): 65-70% n 710, landed 70.1% v 67.4% quoted, gap +2.8,
z +1.6. 60-80% overall +2.4, z +2.6. The z +2.6 is the whole 60-80% span.

## Where it sits (strict, live record, used only to locate)

- Core leagues 65-70%: n 158, 77.2% v 67.3% (+9.9, z +2.7); 60-80% core +6.4, z +3.3.
- Wider API-Football leagues 60-80%: n 1,500, +1.5 (z +1.3). English step 3 +1.7.
  Internationals -2.3, European ties -5.5: not the source.
- Domestic cups +13.3 on n 39 (thin). Celtic-flagged +3.7, clean +2.0: not the source.
- Daily List picks in 60-80% -3.0 (n 113), reserve -0.8: the picks readers see are on quote;
  the surplus is in games on neither (+4.7).

## Walk-forward replay with the live curve (a 1.085, b -0.20; `calibration_bands.py`)

| Season | 65-70% n | quoted | landed | gap [90%] |
|---|---|---|---|---|
| Fit 2025-26 | 300 | 67.3% | 71.0% | +3.7 [-0.6,+8.0] |
| Check 2026-27 | 113 | 67.3% | 75.2% | +7.9 [+0.9,+14.0] |
| Pooled | 413 | 67.3% | 72.2% | +4.8 [+1.4,+8.5] |

Span 60-70%: fit +0.9 [-1.7,+3.6], check +5.2 [+0.8,+9.8], P(gap<=0) 0.029.
Neighbouring 60-65% is on quote in both seasons (fit -0.8, pooled +0.3), so the
shortfall is a bump at 65-70%, not a slope a straight line in confidence can bend to
fit: lifting the line there would push 60-65% (on quote) over-quoted, and the fit
season does not show the gap at 60-70% (+0.9).

## Reading

Same as 15 Nov and 22 Nov (`claude/calibration-rerun-2026-11-22.md`) and 21 Oct
(`claude/midband-calibration-2026-10-21.md`): the surplus is a 2026-27 core-league
effect, absent in 2025-26, so a refit fails Rule 3's two-season agreement. Under-
confident is the safe side. The weekly `tune.py --fit` (last fitted 23 Nov, check
delta -0.0009, p(worse) 0.00) stays the only route to `calibration.json` and will
move the line itself if the check season keeps its lead and a candidate passes.
No per-family curve built: the core-league gap is one season old and a family curve
would be fitted on the check season.

Re-run when the check season's 65-70% band passes 250 calls or the fit season shows
the same gap.
