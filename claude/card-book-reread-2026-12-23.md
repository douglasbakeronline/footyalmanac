# Which book to write the Card for: re-read at 23 Dec 2026

HQ planner task (2026-12-22), a repeat of the 10, 13 and 17 Nov notes
(`card-book-2026-11-10.md`, `card-book-paired-2026-11-13.md`,
`card-book-over-time-2026-11-17.md`, `card-book-reread-2026-11-17.md`). Same
tool (`tools/price_timing.py`, `book_vs`, `book_weekly`), pool legs under the
live Card rule to 23 Dec, 664 legs. Live record used to locate the gap only;
nothing fitted.

## Against the average (all legs each book priced)

| book | legs | v average | best on |
|---|---|---|---|
| Bet365 | 356 | +0.22% | 69% |
| William Hill | 348 | -0.06% | 53% |
| Betfair | 339 | -0.84% | 38% |
| BetVictor | 290 | -1.64% | 10% |

(Paddy Power, Sky Bet, 888sport: 17 to 22 legs, NBA and tennis, too few.)

## Paired with William Hill (the picks both priced, day-resampled)

| v William Hill | first price | last pre-start price | settled singles, Hill v book |
|---|---|---|---|
| Bet365 | 305 picks, +0.36%, p 0.001 | 453, +0.72%, p 0.000 | -3.16% v -2.73% (301) |
| Betfair | 309, -0.77%, p 1.00 | 400, -0.51%, p 1.00 | -3.08% v -3.85% |
| BetVictor | 278, -1.63%, p 1.00 | 462, -1.02%, p 1.00 | -5.86% v -7.35% |
| best UK price | 344, +1.21%, p 0.000 | 468, +1.36%, p 0.000 | -3.36% v -2.09% |

Bet365 weekly against Hill: ahead in 7 of 9 weeks, but the lead has shrunk
from +1.1 to +1.4% a pick (mid-Nov) to +0.36% over the whole span, and was
-0.08% to +0.0% in W48 and W49. A three-pick group at Bet365 pays about 1.1%
more at the first price, 2.2% at the last. Best UK price beats Hill by 1.21
points a pick (first) and 1.36 (last): under the 2-point bar, so nothing is
added to the Bets page.

## Read

Bet365 is still the only book ahead of Hill and the gain is real but small and
shrinking (was +1.1% a pick on 102 paired in November, now +0.36% on 305).
That is a price difference of about a third of a point a pick, not a clear
winner. Betfair and BetVictor are behind Hill in every week. Hill is second.

## Not changed

`CARD_BOOK` stays William Hill: the book Douglas bets at, a display preference
(`CARD_BOOK` is not a filter) and his call; the Hill chips and the `listAtBook`
record key on the same constant. The 10 Nov re-check rule (change only if the
other book is 1 point or more longer, paired) is no longer met by Bet365
(+0.36%). Best price v Hill under 2 points. Write-up only, no code change.
