# SportsGameOdds refused every build from 1 Dec: a 429 now pauses it (5 Dec 2026)

Build session, 5 Dec 2026 (21:17 London slot, run 16:34 UTC).

## What the logs showed

Every deploy build from 1 Dec 11:05 UTC to 5 Dec 16:05 UTC (eight sampled
across the 100 latest runs, and the last ten in a row) printed

    sgo: matched 0, legs 55-157, calls 0, objects 0, monthObjects 100
    price errors: sgo NCAAB: HTTP 429 Too Many Requests: {"success":false,"error":"Rate limit exceeded"}; sgo NBA: HTTP 429 ...

The last build to match anything from SportsGameOdds was 1 Dec 00:50 UTC
(42 legs, from a cached read; NBA already refused). December's ledger stood at
100 objects, far under `SGO_MONTH` (2,400), so the refusal is SportsGameOdds'
own limit on the free plan, not the build's allowance. The build still asked
twice a build (NBA and NCAAB), about 14 refused calls a day, and the
diagnostic `sample` showed a cached NBA event from 17 Nov.

Nothing on the Card was lost to it: ESPN prices the NBA and college
basketball itself, and the funnel's price-gap read on the 5 Dec review has
3 NBA legs unpriced, all still to come (56h+ out, a lead-time gap in the free
feeds).

## What changed

- `free_prices.price_sgo`: an `HTTP 429` sets `pausedUntil` in
  `sgo-ledger.json` to now plus `SGO_PAUSE_H` (24h) and the other leagues are
  not asked that build; while paused, no call is made (a league with a fresh
  cached copy still matches from it). The pause is dropped once its time
  passes, and outlives a month turning.
- The build log's "prices:" line ends "sgo: ..., paused until <UTC>"
  (`groupings.price_source_line`), so a refused source is told apart from one
  with nothing to price.
- Tests: `tests/test_free_prices.py` `SgoRateLimit` (one refused call, the
  pause written and printed; no call while paused, a call and a match after;
  the pause across a month).

## What to watch

The next build should print "sgo: ... paused until 2026-12-06T..Z" and one
`sgo NBA: HTTP 429` error, then no SportsGameOdds error until the pause ends.
If it still refuses after several pauses, the free plan is spent or changed:
read SportsGameOdds' account page (Douglas's) before removing the key. Not
changed: any other source, any price, pick or Card rule.
