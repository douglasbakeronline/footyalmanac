# Every rule 7 variant on five football-data seasons (17 Dec 2026)

**Why.** The nightly review's decisions table reads each Card variant on two
football-data seasons only (the fit 2025-26 and the check 2026-27, from
`tune.yml`'s Monday run). Ten variants were registered after the last
five-season read (9 Nov for the rule 5/6 tables, 12 Nov for `m7under5`); a
by-hand run on 9 Dec was cancelled. So `m7near5`, `m7near10`, `m7pickfair`,
`m7pickhalf`, `m7floor130`, `m7opp7`, `m7min70` and the rest had never been
read on 2022-23 to 2024-25.

**Run.** `card-legs-history.yml` by hand on `main` at 4588eea, input
`seasons` 2022-23,2023-24,2024-25 (run 49977582378, 8 minutes, success).
The artifact cannot be downloaded from the sandbox; every number below is
from the run's log (`cardM7 paired` and `cardM7 pooled` lines). Each past
season is replayed with the season before as its prior, as on 9 Nov.
Football only, as always on football-data: the live Card's NBA, tennis and
rugby legs are not in it.

## Live on each season (rule 14's constants, football)

| season | days | groups | won v expected | return a unit |
|---|---|---|---|---|
| 2022-23 | 51 | 56 | 25 v 23.35 | 1.087 |
| 2023-24 | 20 | 20 | 7 v 8.51 | 0.853 |
| 2024-25 | 49 | 58 | 24 v 25.42 | 0.988 |
| 2025-26 | 56 | 72 | 30 v 29.66 | 1.011 |
| 2026-27 | 9 | 9 | 5 v 3.34 | 1.376 |
| pooled | | 215 | 91 v 90.27 | 1.025 |

2023-24 matched 4,152 of 7,437 priced fixtures (fewer prior-season names), so
its day count is low.

## Each variant against live, units a day (p(worse), legs)

| variant | 2022-23 | 2023-24 | 2024-25 | 2025-26 | 2026-27 | pooled |
|---|---|---|---|---|---|---|
| `m7opp5` | +0.20 (0.00, 159) | +0.08 (0.23, 57) | -0.01 (0.51, 165) | +0.03 (0.37, 204) | +0.44 (0.00, 21) | +0.09 (0.041, 606), 4 of 5 |
| `m7near5` | -0.17 (0.71, 81) | +0.82 (0.07, 30) | +0.00 (0.51, 96) | +0.23 (0.24, 87) | -0.22 (0.63, 15) | +0.10 (0.30, 309), 3 of 5 |
| `m7pickfair` | +0.30 (0.02, 165) | -0.23 (0.87, 60) | +0.08 (0.32, 171) | +0.06 (0.37, 216) | identical | +0.10 (0.12, 639), 3 of 5 |
| `m7pickhalf` | +0.22 (0.04, 165) | identical | +0.10 (0.32, 171) | -0.05 (0.99, 216) | identical | +0.07 (0.12, 639), 2 of 5 |
| `ladder` | +0.83 (0.01, 240) | +0.18 (0.34, 138) | -0.23 (0.78, 299) | +0.27 (0.20, 370) | +0.34 (0.30, 60) | +0.26 (0.052, 1107), 4 of 5 |
| `pay3` | +0.92 (0.02, 216) | +0.06 (0.48, 112) | -0.62 (0.96, 297) | +0.16 (0.35, 350) | +0.01 (0.51, 40) | +0.11 (0.30, 1015), 4 of 5 |
| `pay15` | -0.07 (0.61, 156) | +0.36 (0.15, 70) | -0.28 (0.90, 180) | +0.06 (0.40, 188) | +0.01 (0.49, 32) | -0.02 (0.56, 626), 3 of 5 |
| `m7floor130` | -0.08 (0.60, 72) | -0.12 (0.59, 21) | +0.04 (0.46, 90) | +0.24 (0.24, 96) | -0.05 (0.54, 6) | +0.05 (0.41, 285), 2 of 5 |
| `m7min70` | +0.17 (0.26, 75) | -0.40 (0.82, 27) | -0.00 (0.52, 91) | +0.15 (0.31, 87) | -0.75 (0.85, 0) | +0.01 (0.48, 280), 2 of 5 |
| `m7near10` | +0.13 (0.14, 156) | -0.11 (0.59, 57) | +0.15 (0.21, 162) | -0.11 (0.70, 183) | -0.38 (0.65, 24) | +0.01 (0.47, 582), 2 of 5 |
| `m7cap160` | +0.05 (0.37, 147) | -0.04 (0.62, 54) | +0.03 (0.36, 162) | -0.04 (0.62, 201) | +0.22 (0.00, 24) | +0.02 (0.39, 588), 3 of 5 |
| `comp3` | identical | identical | identical | +0.07 (0.00, 216) | identical | +0.02 (0.00, 645), 1 of 5 |
| `m7opp7` | -0.14 (0.69, 69) | -0.31 (0.71, 18) | -0.06 (0.58, 95) | +0.31 (0.17, 54) | -0.75 (0.85, 0) | -0.03 (0.59, 236), 1 of 5 |
| `m7opp9` | -0.06 (0.56, 15) | +0.29 (0.27, 0) | -0.22 (0.74, 22) | -0.07 (0.56, 4) | -0.75 (0.85, 0) | -0.10 (0.71, 41), 1 of 5 |
| `rule12` | -0.18 (0.76, 210) | -0.17 (0.73, 94) | -0.11 (0.69, 231) | +0.07 (0.37, 264) | +0.56 (0.18, 36) | -0.05 (0.68, 835), 2 of 5 |
| `m7under5` | +0.08 (0.40, 270) | -0.33 (0.87, 144) | -0.29 (0.86, 339) | +0.12 (0.34, 345) | -1.04 (0.99, 60) | -0.14 (0.87, 1158), 2 of 5 |
| `m7short` | -0.15 (0.69, 99) | -0.30 (0.82, 45) | -0.03 (0.57, 130) | -0.03 (0.55, 153) | -0.22 (0.63, 15) | -0.10 (0.80, 442), 0 of 5 |
| `m7legs2` | +0.04 (0.44, 276) | -0.44 (0.87, 145) | -0.18 (0.74, 345) | -0.40 (0.92, 375) | +0.10 (0.40, 73) | -0.20 (0.92, 1214), 2 of 5 |

"N of 5" is seasons ahead by sign. `m7legs3`, `m7only2x`, `m7core`,
`m7noopp`, `m7value` and `nospan` are identical to live under rule 14 on
every season.

## What it says

- **`m7opp5` (the opposition at 5.0+) is the one variant ahead on the long
  run**: four seasons of five, pooled +0.09 units a day, p(worse) 0.041 on
  606 legs, and on the pool +0.39 a day, p(worse) 0.006 on 84 legs (#807).
  It still fails the written gate: the fit season 2025-26 is +0.03 at
  p(worse) 0.37 (over 0.30), and the pool is under 100 legs. The decisions
  table counts it "ahead in 1 of 2", which is right by the gate. When the
  pool reaches 100 legs, if it holds, the fit season is the only side
  short, and acting on the five-season pooled read instead is Douglas's
  call: the gate does not name it.
- **`m7near5` does not hold on the long run**: 3 of 5 by sign, behind in
  2022-23, pooled p(worse) 0.30 exactly. Its pool lead (p 0.009 at the first
  price) shrinks at the last price (0.247). Keep waiting.
- **`m7pickfair` / `m7pickhalf`**: ahead pooled at p 0.12 but carried by
  2022-23; behind on the pool at the last price (#807). Nothing to act on.
- **`ladder` and `pay3` lead per day because they stake more** (1,107 and
  1,015 legs against live's 645). `ladder` returns 1.117 a unit against
  live's 1.025, so it is not only volume, but it is a payout order, Douglas's
  call, and the 11 Nov payout note found it losing under rule 8.
- **`m7floor130`, `m7min70`, `m7near10`, `m7cap160`, `m7opp7`, `m7opp9`**:
  nothing on the long run. `m7opp7` sits behind `m7opp5` in four seasons of
  five: the surplus is between 5.0 and 7.0, not above 7.0.
- **`m7under5`, `m7short`, `m7legs2`, `rule12`** stay rejected.

Football-data is the football Card only: the live Card's leg loss sits in
tennis (z -2.57 on 44 legs) and NBA, which no football-data season reads.

## Nothing changed

No Card constant (`CARD_RULE` 14). The committed `card-legs-history.json`
still holds the fit and check seasons only (Monday's `tune.yml`), which the
review reads. Re-run with the same input to refresh this table.
