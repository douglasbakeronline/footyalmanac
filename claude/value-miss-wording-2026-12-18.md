# A value-demand miss said in numbers that differ (18 Dec 2026)

**What a reader saw.** The 16 Dec Card was published and withdrawn four times.
Two withdrawals were the value demand (`CARD_MODEL_EDGE` 0.0: the model at or
above the bookmakers' fair chance) missed by a few hundredths of a point, and
both read as no miss at all:

- the Bets tab's withdrawn note (the re-check log's `why`, the fault text from
  `groupings.model_fault`): "the model (66%) sees no value at the bookmakers'
  66%", the push the same;
- the nightly review (`card_review_post._miss_text`): "AEK missed the value
  demand by 0.0 point(s) (model 65.5% v the bookmakers' 65.5%)" and "Orlando
  Pirates missed the value demand by 0.1 point(s) (model 67.8% v the
  bookmakers' 67.8%)".

The margins kept by `miss_of` (two decimals) were AEK 0.01 and Orlando
Pirates 0.05 points: real misses under the rule, printed too coarsely to see.

**The change.** `groupings.pct_pair(a, b)` prints two chances whole, then to
one and two decimals, the first that tells them apart (equal at two decimals
prints whole). The value demand's fault, rule 12's, and the `m7near` ceiling's
use it. The review's margin takes two decimals when one decimal shows a zero
gap or equal percentages, and "under 0.01" below that. Read through the new
code from the committed publication log: "AEK missed the value demand by 0.01
point(s) (model 65.50% v the bookmakers' 65.51%)", "Orlando Pirates ... by
0.05 point(s) (model 67.80% v the bookmakers' 67.85%)".

**Not changed.** The phrase "sees no value" (`miss_of` keys on it), every
rule, constant and leg, `CARD_RULE` 14. Log entries already written keep their
wording (bot-written); new withdrawals read the new way. These sub-point misses
are what the pre-registered `hold1` row counts (3 so far, 0 won v 1.32
expected); the wording does not bear on it.

Files: `groupings.py`, `tools/card_review_post.py`,
`tests/test_value_miss_wording.py`.
