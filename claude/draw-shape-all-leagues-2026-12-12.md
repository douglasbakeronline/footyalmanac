# Draw shape across every league: draw lift and RHO by tier / total goals (12 Dec 2026, Ben)

**Verdict: rejected. Nothing passes the Rule 3 gates. Do not repeat.**

The draw lift and RHO tests so far were Championship only
(`championship-draw-lift-2026-10-22.md`, `championship-draw-signals-2026-11-19.md`)
or a single global RHO sweep (`tuning-evidence.md`: -0.06 optimal). This tests
the same draw ideas on every league the replay can use. `tools/draw_lift_all_eval.py`.

Method: `tune.lambdas` walk-forward (fit 8,028 fixtures, check 2,795), each variant
on the same fixtures as live, paired bootstrap (1,000 draws, seed 1) of per-fixture
log loss, scored both on the live calibration curve and on a curve refitted for the
variant on the fit season (the trap in `tuning-evidence.md`). Delta = variant minus
live (negative is better); p(worse) beside it. Gate: gain >= 0.0005 on fit, p(worse)
<= 0.30 on check.

| Variant | fit (live curve) | check (live curve) | check (refit) |
|---|---|---|---|
| draw lift 0.05 by closeness | 0.0000, 0.48 | +0.0004, 0.99 | +0.0005, 0.98 |
| draw lift 0.10 | +0.0001, 0.65 | +0.0009, 0.99 | +0.0010, 0.99 |
| draw lift 0.20 | +0.0005, 0.88 | +0.0021, 1.00 | +0.0016, 0.99 |
| draw cut 0.10 | +0.0003, 0.92 | -0.0006, 0.06 | +0.0001, 0.59 |
| RHO -0.03 tier 1 | +0.0002, 0.91 | -0.0004, 0.09 | +0.0003, 0.89 |
| RHO -0.09 tier 1 | 0.0000, 0.41 | +0.0006, 0.98 | +0.0006, 0.99 |
| RHO -0.03 / -0.09 tiers 2+ | 0.0000 | 0.0000 | +0.0001, 0.78 |
| RHO x (2.7 / total xG) | +0.0001, 1.00 | +0.0002, 0.99 | +0.0003, 0.99 |
| RHO x (total xG / 2.7) | -0.0001, 0.02 | -0.0002, 0.04 | -0.0001, 0.23 |

The only candidate ahead on both seasons (RHO growing with the match's expected
goals) gains 0.0001 to 0.0002, a fifth to a third of the 0.0005 bar, and its
refit-curve check gain (-0.0001, p(worse) 0.23) is smaller still. The draw lift is
worse on the check season at every size, and the sign of a draw cut flips between
seasons. The model's draw mass is already about right; the draw problem is the
draw's unpredictability, not its shape.

No model, constant or page changed.
