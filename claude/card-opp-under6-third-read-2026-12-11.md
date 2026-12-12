# Card legs with the opposition under 6: third read (11 Dec 2026)

Task (HQ planner, 11 Dec): live Card legs with the opposition priced under 6
since 6 Nov, 43 of 68 landed (63%) v 50.1 expected (74% quoted), z -2.0. Do
`opp7` / `opp12` and the seasons agree? Live record used only to locate the gap
(Rule 1). Earlier reads: `card-opp-under6-live-2026-11-17.md`,
`card-opp-under6-reread-2026-12-04.md`, `card-opp-6to9-live-2026-12-10.md`.

## Read (`card-legs-history.json` of 7 Dec: football, model 60%+, 1.15-1.90; day-resampled p(landed <= model), 2,000 draws)

| band | season | legs | landed | model | ROI avg price | p |
|---|---|---|---|---|---|---|
| opp < 6 | fit 2025-26 | 81 | 63.0% | 64.9% | -6.4% | 0.65 |
| opp < 6 | check 2026-27 | 30 | 73.3% | 64.2% | +9.1% | 0.15 |
| opp < 6 | pooled | 111 | 65.8% | 64.7% | -2.2% | 0.40 |
| opp 6-7 | pooled | 121 | 66.9% | 66.3% | -4.4% | 0.42 |
| opp 7+ (opp7) | fit / check | 374 / 115 | 80.2% / 82.6% | 71.3% / 69.5% | +2.5% / +3.2% | 0.000 / 0.001 |
| opp 9+ | fit / check | 208 / 80 | 84.1% / 81.2% | 73.6% / 70.2% | +3.2% / -1.6% | 0.000 / 0.015 |
| opp 12+ (opp12) | fit / check | 74 / 25 | 86.5% / 88.0% | 75.8% / 71.2% | +2.1% / +3.2% | 0.004 / 0.009 |

## Verdict

Same pattern as the 4 Dec read. Below 7 football legs land on the model's
number (6-7: 66.9% v 66.3%) and lose at price; from 7 up they land 9 to 14
points above it in both seasons, and 12+ does best. So the live shortfall
(z -2.0) agrees with the seasons in direction (no surplus under 7) but the
seasons show no deficit, only a missing surplus; the live gap is mostly
non-football legs, whose quotes run higher.

opp7 is ahead on both seasons as a leg filter, but it is a Card rule change,
not a model change: the pre-registered gate needs the variant to beat live on
both football-data seasons and the pool with p(worse) <= 0.30 on 100+ pool
legs. `m7opp5`/`m7opp9` already read this ground (opp9 builds almost nothing,
`card-m7opp-2026-11-15.md`) and `opp7` would build fewer groups than live.
Pool gate not met. No rule change; nothing shipped.

Revisit when 7+ football legs on the pool reach 100 (and register `m7opp7` /
`m7opp12` as variants first, so the gate has its pool side).
