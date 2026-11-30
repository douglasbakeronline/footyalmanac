# Dropping the 1.30-1.60 band from the Card: not built (30 Nov 2026, Kofi)

HQ's planner task "Card legs priced 1.3-1.6 land below their chance" (43 of 71
v 48.7 at the bookmakers' chance, z -1.5) was already read twice:

- `claude/card-mid-price-band-2026-11-19.md` (hand read, no shortfall) and
  `claude/card-price-band-row-2026-11-30.md` (nightly row, `price_band_tally`):
  on the ledger, 86 Card-rule legs at 1.30-1.60 landed 61 v the model's 60.5
  (z +0.11, +2.9% flat). The planner's number is the Card's own 71 legs against
  the bookmakers' chance, not against the model's.
- Capping the price instead was rejected: `claude/card-m7cap160-2026-11-18.md`
  (`m7cap160`, `m7short`): behind live on both football-data seasons.

The remaining reading of the task, removing the band and leaving a hole
(1.15-1.30 and 1.60+ only), was not built as a variant. The band holds the
largest share of the rule's legs (86 of 169 on the ledger), is on the model's
number and positive at the first price, so removing it can only cost groups;
there is no evidence of a loss to recover, so there is nothing for a replay to
gate. Re-open only if the nightly row goes **due** (150 legs, z -2 or under).

No code, rule or constant changed. `CARD_ODDS` and `CARD_RULE` 14 stand.
