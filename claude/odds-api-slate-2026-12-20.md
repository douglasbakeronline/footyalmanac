# What an Odds API slate held for the legs it left unpriced (20 Dec 2026)

## The read

The 20 Dec 01:05 UTC build (run 50561868916) left 16 Card-reachable legs of
the other sports unpriced, 15 of them NBA, 8 within 24h of the start (Miami
Heat v Sacramento Kings 86%, New Orleans Pelicans v San Antonio Spurs 83%,
San Antonio Spurs v Milwaukee Bucks 90% two days out). Every NBA leg read
"UK slate read": The Odds API's `basketball_nba` slate had been read for it
and priced nothing.

The other sources that night: ESPN nba 0/20 (its DraftKings line comes near
the start), Pinnacle not listing tomorrow's NBA games yet (its NBA events
were the night's), SportsGameOdds spent for December (#849, back 1 Jan
2027), API-Sports "game listed, no price yet".

The pool from 10 Nov, NBA rows by first price source: ESPN 126, SportsGameOdds
94, estimate 23, The Odds API 16, API-Sports 4, Pinnacle 1. College
basketball: The Odds API 541. So The Odds API's UK slate prices college
basketball freely and the NBA almost never, and "UK slate read" could not
say why: the game not on the slate, or on it with no UK book's price.

## What changed

Log only. `groupings.price_odds_api` now records:

- each slate read (bought or cached, not the football fallback) as
  `slates[key]` = games, games with an h2h price, the first and last priced
  start (`odds_api_slate`), printed as "Odds API slates:" (and "(list pass)"
  for the list's UK-books pass, `odds_api_slate_line`);
- on each unpriced leg, `ukSlate`: `noPrice` (listed, no price),
  `notListed` (not on the slate, or a guessed key whose event list lacks it),
  `listed` (priced, but at no UK book, list pass only).

"Card unpriced, other sports:" reads it: "UK slate read: listed, no price
yet" or "UK slate read: not listed".

## What the next read decides

- NBA legs `noPrice` with the slate's priced games ending before them: the
  UK books price the NBA only on the day. The lever is a US region read for
  the NBA (one more credit a slate; the month had 262 left on 20 Dec), worth
  pre-registering only if the Card's NBA legs are going unpriced at
  publication time, not just a day out.
- `notListed`: a spelling or a key; name it from the slate.

Not changed: no Card rule (`CARD_RULE` 14), no price source, no credit spent.
`ukSlate` is not in the pool (`POOL_KEYS`): a first-written value would
mislead.
