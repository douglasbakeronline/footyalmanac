# The Card's choice of legs, read against the rule's other legs (8 Dec 2026)

Rule 14's own Card groups stood at 2 of 17 won against 7.07 expected (z -2.51)
on the 7 Dec review, under the 50-group floor line. The question this reads:
is the leg rule wrong, or the way the group builder picks from what the rule
admits, or the days?

## What the Card's legs did

On `groupings-record.json`, rule 14's 51 settled legs landed 30 against the
model's 38.1 (z -2.64) and against 37.1 by the bookmakers' own first prices
with their margin left in (z -2.26). They lost more than either forecaster
said, in every sport (football 18 of 28, NBA 8 of 15, rugby 4 of 6, tennis 0
of 2) and at every size of the model's lead over the price. The model and the
bookmakers nearly agreed on them (the model 2 points above the implied chance
on average). Flat singles at the first price: -20.4%.

## Chosen against admitted

On the results ledger, every settled leg the live rule admits (the review's
`card_rule_leg`: sport on the Card, core league and clear of Celtic's Law,
the model at the sport's floor and at or above the bookmakers' fair chance,
1.08-2.10), 29 Oct to 7 Dec:

| | legs | landed | model | z | flat |
|---|---|---|---|---|---|
| in a Card group | 56 | 33 | 41.9 | -2.78 | -19.6% |
| admitted, left out | 168 | 118 | 116.9 | +0.18 | +3.8% |

From 19 Nov (rule 14): chosen 50 legs, 29 v 37.5 (z -2.79); the rule's whole
pool 144 legs, 94 v 102.2 (z -1.53, -4.6% flat).

Nothing measurable separates the two. By confidence band, 75%+ legs land on
the model chosen or not; the shortfall sits in chosen 65-75% legs. The chosen
legs are a little shorter (1.40 v 1.50 on average) with a little more model
lead (+6.4 v +5.2 points over the fair chance). The one band that loses on
the whole pool is the model 10+ points over the fair chance (34 legs, z -2.53,
-16.9%), which is `m7near10`, pre-registered on 7 Dec and behind live on both
football-data seasons.

## Is it the builder?

A within-day permutation: on each day the Card chose k legs, draw k of that
day's admitted legs at random and sum landed minus the model. A random draw
does as badly as the Card's choice 12% of the time from 29 Oct (56 legs, 19
days) and 10% from 19 Nov (50 legs, 14 days). So most of the shortfall is the
days (the rule's own pool ran under), and the builder's part is suggestive,
not shown. It was looked for after the fact, on one cut of several, so it
cannot move a rule (Rule 1, and the gate).

## What was built

A row in the nightly review's decisions table, "The builder's choice"
(`card_review_post.builder_tally`, `builder_read`, `BUILDER_FROM` 2026-12-08,
`BUILDER_AT` 100, `BUILDER_P` 0.10): the chosen legs against a same-day
random draw from the rule's admitted legs (2,000 draws, seeded), counted only
from 8 Dec, with the read above shown beside it. **Due** at 100 settled
chosen legs from 8 Dec landing under the model with a random draw as bad
10% of the time or less; then the next session pre-registers a builder
variant on the replay (for example the group chosen at random among those
reaching 2x, or by the most legs at 75%+), and a rule change takes the gate.
A tally of the record and the ledger, nothing fitted.

## Not changed

`CARD_RULE` 14, the leg rule, the builder, any record or page.
