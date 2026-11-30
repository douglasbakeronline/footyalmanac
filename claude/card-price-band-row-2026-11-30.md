# The Card's 1.30-1.60 legs, a nightly row (30 Nov 2026)

Build session, 30 Nov 2026 (15:17 London slot). HQ's planner ranks "Card
legs priced 1.3-1.6 land below their chance" third among the Card tasks on
every build since 19 Nov (30 Nov: 43 of 71 Card legs landed against 48.7 at
the bookmakers' chance, z -1.5). `claude/card-mid-price-band-2026-11-19.md`
read the band on the results ledger by hand, found no shortfall, and set the
line for a second look: z -2 or under on 150+ legs. Nothing read it after.

## What was built

A row in the nightly Card review's decisions table, "The Card's 1.30-1.60
legs" (`card_review_post.price_band_tally`, `card_rule_leg`,
`decisions_section(bands=)`). It reads the results ledger every night:

- the legs the live rule admits, as far as a ledger row shows them: the
  sport on the Card (`CARD_SPORTS_OFF`), football from the core leagues
  (`CARD_CORE_ONLY`) and clear of Celtic's Law, the model at `CARD_FAIR_MIN`
  and the sport's floor (`CARD_SPORT_MIN`), the price in `CARD_ODDS`, and the
  model at or above the bookmakers' fair chance at the first real price
  (`CARD_MODEL_EDGE`; fair chance 1 / price / 1.05, as `tools/market_gap.py`).
  A row keeps no opposition price, tested rate or full exclusion reason, so
  this is the rule's pool, slightly wider than the Card;
- every one of them, not only the ~3 a day the Card chose, so the sample is
  about four times the Card's own;
- landed against the model's number, the flat return a unit at the first
  price, from 29 Oct (the planner's window);
- by band: 1.15-1.30, 1.30-1.60, 1.60-1.90.

**Due** when the 1.30-1.60 band reaches 150 legs at z -2 or under. Then the
next session pre-registers a variant in `tools/card_replay.py` before reading
it; a rule change still takes the gate (both football-data seasons and the
pool, p(worse) 0.30 or under on 100+ legs).

## The read at 30 Nov (ledger to 29 Nov)

| band | Card-rule legs | landed | model | z | flat return |
|---|---|---|---|---|---|
| 1.15-1.30 | 34 | 30 | 27.4 | +1.12 | +8.3% |
| 1.30-1.60 | 86 | 61 | 60.5 | +0.11 | +2.9% |
| 1.60-1.90 | 49 | 28 | 31.2 | -0.96 | -2.4% |

1.30-1.60 by sport: football 48 legs 35 v 33.9 (+5.3%), NBA 36 legs 24 v
25.2 (-2.5%), tennis 1.

Every 60%+ pick at 1.30-1.60, any rule, from 29 Oct: 756 legs, 515 v 521.4
(z -0.51); football 374 legs, 267 v 249.8 (z +1.9). Under the value demand
alone the all-sport line is z -2.45 on 446 legs, and that is college
basketball (134 legs, 80 v 102.0, z -4.5), which the Card never takes.

So the band lands as the model says on the legs the rule can take. The
planner's z -1.5 measures the Card's 71 legs against the bookmakers' chance,
a different question on a quarter of the sample. Waiting; no variant.

## Not changed

`CARD_ODDS`, `CARD_RULE` 14, any Card constant, the page, the record, the
planner (in footyalmanac-hq; it will keep ranking the task until its own
evidence changes).

## Roll back

`git revert` the merge, or drop `bands=price_band_tally()` from
`review_body`.
