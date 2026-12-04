# API-Sports allowance spent: every rugby leg back to estimates (4 Dec 2026, evening)

## What the log showed

The 16:34 session's watch item was the weekend rugby on API-Sports. The
"prices:" line's `apiSports` part, build by build on 4 Dec (UTC):

| Build | matched | legs | calls |
|---|---|---|---|
| 01:05 to 16:22 (ten builds) | 9 | 14 | 0 to 12 |
| 17:11 (#663) | 6 | 14 | 7 |
| 17:28 (#664) | 6 | 14 | 0 |
| 19:41 | 0 | 14 | 0 |
| 19:56 | 0 | 11 | 0 |

On the 19:56 build every one of the eleven 5 Dec rugby legs read "0 games"
in "apiSports noGame:", Glasgow v Benetton (92%) and Zebre v Munster (72%)
among them, which had priced all day. "Card unpriced, other sports" named six
rugby legs, four within 24h of the start (Stade Toulousain v Racing 92 89%,
Gloucester v Newcastle 94%, Cardiff v Ulster 70%, Montpellier v La Rochelle
78%).

## Why

`price_api_sports` spends at most `AS_DAY` (85) calls a UK day per product.
With eleven games re-reading their odds every 90 minutes (`AS_ODDS_TTL`) on
every build, the scheduled ones and the push builds of three merges, the
rugby allowance ran out in the evening. A call over the allowance returned
nothing; a games list not read was treated as an empty day, so no game was
found and the carried odds copy kept since the afternoon (#664) was never
reached. The four-hour games cache had expired, so even a game matched an
hour earlier was lost. The log cannot show the skip directly: `skipped` was
counted but not printed.

## What changed

- A call not made (allowance spent) or failed (exception or an error reply)
  serves the last cached copy up to `ODDS_CARRY_MAX` (36h), games list and
  odds alike, counted in `carried`; the price keeps its own read time
  (`pricedAt`), so the page marks it stale as it does any old read.
- Card-reachable legs (`card_reach_other`) spend the allowance first, then
  by start time (was start time alone, so the 10:00 games went first).
- A game more than `AS_FAR_H` (12) hours from its start re-reads its odds
  every `AS_ODDS_TTL_FAR` (4h); nearer, every 90 minutes as before. A
  Saturday game read from Thursday evening had been asked about 15 times
  before the day began.
- The "prices:" line prints `skipped`; a leg whose day was not read and had
  no copy says "day not read (allowance spent or error, no copy kept)" in
  "apiSports noGame:", not "0 games".

Tests: `tests/test_apisports_miss.py` `AllowanceSpent` (spent allowance
serves the copy, nothing past the carry limit, a failed call serves the
copy, Card-reachable legs first, the far TTL); the two `CarryLastPrice`
tests age their copies past the far TTL.

## Not changed

Any Card rule (`CARD_RULE` 14), `AS_DAY`, the model, the record, football's
own pricing. `sports_check.py` shares the allowance and was left as it is
(one call a product a date).

## What the next build should print

`apiSports: ... skipped N, carried M` while the allowance is spent (until
00:00 UK), with the 5 Dec rugby legs priced from their last copies; after
midnight a fresh allowance, spent on the Card-reachable games first.
