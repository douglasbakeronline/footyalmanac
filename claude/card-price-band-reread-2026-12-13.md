# The Card's 1.30-1.60 legs, third re-read (13 Dec 2026)

Kofi (Value Analyst), unattended. HQ's planner, 13 Dec: legs at 1.30-1.60
since 19 Oct, 125 of 197 landed v 136.6 expected (69% quoted), z -1.8.

Already covered and rejected: `card-mid-price-band-2026-11-19.md`,
`card-price-band-row-2026-11-30.md`, `card-price-band-reread-2026-12-06.md`,
`card-price-band-reread-2026-12-07.md`, `card-m7cap160-2026-11-18.md`
(`m7cap160`, `m7short`: behind live on both football-data seasons, pooled
p(worse) 0.91), `card-floor130-2026-12-09.md` / `card-floor130-row-2026-12-10.md`
(`m7floor130` pre-registered, waiting). No new variant run: nothing new to test.

## Re-read, `price_band_tally()` on the ledger from 29 Oct (13 Dec)

| band | legs | landed | model | z | flat return |
|---|---|---|---|---|---|
| 1.15-1.30 | 49 | 39 | 39.8 | -0.29 | -2.6% |
| 1.30-1.60 | 121 | 82 | 85.9 | -0.79 | -2.1% |
| 1.60-1.90 | 75 | 40 | 48.2 | -1.97 | -8.8% |

The 1.30-1.60 band is on the model (z -0.79, 121 legs, under the 150-leg
z -2 trigger). The planner's z -1.8 is the Card's own legs against the
bookmakers' chance, where model and market differ by construction (the
leg's chance is the lower of the two, so a shortfall against it is mostly
the tested rate/model gap the other rows already track). Which of the two is
too high: the ledger says the model's number holds at this band; the
market's fair chance (1/price/1.05 margin removal, as `market_gap.py`) is
the same figure the tally uses and gives no sign of mis-removal here.

The band now closest to the trigger is 1.60-1.90 (z -1.97, 75 legs), already
tested as `m7cap160` and rejected; its row-by-row watch is `m7floor130`'s
sibling and `CARD_ODDS` is unchanged.

## Decision

Findings only: gates not met, no code change. Nothing changed in `CARD_ODDS`,
`CARD_RULE` 14, the page, the record or the planner.
