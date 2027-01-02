# England Championship: a two-season prior (held, 25 Dec 2026)

Task (Priya, Championship Specialist): break the Championship misses down and
test ONE idea not yet tested. History only; record.json not read (Rule 1).
Not tried before: 4 Oct home advantage and rho, 5 Oct newcomers, 12 Oct shrink
and BLEND_K, 22 Oct draw lift, 29 Oct goals scale, 11 Nov calibration, 19 Nov
draw signals, 26 Nov early temper, 3 Dec late temper, 10 Dec midweek, 18 Dec
schedule-adjusted ratings. None gave the opening-of-season prior a longer
memory.

Idea: a side's prior is last season's shrunk table rating alone, one
46-game season of goals. For a side that also played the Championship the
season before, mix that older rating in with weight g. Newcomers keep the live
treatment. Reproduce: `python3 tools/championship_prior2.py` (needs network).

Walk-forward, live RHO, live curve, paired bootstrap against live, negative
delta is better:

| g | 2024-25 (n 557) | 2025-26 (fit, n 557) | 2026-27 (confirm, n 95) |
|---|---|---|---|
| 0.15 | -0.0002 (p .33) | -0.0005 (p .04) | -0.0019 (p .15) |
| 0.30 | -0.0003 (p .38) | -0.0009 (p .05) | -0.0035 (p .17) |
| 0.50 | -0.0003 (p .42) | -0.0014 (p .06) | -0.0051 (p .20) |
| 0.70 | -0.0002 (p .47) | -0.0019 (p .08) | -0.0061 (p .24) |
| 1.00 | +0.0002 (p .54) | -0.0024 (p .10) | -0.0065 (p .30) |

Live log loss 1.0349, 1.0639, 1.0907.

## Verdict: held, no model number changed

The sign is right in all three seasons for g up to 0.7, which no earlier
en.2 idea managed. But the gates are not met: the extra season 2024-25 gains
at most 0.0003 (under 0.0005) with p(worse) 0.33 to 0.47 (over 0.30), and the
confirm season has 95 fixtures against the 250 minimum. The fit-season gain
rises all the way to g 1.0 (the older season counting equal to last season),
which is the shape of a fit to one season rather than a stationary optimum,
and the 2024-25 gain peaks at 0.3 to 0.5 and falls away.

Revisit when 2026-27 has 250+ Championship fixtures (about February) AND
2024-25 shows a gain of 0.0005+. Then test the idea on every league (the
prior is not Championship-specific in the engine, so a league-only switch
would be a new constant), and plumb it through `build.py`'s prior step, which
today reads one season (and `blend_prior_seasons` for stitched files).
