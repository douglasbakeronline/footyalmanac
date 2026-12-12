# Withdrawn Card groups on the Bets scoreboard (12 Dec 2026)

## What

The Bets tab's More numbers table gains a row: **Shown, then withdrawn before
the first start (from 26 Nov), not in the record**, with won of settled and the
return at the page's stakes and the last price the page showed.

`groupings.withdrawn_record()` writes it to `groupings-record.json` as
`cardWithdrawn` (groups, settled, won, expected, unitsStaked, unitsReturned,
from). It calls the nightly review's own reader
(`tools/card_review_post.withdrawn_tally`) on the committed results ledger, so
the page and the review never disagree. `groupings.py` runs before `ledger.py`
in a build, so it reads the previous build's ledger: a result can reach the
row one build late.

## Why

The re-check withdraws a published group when a pick leaves the rule (mostly
the value demand re-read at a later price). The record rightly never grades
it, but a reader who backed it at a briefing still holds the bet. The nightly
review has printed these since 28 Nov; the page named only the day's own
withdrawals (`cardWithdrawnHtml`), never the running tally. The site's claim is
honest confidence, so the scoreboard should not leave out groups it showed.

## The numbers at 12 Dec (committed archive and ledger)

12 withdrawn groups from 26 Nov, 10 settled: 3 won v 4.03 expected, 20 units
staked, 14.18 returned (-29%). Beside them the live rule's own record: rule 14
2 of 18 won, -72% at the page's stakes. The withdrawn groups did no better
than the ones kept, so this is not evidence for a hold band (the review's
`hold1` row stays the place for that, Douglas's call).

## Not changed

The record, every tally above the row, `CARD_RULE` 14, the re-check, any
model. Display only. Tests: `tests/test_card_withdrawn_record.py`.
