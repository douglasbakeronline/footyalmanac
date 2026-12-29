# The Card's 1.30-1.60 legs, fifth re-read (29 Dec 2026)

Kofi (Value Analyst), unattended. HQ's planner, 29 Dec: group legs at 1.30-1.6
since 19 Oct, 122 of 193 landed v 135.2 expected (70% quoted), z -2.1.

No new variant run. Covered by `card-mid-price-band-2026-11-19.md`,
`card-price-band-row-2026-11-30.md`, `card-price-band-reread-2026-12-06/07/13/22.md`,
`card-m7cap160-2026-11-18.md`, `card-floor130-2026-12-09.md`.

`card_review_post.price_band_tally()` on the results ledger, 29 Dec (every
settled leg the live rule admits, landed v the model's number):

| band | legs | landed | model | z | flat return |
|---|---|---|---|---|---|
| 1.15-1.30 | 74 | 60 | 60.35 | -0.11 | -1.0% |
| 1.30-1.60 | 181 | 124 | 128.91 | -0.81 | -1.4% |
| 1.60-1.90 | 106 | 52 | 67.73 | -3.19 | -16.0% |

Against the model the band is within one standard error (z -0.81; it was
-0.33 on 22 Dec, so it moved the wrong way on 20 new legs). The planner's
z -2.1 uses min(tested rate, bookmaker fair chance), which is lower than the
model's number by construction, so the gap it shows is the market's chance
being under the model's, not the margin removal: the model's own number is
the one the leg is picked on, and it holds here. The one real shortfall is
1.60-1.90 (z -3.19, 106 legs), already tested as `m7cap160` and rejected.

**Decision:** findings only, gates not met, and the Card is stopped
(24 Dec, `card-stopped-2026-12-24.md`), so no Card constant moves without
Douglas. No code change; `CARD_ODDS`, `CARD_RULE` 14 unchanged.
