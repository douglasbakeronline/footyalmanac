# The Card's 1.30-1.60 legs, re-read (7 Dec 2026)

Kofi (Value Analyst), unattended. HQ's planner still ranks "Card legs priced
1.30 to 1.60 land below their chance" (51 of 86 landed v 59.6 expected, z -2.0).

Already covered: `claude/card-mid-price-band-2026-11-19.md` and
`claude/card-price-band-row-2026-11-30.md` (nightly decisions row,
`card_review_post.price_band_tally`, due at 150 legs z -2 or under), and
`m7cap160` / `m7short` were replayed and rejected
(`claude/card-m7cap160-2026-11-18.md`: behind live on both football-data
seasons, pooled p(worse) 0.91). So no new variant was run.

## Re-read on the results ledger at 7 Dec (`price_band_tally()`, from 29 Oct)

Every settled leg the live rule admits, not only the Card's own picks:

| band | legs | landed | model | z | flat return |
|---|---|---|---|---|---|
| 1.15-1.30 | 45 | 37 | 36.5 | +0.20 | +0.8% |
| 1.30-1.60 | 113 | 78 | 80.1 | -0.43 | -0.1% |
| 1.60-1.90 | 65 | 35 | 41.7 | -1.73 | -8.2% |

The 1.30-1.60 band lands on the model (z -0.43, 113 legs, under the 150 trigger).
The planner's z -2.0 is the Card's own 86 legs against the bookmakers' chance
(69% quoted v 59%); the model and the market differ there, and the sample is a
quarter of the ledger's. The band that now trails is 1.60-1.90 (z -1.73), which
`m7cap160` already tested and rejected.

## Decision

No rule change; no variant. Dropping the band would remove 113 legs that land
on the model at about break-even and fails the pre-registered gate. Row stays
waiting. Nothing changed in code.
