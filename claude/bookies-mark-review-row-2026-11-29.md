# The Bookies mark's 30 Nov re-read, in the review's decisions table (29 Nov 2026)

Build session, 29 Nov 03:17 London slot. `claude/bookies-mark-2026-11-20.md`
asked for one thing at the 30 Nov review: re-run `tools/market_gap.py`, and
"if marked picks stop landing under the model, the mark goes". It was the one
item on the review agenda (`claude/card-review-agenda-2026-11-30.md`, section
3) that nothing in the nightly issue printed.

## What changed

The nightly Card review's decisions table has an eleventh row, **The Bookies
mark** (`card_review_post.decisions_section(bookies=)`, the tally from
`bookies_tally`, which reads `market_gap.warned` on `results-ledger.json.gz`):
marked picks (the model 10+ points above the bookmakers' fair chance, the
page's `BOOK_GAP`), landed against the model and the bookmakers, with z
against the model. Before 30 Nov the status is waiting; from 30 Nov it is
**fired** when marked picks land at or above the model (the mark goes, the
next session acts, display only) and "reviewed, stays" otherwise. No ledger,
no row.

## The read at 29 Nov (ledger first price, settled priced picks at 60%+)

| | picks | landed | model | bookmakers |
|---|---|---|---|---|
| Bookies mark (10+ above) | 357 | 54.1% | 72.3% | 54.0% |
| The rest | 1,792 | 74.8% | 72.2% | 74.1% |

z -7.7 against the model. Marked picks land at the bookmakers' rate, as on
20 Nov (193 picks, 51% v 71% v 53%). The mark stays. By sport, marked college
basketball is 123 picks at 15+ above, 45.5% landed; football's 15+ band (44)
lands 56.8% v 67.8%.

The note's next step, a model-above-market veto on the Daily 2x and List
card, was replayed on 28 Nov and rejected (`claude/list-card-nobookies-2026-11-28.md`):
the marked picks those slips take land above their price. The Card already
vetoes them under rule 14's value demand.

## Not changed

The mark, `BOOK_GAP`, any card, any model, the record. A tally, nothing fitted
(Rule 1).
