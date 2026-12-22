# The Card's 1.30-1.60 legs, fourth re-read (22 Dec 2026)

Kofi (Value Analyst), unattended. HQ's planner, 22 Dec: legs at 1.30-1.60
since 29 Oct, 67 of 106 landed v 74.0 expected (70% quoted), z -1.5.

Already covered and rejected or waiting: `card-mid-price-band-2026-11-19.md`,
`card-price-band-row-2026-11-30.md`, `card-price-band-reread-2026-12-06/07/13.md`,
`card-m7cap160-2026-11-18.md` (`m7cap160`, `m7short`: behind live on both
football-data seasons), `card-floor130-2026-12-09.md` (`m7floor130`, a row of
the decisions table). No new variant run: nothing new to test.

## `price_band_tally()` on the results ledger, 22 Dec

Every settled leg the live rule admits, landed v the model:

| band | legs | landed | model | z | flat return |
|---|---|---|---|---|---|
| 1.15-1.30 | 67 | 54 | 54.77 | -0.25 | -1.5% |
| 1.30-1.60 | 161 | 113 | 114.87 | -0.33 | +1.0% |
| 1.60-1.90 | 92 | 47 | 59.01 | -2.62 | -12.5% |

The 1.30-1.60 band is on the model (z -0.33, flat return positive), and
improving on each read (z -0.79 on 13 Dec). The planner's z -1.5 sets the
Card's own 106 legs against the lower of model and market; the two differ by
construction, so it is not the model's number missing at this band.

`cardM7Pooled.m7floor130` (football-data, two seasons): 34 groups, 17 won v
12.77, 102 legs, +0.20 units a day v live, p(worse) 0.258, ahead in 1 of 2
seasons: no pass.

The band with a real shortfall is 1.60-1.90 (z -2.62, 92 legs, past the
150-leg trigger's z but under its leg count); it was tested as `m7cap160` and
rejected (pooled p(worse) 0.91), so it stays a watch.

## Decision

Findings only. Gates not met, no code change. `CARD_ODDS`, `CARD_RULE` 14,
the page and the record are unchanged.
