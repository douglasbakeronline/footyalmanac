# A moved fixture keeps its earlier copy's price in the pool replay (6 Dec 2026)

## What was wrong

`groupings.pool_rows` (13 Nov 2026) keeps one pool row a fixture: the copy of
its latest placement. When the source moves a match a day and the build
writes the new day's copy before any bookmaker prices it again, that latest
copy holds only the model's estimate, and the earlier copy's real price is
dropped with the earlier row. The replay (`tools/card_replay.pool_legs`) then
leaves the leg out as "estimate only".

The case: Laura Pigossi v Tatjana Maria, Quito Open round 2, a leg of the
2 Dec Card 2x (two units, priced 1.25 at Pinnacle at 08:55 UTC on 2 Dec,
last 1.28). Rain moved it to 3 Dec; the 3 Dec pool copy was written at 00:45
as an estimate. The record settled the leg (lost, 6-4 6-2), but the 6 Dec
review's Fidelity block read it as "in the pool, no result on file yet" and
could not rebuild the group.

## The fix

When the kept copy carries no real price, it takes the `priced` block of the
latest earlier copy of the same fixture that has one (`pricedFrom`: that
copy's file date), and that copy's last pre-start price when it has none of
its own (`groupings._row_price`, `_carry_price`). A bookmaker's price for the
match is the same whichever day the board placed it on, and was taken before
the start. A rematch (different ids, or starts more than `POOL_MOVE_DAYS`
apart) is a separate cluster and never lends a price. Nothing in the archive
is changed.

## Numbers (pool 30 Oct to 6 Dec)

- Kept copies that were estimates while an earlier copy of the same fixture
  was priced: 2 of 5,918 rows (Pigossi v Maria, tennis, 2 to 3 Dec; ABB v
  Real Tomayapo, football, 27 to 28 Nov).
- `pool_legs` "estimate only" 2,017 to 2,015; both legs now settle (Maria
  lost at 1.25, ABB won 1-0 at 1.80).
- Small: no Card variant's standing moves on two legs. The point is that a
  staked Card leg is replayable, so the Fidelity line no longer has to
  explain it away.

## Tests

`tests/test_pool_rows.py` `PriceCarried`: the estimate copy takes the earlier
price and last price and stays on its latest day; a top-level price is
carried as a block; a copy with its own price keeps it; no priced copy stays
an estimate; a rematch never lends a price.
