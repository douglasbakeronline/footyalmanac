# The Card's published legs against their price at three moments (9 Dec 2026)

## The question

The hold replay (`claude/card-hold-replay-2026-12-09.md`) found the page's way
of holding groups is not why the live Card trails its replay. One mechanism it
could not see: the page re-prices every build and publishes a group the first
time its picks clear the rule, so it could take a leg at the moment its price
drifts out, the market having learned something against it. A replay at the
first price never reads that moment. If it were so, legs published after a
drift would land worst, and a "clear at the first price too" condition would
be worth pre-registering.

## What was built

`tools/card_publish_drift.py` (advisory, writes nothing unless `--json`): every
leg of every model's-picks Card group the page published from 10 Nov (the
publication log's first snapshot, rules 11 to 14, withdrawn groups included,
the filler left out), one row a leg, with the bookmakers' fair chance at the
leg's first real price (the pool's `priced` block), at publication and at the
last pre-start price (`lastFair`), and how the legs landed against the model
and each fair chance, split by the move (a point or more) before and after
publication. Results from the pool replay's settlement (`card_replay.pool_legs`).

## The read (sandbox, publication log and pool to 9 Dec)

91 legs, 86 settled.

| landed 51 of 86 against | expected | z |
|---|---|---|
| the model | 62.93 | -2.94 |
| fair at the first price | 57.96 | -1.63 |
| fair at publication | 58.10 | -1.66 |
| fair at the last price | 57.97 | -1.62 |

| move, first price to publication | legs | landed v the model |
|---|---|---|
| drifted (the price lengthened) | 16 | 12 v 11.60 (z +0.23) |
| flat | 51 | 29 v 38.14 (z -2.98) |
| shortened | 19 | 10 v 13.19 (z -1.60) |

Publication to the last price: drifted 14 of 24 v 18.33, flat 23 of 40 v
28.62, shortened 14 of 22 v 15.98. By sport: football 31 of 51 v 36.15, NBA
16 of 27 v 20.38, rugby 4 of 6 v 4.78, tennis 0 of 2 v 1.62 (most tennis Card
legs have no first real price on the pool). Rule 14 alone, from 19 Nov: 38 of
66 v the model's 48.86 (z -3.08), v fair 44.6 to 44.8 at every moment.

## What it says

1. The adverse-selection reading is rejected. Legs published after their price
   drifted landed on the model (12 of 16); the shortfall sits in legs whose
   price never moved before publication. A "clear at the first price" rule
   would not help: 77 of 86 legs were clear then anyway.
2. The market barely moves on the Card's legs: the fair chance is 58.0, 58.1
   and 58.0 at the three moments. Price timing is not the Card's problem, as
   the price-timing read already says for football.
3. The legs land under the model by 12 legs in 86 and under the bookmakers by
   about 7 (z -1.6). The value demand (the model at or above the fair chance)
   is the model's 5 points of disagreement, and on these legs that
   disagreement is the error, not an edge: the same finding as the value
   singles (`claude/value-singles-2026-12-07.md`) and the builder's choice
   (`claude/card-builder-choice-2026-12-08.md`). Landing under the bookmakers
   too is within luck at this size.
4. Nothing is pre-registered from this. The forward tests already on the
   decisions table (the builder's choice, `m7near5`, `m7pickfair`) are the ones
   that read the same question.

## Not changed

`CARD_RULE` 14, the builder, the replay, the nightly review, any record or page.
