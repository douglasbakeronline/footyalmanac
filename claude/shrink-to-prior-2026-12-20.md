# Shrinking this season's ratings toward the side's own prior: rejected, 20 Dec 2026 (Ben)

Idea not tested before: the live rating shrinks this season's record to 1.00
(`SHRINK_FULL_SEASON` 4), then blends the result with last season's rating
(`BLEND_K` 6), so the prior is pulled twice. Variant: one step,
`rating = (P * raw + K * prior) / (P + K)` (last season as the prior mean, K its
weight in matches; empirical-Bayes reading). Same bounds, form, mu and home
advantage; only the rating stage changes.

Harness: `tools/shrink_to_prior_eval.py` (`tune.load`, the `replay_league` loop
with the rating stage replaced). 2025/26 fit 8,977 fixtures, 2026/27 check 2,977.
Paired change in log loss against live (negative better), 1,000-draw
bootstrap, p(worse) beside it. "refit" re-picks (a, b) on the fit season for
each K (rule 4); "live" keeps 1.085 / -0.20 as read by the harness.

| K | live curve fit | live curve check | refit fit | refit check |
|---|---|---|---|---|
| 4 | +0.0093, 1.00 | +0.0025, 0.83 | +0.0055, 1.00 | +0.0023, 0.90 |
| 6 | +0.0048, 1.00 | -0.0013, 0.26 | +0.0028, 1.00 | -0.0002, 0.42 |
| 8 | +0.0024, 1.00 | -0.0027, 0.03 | +0.0013, 1.00 | -0.0015, 0.06 |
| 10 | +0.0010, 0.96 | -0.0031, 0.00 | +0.0004, 0.86 | -0.0019, 0.01 |
| 14 | -0.0002, 0.34 | -0.0026, 0.01 | -0.0004, 0.18 | -0.0014, 0.04 |
| 18 | -0.0004, 0.22 | -0.0015, 0.08 | -0.0005, 0.18 | -0.0012, 0.11 |
| 24 | -0.0001, 0.45 | +0.0001, 0.54 | -0.0001, 0.45 | +0.0005, 0.65 |
| 32 | +0.0008, 0.78 | +0.0021, 0.87 | +0.0008, 0.78 | +0.0018, 0.85 |

Result: the check season likes K 8-18 (up to -0.0031), but the fit season,
the one a constant is fitted on, never gains the 0.0005 the gate needs under
the live curve (best -0.0004 at K 18, p(worse) 0.22; -0.0005 refit sits on the
bar), and K 8-10, where the check gain is largest, is clearly worse on the fit
season. Picking K 14-18 from the check season would be fitting on it. The
two-step live form already does what this variant does, with a flatter
optimum. Rejected; nothing shipped. Do not reopen without a third season on
which K 14-18 is chosen first.
