# The maximin builder read and left out (12 Dec 2026)

The decisions table's row 20 (`card_review_post.builder_tally`,
`claude/card-builder-choice-2026-12-08.md`) reads the Card's chosen legs
against the rule's other admitted legs. On the 12 Dec review the read that set
the line had widened: from 29 Oct, 61 chosen legs landed 34 against the
model's 45.7 (z -3.50, -23.9% flat) while the rule's other 174 landed 122
against 121.3 (z +0.11); a same-day random draw did as badly 5% of the time
(12% on 8 Dec). The 8 Dec note named "the group chosen by the most legs at
75%+" as a builder variant for when the row comes due, since the shortfall sat
in chosen 65-75% legs and 75%+ legs landed on the model chosen or not.

This session built that idea in its deterministic form before any group
replay: `CARD_CHOOSE_BY = "min"`, the admitted group whose weakest leg the
model rates highest, the combined chance breaking ties (`m7pickmin`). Then it
read whether the variant chooses differently from live at all.

## It does not

| read | live | `m7pickmin` |
|---|---|---|
| pool, first price, 29 Oct to 11 Dec (44 days) | 31 groups, 13 won v 12.82, 93 legs | identical: 0 days differ |
| pool, last pre-start price | 24 groups, 11 won v 10.13, 72 legs | identical: 0 days differ |
| football-data 2025-26 (43 days) | 49 groups, 23 won v 20.11, return 1.156 | 49 groups, 23 won v 19.85, return 1.183; +0.06 units a day, no day worse, 149 legs |
| football-data 2026-27 (7 days) | 7 groups, 4 won | identical |

On the pool, 20 days had four or more admitted legs and a group, so there was
a choice to make (2 Dec: eight admitted, 64% to 82%; 5 Dec: sixteen, 61% to
89%). On every one the maximin group was live's group. On football-data a
handful of 2025-26 days swapped a leg for one at a slightly longer price, the
same wins either way. Pool reads from `tools/card_replay.py` run in this
session on the committed archive; football-data from the Card legs history
run on #753 (12 Dec, 04:49 UTC).

## Why

A Card 2x needs 2.00 to 3.00 combined from 3-5 legs priced 1.15 to 1.90. The
product of the model's chances is largest at three legs just over 2.00, and
the legs that maximise it are already the ones the model rates highest that
can reach the price: a weaker leg enters only when the stronger ones are too
short to make 2.00 together, and then the maximin group needs it too. The
efficiency ranking (`log p / log odds`) that feeds the search keeps the same
legs at the top. So the live builder is, in practice, already a maximin
builder.

## What this settles

Row 20's shortfall is not the builder chasing the legs furthest over their
price: it takes the model's strongest legs that make 2.00, and those are the
legs landing under the model. What is left to test is which legs are
admitted (the leg rule's rows: `m7near5`, `m7near10`, `m7floor130`, the
opposition floors), choosing on another chance (`m7pickfair`, `m7pickhalf`,
already on the table), or the days. A builder variant for row 20 has to
change the choice set to be worth a row, for example the group drawn at
random among those reaching 2x (the 8 Dec note's other idea), which reads as
noise unless the sample is large; "most legs at 75%+" is live.

## Not changed

Nothing shipped in code: `m7pickmin` was built, read and taken out again
(Rule 10, an identical variant only adds a row that can never pass the pool
gate). `CARD_CHOOSE_BY` stays "model", `CARD_RULE` 14, every record and page
as they were.
