# WTA below quote (62 of 100, z -1.5): seventh surface read, nothing to ship (23 Dec 2026)

HQ planner, 23 Dec: WTA last 28 days 62 of 100 v 68.9 expected. Task: find a free surface source or test a tournament map.

## Locating the gap (live record, location only, Rule 1)

`tennis-record.json` graded WTA, 25 Nov to 20 Dec, 55%+, not void: 92 picks, 59 landed v 64.7 expected. All four events are WTA 125s:

| Surface | Events | n | Landed | Expected |
|---|---|---|---|---|
| Indoor hard | Limoges, Angers | 59 | 41 | 41.5 |
| Clay | Quito, Argentina Open | 33 | 18 | 23.2 |

So the whole shortfall sits in the two clay events, which the model rates as hard (ESPN carries no surface). This is the first window where a map would change any price. But 33 picks is a one-fortnight sample (z about -2.2 on 33 picks, p-hacked by cutting a window after seeing it), and cannot be fitted on (Rule 1).

## Source

Re-probed today: Sackmann `wta_matches_2026.csv` 404, tennis-data.co.uk 403 from the sandbox. ESPN has no surface field. No free automatable source.

## History test

Already done and not repeated: the tournament-name map, `tools/tennis_surface_eval.py`, 13 Oct, WTA n=2,686 +0.0024 log loss worse (p(worse) 0.88); WTA clay events alone n=631 +0.0060 worse (p 0.86). The 631 clay games are 19 times today's 33 and say clay rated as hard is not worse than a clay-aware rating (the surface Elo terms are noisy at `surfaceWeight` 0.3). Rule 3 gate (p(worse) <= 0.30) fails, so no change.

## Standing

No code change. The off-season means no WTA 125 until January; if the Australian-swing and spring clay windows show a clay shortfall again on 100+ clay picks, the next step is a surface-aware test with a larger `surfaceWeight` for clay only on history, fit 2025, check 2026, not a rerun of the 13 Oct map.
