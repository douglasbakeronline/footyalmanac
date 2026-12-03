# England Championship: extra flattening late in the season (held, 3 Dec 2026)

Task (Priya): one idea not yet tested for en.2 after the 4 Oct (home advantage,
rho), 5 Oct (newcomers), 12 Oct (shrink), 22 Oct (draw lift), 29 Oct (goals
scale), 11 Nov (own curve), 19 Nov (draw signals) and 26 Nov (early-season
flattening) notes. History only; record.json not read (Rule 1). Reproduce:
`python3 tools/championship_late_temper.py` (needs network for openfootball).

## Where the misses are

Walk-forward `replay.replay_league`, live RHO, live curve (1.135 / -0.30).
Log loss by fifth of the season (fixtures in date order):

| Season | 1st | 2nd | 3rd | 4th | 5th (last) |
|---|---|---|---|---|---|
| 2023-24 | 1.076 | 1.015 | 1.042 | 1.029 | 1.103 |
| 2024-25 | 1.029 | 1.074 | 1.003 | 1.008 | 1.061 |
| 2025-26 | 1.140 | 1.024 | 1.040 | 1.044 | 1.071 |
| 2026-27 (95) | 1.196 | 1.042 | 1.065 | 1.039 | 1.111 (few games) |

The last fifth is worse than the middle in all three completed seasons (the
early fifth is worse in two). With the more-played side at 36+ games: ll
1.0875, 1.0620, 1.0751 against season means 1.0531, 1.0349, 1.0639.

## Test

Extra temperature `T += k` on top of the live curve when the more-played side
has N or more games (N 34/36/38/40, k 0.1/0.2/0.4). Paired bootstrap, 1500
reps, negative delta = better. Best on the fit season (2025-26): N 36, k 0.4.

| Setting | 2023-24 | 2024-25 | 2025-26 (fit) | 2026-27 |
|---|---|---|---|---|
| N 36 k 0.2 | -0.0017 (p 0.08) | -0.0012 (p 0.19) | -0.0010 (p 0.19) | no late games |
| N 36 k 0.4 | -0.0024 (p 0.12) | -0.0014 (p 0.27) | -0.0014 (p 0.24) | no late games |
| N 38 k 0.4 | -0.0035 (p 0.03) | -0.0010 (p 0.33) | -0.0011 (p 0.25) | no late games |

Every one of the 12 settings is ahead on all three completed seasons, which
the early-season flattening was not. The fit-season gain clears 0.0005 and
p(worse) 0.16 to 0.37 (0.24 at the best setting, under 0.30).

## Verdict: held, no model number changed

Rule 3 cannot be met: the confirm season (2026-27) has 95 fixtures against the
250 gate and none of them is late-season, so the effect has no out-of-sample
test on the current season. The effect touches about 100 fixtures a season
(18%) and gains 0.001 on them in aggregate; the 2024-25 and 2025-26 cells sit
near the p(worse) bar. The grid was chosen on one season.

Pre-registered: re-run `tools/championship_late_temper.py` once 2026-27 has
250+ fixtures and at least 60 with the more-played side at 36+ games (about
late April 2027). Ship N 36 k 0.2 (the middle setting, not the fit optimum) as
an en.2-only extra temperature if it is ahead on 2026-27 at p(worse) 0.30 or
under and the gain is 0.0005+ over those games, else close the idea.
Plausible mechanism, to be checked rather than assumed: dead rubbers and
late-season stakes (promotion, relegation) make the ratings less informative.
