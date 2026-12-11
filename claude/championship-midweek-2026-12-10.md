# England Championship: midweek fixtures (rejected, 10 Dec 2026)

Task (Priya, Championship Specialist): break the Championship misses down and
test ONE idea not yet tested. History only; record.json not read (Rule 1).
Reproduce: `python3 tools/championship_midweek.py` (needs network).

Already tested and not to repeat: home advantage and rho (4 Oct), newcomers'
prior (5 Oct), shrink (12 Oct), draw lift (22 Oct), goals scale (29 Oct),
calibration (11 Nov), draw signals (19 Nov), early temper (26 Nov), late
temper (3 Dec).

## Where the misses are

Midweek (Tue-Fri) against weekend (Sat, Sun, Mon), live model, live calibration,
walk-forward replay:

| Season | Midweek n | Midweek ll | Weekend ll | Midweek actual H/D/A | Predicted |
|---|---|---|---|---|---|
| 2023-24 | 174 | 1.0181 | 1.0691 | 47.1 / 23.0 / 29.9 | 44.2 / 27.2 / 28.6 |
| 2024-25 | 193 | 1.0108 | 1.0476 | 45.6 / 23.8 / 30.6 | 45.1 / 26.1 / 28.9 |
| 2025-26 | 190 | 1.0618 | 1.0650 | 40.0 / 32.6 / 27.4 | 44.3 / 27.6 / 28.1 |
| 2026-27 | 27 | 1.0880 | 1.0918 | 37.0 / 33.3 / 29.6 | 44.4 / 27.4 / 28.2 |

Midweek is not the worse slice (equal or better log loss), and its home and
draw shares swing season to season (midweek draws 23% twice, then 33%).

## Tests (paired bootstrap, 1500 reps, delta v live, positive = worse)

A: home log-odds shift on midweek games, -0.20 to +0.20. Every shift is worse
on 2023-24 or 2024-25 or both; the best on the fit season (-0.05, -0.0002,
p 0.42) is worse on 2023-24 (+0.0006) and 2024-25 (+0.0002). 2026-27 (27
midweek games) prefers a negative shift, the other seasons do not: the sign
flips.

B: extra temperature on midweek games, k 0.1 to 0.4. Fit season -0.0003 at best
(p 0.33), below the 0.0005 gain bar; 2023-24 and 2024-25 worse (p 0.84 to
0.95); 2026-27 -0.0005 to -0.0010 on 27 games.

Rule 3 gates: gain >= 0.0005 fails on the fit season for both; the confirm
season has 95 fixtures (27 affected) against the 250 gate; extra seasons
disagree.

## Verdict: rejected, no model number changed

Do not repeat a weekday or midweek effect for en.2. The misses remain the
coin-flip middle and the draws (see 5 Oct note).
