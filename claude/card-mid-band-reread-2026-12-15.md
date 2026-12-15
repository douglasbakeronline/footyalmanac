# The Card's 1.30-1.60 legs, re-read (15 Dec 2026, Kofi)

HQ's planner task (14 Dec: 55 of 91 Card legs at 1.30-1.60 landed v 63.1 at
the bookmakers' chance, z -1.9) was read again. Same answer as
`card-mid-price-band-2026-11-19.md`, `card-price-band-row-2026-11-30.md` and
`card-mid-band-hole-2026-11-30.md`: the planner measures the Card's own legs
against the bookmakers' chance, not the model's.

`card_review_post.price_band_tally()` on the ledger, 29 Oct to 14 Dec, every
leg the live rule admits at the first price:

| band | legs | landed | model | z | flat return |
|---|---|---|---|---|---|
| 1.15-1.30 | 52 | 41 | 42.1 | -0.41 | -3.5% |
| 1.30-1.60 | 130 | 88 | 92.3 | -0.84 | -2.2% |
| 1.60-1.90 | 78 | 43 | 50.0 | -1.66 | -5.6% |

The 1.30-1.60 band is not the weakest band, is under the row's due line
(150 legs at z -2 or under), and removing it would cut half the rule's legs.
Variants already replayed and rejected: `m7short` (1.15-1.50), `m7cap160`
(`card-m7cap160-2026-11-18.md`), `m7floor130` (`card-floor130-row-2026-12-10.md`).
Nothing new to test; no code, constant or rule changed.
Re-open when the nightly row goes due.
