# The Card's 1.30-1.60 legs, re-read (6 Dec 2026)

Kofi (Value Analyst), HQ planner task "Legs priced 1.3-1.6 land below their
chance" (121 of 190 landed, 64% v 69% quoted, z -1.6, group legs from 19 Oct).

This is the third read of the same question (`card-mid-price-band-2026-11-19.md`,
`card-price-band-row-2026-11-30.md`). The planner's number is the Card's and
group legs against the bookmakers' chance; the live rule's pool on the results
ledger is a different, larger sample, and the nightly row already reads it.

## Read at 6 Dec (`card_review_post.price_band_tally`, ledger from 29 Oct)

| band | Card-rule legs | landed | model | z | flat return |
|---|---|---|---|---|---|
| 1.15-1.30 | 43 | 36 | 34.9 | +0.42 | +2.5% |
| 1.30-1.60 | 109 | 74 | 77.1 | -0.65 | -1.4% |
| 1.60-1.90 | 63 | 34 | 40.4 | -1.69 | -8.0% |

1.30-1.60 moved from z +0.11 (86 legs, 30 Nov) to -0.65 (109 legs): drift
towards the planner's figure, but under the row's trigger (150 legs, z -2 or
under). Which input is too high (tested rate or fair chance) cannot be
settled on 109 legs; a margin-removal fault would show in every band and in
the 1.15-1.30 band it does not (z +0.42). The 1.60-1.90 band is the weaker one
(z -1.69), already examined as `m7cap160`, rejected on football-data.

No variant passes a gate, so no code change (Rules 1, 3). Waiting for the row:
at 150 legs and z -2 or under the next session pre-registers a variant in
`tools/card_replay.py` before reading it.

## Not changed
`CARD_ODDS`, `CARD_RULE`, the planner, the page.
