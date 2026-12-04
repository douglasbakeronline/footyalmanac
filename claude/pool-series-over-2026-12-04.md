# Decided-series game 3s left out of the pool reads (4 Dec 2026)

## What was wrong

The 4 Dec nightly Card review (#657) named Major League Soccer as the competition most often unpriced on started days (2 legs) in its "Legs kept off by a missing price" section. Both were never played: Nashville v FC Cincinnati and Vancouver Whitecaps v Real Salt Lake on 3 Dec (01:00 and 02:00 UTC), best-of-three game 3s of series that had already ended 2-0.

The 30 Nov fix (`build.decided_series`, `claude/mls-series-over-2026-11-30.md`) drops such a game from the board and names it in `current/series-over.json`, which `daylist.pinned` reads. But the pool had written the rows on 30 Nov 00:51 UTC, before the series ended, and `groupings.pool_rows` (the one reader behind `card_funnel`, `card_replay`, `price_timing`, `ledger` and `scale`) did not read the file. No source priced a game that would not be played, so the funnel counted them as Card legs lost to a missing price.

## The fix

`groupings.pool_rows(over=)` leaves out a football row whose `f|league|date|home|away` key is in `current/series-over.json` (`groupings.series_over`, same keys as `daylist.series_over`). Nothing in the archive changes.

## The numbers (pool to 7 Dec, read 4 Dec)

- Rows: 5,789 to 5,786. The three left out: Nashville v FC Cincinnati (68%, reserve), Vancouver Whitecaps v Real Salt Lake (68%, reserve), Inter Miami v Columbus Crew (48%, mult only). All estimate-only, so the Card replay, the price-timing read and the ledger's prices are unchanged.
- Price gaps from 20 Nov: 15 legs (4 on started days) to 13 (2). Football started-day gaps 2 to 0; MLS leaves "most often unpriced". What is left on started days: Top 14 (rugby) 1, Quito Open (tennis) 1.
- So for the Card the missing-price lever is smaller than the review said: two lost legs in a fortnight, on two days.

## Not changed

Any Card rule (`CARD_RULE` 14), the board, the list, the record. A game 3 a series still needed (1-1) is untouched; `decided_series` only names 2-0 series.
