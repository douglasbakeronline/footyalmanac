# Ecuador Liga Pro (ec.1): why it reads weak, and why nothing changed (20 Dec 2026, Mia)

**Verdict: rejected, no model change. Do not repeat without a 2024 season on file.**

Task: ec.1 landed 36% over 80 graded games (home 39%, drawn out 22). Rule 1 held:
nothing below reads `record.json`; only `history/ec.1-2025.json` (312 games) and
`current/ec.1-2026.json` (309 games to 12 Dec), replayed walk-forward through
`replay.replay_league` (2025 prior, 2026 test), scored on the live curve.

What the history says (2026, 309 games): home wins 45.6%, draws 24.6%, away 29.8%.
The model's mean chances: home 42.9%, draw 27.0%. So it under-calls the home side by
2.7 points and over-calls the draw by 2.4, both about one standard error (n 309).
Accuracy on the replay 45.6% and log loss 1.0412: a draw-heavy league (28.2% draws in
2025) where a pick wins under half the time, so a 36% over 80 live games is a small
sample of a hard league, not a fault the replay shows.

Candidates (paired bootstrap against live, 1,500 draws, check season only):

| Change | delta log loss | p(worse) |
|---|---|---|
| home factor 0.9791 -> 1.00 | -0.0006 | 0.36 |
| home factor 1.02 | -0.0005 | 0.46 |
| league RHO -0.03 | -0.0010 | 0.13 |
| league RHO -0.12 | +0.0026 | 0.93 |

Why none ships: (1) Rule 3 needs a fit on the last completed season, and ec.1 has no
2024 file to serve as the 2025 prior, so a fit-season replay cannot be run; every
number above is check-season only, and the best was picked from four on that season.
(2) The home factors miss p(worse) <= 0.30 and the 0.0005 gain bar is met by a
whisker. (3) The RHO gain is the draw-shape idea `draw-shape-all-leagues-2026-12-12.md`
already rejected across every league (sign flips by season). (4) home-advantage.json
already refits ec.1 weekly through the two-pass gate and is not hand-edited.

Not changed: engine, home-advantage.json, calibration, any page.
Reopen when: a 2024 ec.1 season is on file (API-Football backfill) so fit and check
both replay, or ec.1 passes the weekly `--fit-home` gate itself.
