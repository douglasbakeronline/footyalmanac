# The Odds API as the football fallback for Card legs (1 Dec 2026)

Build session, 1 Dec 15:17 London.

## Why now

`claude/football-card-unpriced-2026-11-20.md` and
`claude/card-unpriced-near-2026-11-23.md` left one trigger for a second
football price source: Card-reachable football legs still unpriced within
24 hours of the start on two or more days in a week. On 23 Nov the count was
nil; every leg named then was priced by API-Football before kick-off.

That changed on 30 Nov. API-Football's Pro plan lapsed at about 19:55 UTC
(`claude/af-plan-lapse-2026-12-01.md`) and every build since has run on its
last copy: "API-Football odds 2026-12-05: nothing returned, no copy on file".
The 11:05 UTC build on 1 Dec named a near leg for the first time:

    football Card unpriced: 2 (1 within 24h of the start): 2026-12-01 League One (England):
    Leyton Orient v Peterborough United (61%, 8h out); 2026-12-02 División Profesional (Bolivia) ...

The free feeds that were meant to fill the gap do not: Matchbook has no
secrets set and Betfair's login is refused from GitHub's runners. So until the
plan is renewed, every weekend fixture without a football-data.co.uk price
reaches the Card's rule with an estimate, and the Card refuses estimates. One
day of the trigger has fired; the lapse makes the second near-certain, so the
fallback is built now rather than after a weekend of empty Card days.

## The change

- `groupings.ODDS_API_FOOTBALL`: The Odds API soccer key for 40 of the Card's
  core leagues (every key a core league; `tests/test_odds_api_football.py`).
- `groupings.football_odds_wanted(l, now)`: a football leg the pass may spend
  on is one `card_reach` admits, unpriced after every other source, starting
  within `CARD_UNPRICED_NEAR_H` (24) hours and not started: exactly the legs
  the 23 Nov trigger counts.
- `price_odds_api(..., football=True)`, run in `groupings.price` after the free
  feeds, so a credit is spent only on a real gap. One credit a league slate,
  inside the same ledger, `ODDS_API_DAY` / `ODDS_API_MONTH` caps and
  `ODDS_API_FLOOR`, cached `ODDS_API_TTL` (4h). The leg takes the UK average,
  the best price and book, every UK book's price (`bookOdds`, so William Hill
  shows), the opposition and the draw.
- A key the free `/sports` list does not show as active is never called; an
  event is matched on both names and a kick-off within 6 hours, so a wrong key
  prices nothing. Legs in a league with no active key are named in the report
  (`oddsApiFootball.noKey`), and the build log's "prices:" line gains
  `oddsApiFootball`.

## What it costs

On an ordinary day the near count is 0, so it spends nothing. During the
lapse, about one to four league slates a day (England's lower leagues,
Spain, Italy, Brazil). It shares the day cap with the tennis and US passes and
runs before the Daily List's UK-books pass, which stops at `LIST_BOOK_DAY`
(9 of 15), so a heavy football day can leave fewer list picks with a Hill
mark. The list never sees a price either way.

## What to check on the first CI builds

- The "prices:" line: `oddsApiFootball: matched n, legs m, calls c`. With
  `legs` above 0 and `matched` 0, read `noKey` (a key name to correct) or the
  event names (a spelling for `same`).
- "football Card unpriced: n (k within 24h)": `k` should fall to 0 on builds
  where the fallback found the games.

## Not changed

Any Card rule (`CARD_RULE` 14), the model, the Daily List, the record. The
Odds API prices only the leg; a price still only vetoes.
