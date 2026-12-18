# The Card held as first published, read against the record (18 Dec 2026)

Build session, 18 Dec 08:34 London. The 18 Dec review (#820) listed 19 Card
groups the page published and then withdrew in 14 days, against 9 it staked.
The two hold rows of the decisions table read the withdrawn groups alone
("8 of 21 won v 8.55 expected"; `hold1` 0 of 3). Neither says what the Card
would have returned had the page held every group as it first showed it,
which is the question a reader who backs a group when it appears is living
with, and the one a hold rule would answer. The pool replay cannot read it:
it prices each leg once, so a held pick never fails there
(`tools/card_hold_replay.py`).

## How it is read

`card_review_post.held_published(doc)`: from a day's publication log
(`groupings-archive/published/<day>.json`), the page-built Card groups in the
order first seen, each at its first snapshot (price, stake, chance), a group
sharing a pick with one already held left out (the page never builds two
groups on one pick, so a replacement drops out), up to `HOLDPUB_MAX` (3) a day.
`held_published_tally` settles both sides on the results ledger
(`shown_results`, as the withdrawn line does), from `WITHDRAWN_FROM` (26 Nov)
to the day before, and pairs them by day at the page's stakes; a day with an
unsettled group on either side is left out of the pairing.

## The first read (ledger and archive at 18 Dec)

| 26 Nov to 17 Dec | groups | won | expected | staked | return |
|---|---|---|---|---|---|
| held as first published | 25 | 6 | 10.27 | 50 | -40.0% |
| the record (staked groups) | 18 | 2 | 7.38 | 36 | -69.2% |

Held v the record: +0.35 units a day over 14 settled days, day-resampled
p(worse) 0.27. The record's 18 groups and results match `groupings-record.json`
`days` exactly. Both sides land well under their expected wins, so holding
would not have made the Card pay; it would have lost less. The withdrawn
groups' own row (8 of 21 v 8.55) says the same from the other side: the
groups the re-check removed landed about as priced, the ones it kept did not.

## The decision, named before it is read

Row 10c, "The Card held as first published (`holdpub`)": **due** at 30+
settled held groups, ahead of the record at the page's stakes with a
day-resampled p(worse) of 0.30 or under. It goes to Douglas: it changes when
the Card withdraws a group, a rule the pool replay cannot test. Under 30
settled it waits. 18 Dec: 25 settled, ahead, p 0.27: waiting.

## What did not change

No Card rule, constant or model (`CARD_RULE` 14). The record is read, never
fitted (Rule 1). `tools/card_review_post.py` (`HOLDPUB_*`, `held_published`,
`held_published_tally`, the row), `tests/test_review_holdpub.py`.
