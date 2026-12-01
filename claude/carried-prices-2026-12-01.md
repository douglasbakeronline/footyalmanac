# Carried price copies told from late prices (1 Dec 2026)

## The gap

API-Football's Pro plan lapsed on 30 Nov at about 19:55 UTC
(`claude/af-plan-lapse-2026-12-01.md`). `odds.af_odds_day` keeps the last
copy when the feed answers nothing, so every build since has priced football
legs from copies read before the lapse. The legs carry the copy's read time
(`pricedAt`, the cache file's write time, since 26 Oct), but the pool archive
and the archived Card legs stamped their last price with the build's own
time (`lastAt`). A copy read on 30 Nov at 17:00 and written again by the
1 Dec 07:40 build looked like a price taken on 1 Dec.

That matters for the Card in two places:

- `tools/price_timing.py`'s first-v-last read, behind the Bets tab's "Place
  once" habit (`page_read`, by sport since 29 Nov) and the nightly review's
  Price timing section. A carried copy is the first price again, so every
  lapsed leg read as "no move" and pulled the read towards nothing.
- `lastLead`, how close to the start the last price sat: a carried copy read
  as minutes before the start when it was a day or more old.

On the committed pool at 1 Dec, 62 football legs had a last price written
after 30 Nov 20:00 UTC; 30 of them equal their first price exactly, the
shape of a carried copy. Rows before 1 Dec have no read time for the last
price, so the past cannot be told apart; the fix counts from today.

## What changed

- `groupings.archive_pool` and `update_closing` write `lastPricedAt` beside
  `lastAt`: the leg's own `pricedAt` when the last price was taken. `lastAt`
  is unchanged (the build that wrote it).
- `tools/price_timing.py`: `first_read_at` (the `priced` block's `pricedAt`,
  else the row's), `last_read_at` (`lastPricedAt`, else `lastAt`) and
  `is_carried` (a last read no later than the first). `legs(carried=)` leaves
  carried legs out of every table and `report` counts them (`carried`,
  `carriedBySport`); `last_lead` reads the price's time.
- The nightly Card review prints a "left out: N leg(s) whose last price is
  the first copy carried forward" line under Price timing.
- `ledger.py`'s pool last price takes `lastPricedAt` as its time when present.

## Not changed

No Card rule, no model, no record. The Card's own build still reads each
leg at the price on file; whether the Card should refuse a leg whose price
copy is old (it re-checks groups on stale copies during a lapse) is a rule
question, left open: the page already marks a read over two hours old as
stale on every open leg (`ogRead`). `card_replay.py --closing` reads a
carried last price as the first price, which is what it is, so it was left.

## Roll back

`git revert` the merge. `lastPricedAt` is then left in the archives and read
by nothing.
