# The Card's legs priced 1.00-1.30, re-read (17 Dec 2026)

Kofi (Value Analyst), unattended. HQ's planner, 16 Dec: legs at 1.00-1.30
since 29 Oct, 36 of 50 landed v 39.5 expected (79% quoted), z -1.2.

Already covered: `m7floor130` (no Card leg under 1.30, #727) is this exact
idea, pre-registered 9 Dec (`card-floor130-2026-12-09.md`) with a decisions
table row (`card-floor130-row-2026-12-10.md`). `m7short` (1.15-1.35) and
`m7cap160` rejected earlier. No new variant run.

## Numbers (17 Dec)

`card_review_post.price_band_tally()` on the results ledger, legs the live
rule admits, landed v the model:

| band | legs | landed | model | z | flat return |
|---|---|---|---|---|---|
| 1.15-1.30 | 53 | 42 | 42.96 | -0.34 | -2.9% |
| 1.30-1.60 | 138 | 94 | 98.39 | -0.83 | -1.9% |
| 1.60-1.90 | 81 | 44 | 51.82 | -1.82 | -6.9% |

The short band is on the model (z -0.34). The planner's -1.2 is the legs
against the lower of model and market, which differ by construction; the
model's own number holds here. (CARD_ODDS floor is 1.15, so 1.00-1.15 legs
are not admitted at all.)

`card-legs-history.json` `cardM7Pooled.m7floor130` (football-data, two
seasons): 34 groups, 17 won v 12.77 expected, 102 legs, return 1.314,
+0.20 units a day v live, p(worse) 0.258, ahead in 1 of 2 seasons (the
check season differs on few legs). Pool read is still under the 100-leg
gate (39 legs at 10 Dec).

## Decision

Findings only, gates not met, no code change. `CARD_ODDS`, `CARD_RULE` 14,
the page and the record are unchanged. The decisions table row for
`m7floor130` stays the trigger; a pass goes to Douglas.
