# England Championship: opponent-adjusted (strength-of-schedule) ratings (rejected, 18 Dec 2026)

Task (Priya, Championship Specialist): break the Championship misses down and
test ONE idea not yet tested. History only; record.json not read (Rule 1).
Reproduce: `python3 tools/championship_schedule.py` (needs network for openfootball).

Already tested and not to repeat: home advantage and rho (4 Oct), newcomers'
prior (5 Oct), shrink (12 Oct), draw lift (22 Oct), goals scale (29 Oct),
calibration (11 Nov), draw signals (19 Nov), early temper (26 Nov), late
temper (3 Dec), midweek (10 Dec). The where-the-misses-are breakdowns (promoted
or relegated sides, early season, gaps, draws) stand as in the 5 Oct and 3 Dec
notes; nothing here changes them.

## Idea

The season rating is goals for and against per game over the league rate, with
no account of who the games were against. A side that has played the strong
half of the table early looks worse than it is. Solve attack and defence jointly
(goals for = league rate x attack x opponents' defence, six iterations), then
shrink exactly as `engine.strength_from_table` does. `lam` mixes raw (0, live)
and adjusted (1). Nothing else changes: prior, blend, form, live RHO, live
curve (1.135 / -0.30).

## Result (walk-forward `replay_league` rule, paired bootstrap 1500 reps; positive delta = worse)

| Season | n | Live ll | lam 0.5 | lam 1.0 |
|---|---|---|---|---|
| 2023-24 (extra) | 557 | 1.0531 | +0.0007 (p(worse) 0.84) | +0.0016 (0.89) |
| 2024-25 (extra) | 557 | 1.0349 | +0.0002 (0.62) | +0.0009 (0.72) |
| 2025-26 (fit) | 557 | 1.0639 | +0.0003 (0.69) | +0.0010 (0.76) |
| 2026-27 (confirm, so far) | 95 | 1.0907 | +0.0028 (0.88) | +0.0061 (0.90) |

## Verdict: rejected, no model number changed

Worse on every season at both mixes, and worse the more adjustment is applied.
A 24-team league where everyone plays everyone twice has little schedule
imbalance to correct, and the shrink and the prior already pull ratings toward
the mean; the adjustment mostly adds noise. Do not repeat opponent-adjusted
ratings for en.2. It would not be worth testing on other leagues either: the
imbalance is smaller still in round-robin leagues of this size.
