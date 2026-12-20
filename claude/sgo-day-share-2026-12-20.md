# SportsGameOdds: the daily share is a day's, and the Card's NBA first (20 Dec 2026)

## What was wrong

`free_prices.price_sgo` spends SportsGameOdds' free allowance (`SGO_MONTH`,
2,400 objects a month) from "an even daily share", but the share was compared
with one build's spend (`rep["objects"]`), not the day's. Every build that
found a league's cache older than `SGO_TTL` (6h) spent a full share again, and
the league with the most Daily List games went first, so college basketball
(100 objects a call, `limit` 100, never on the Card: `CARD_SPORTS_OFF`) came
before the NBA (about 33).

The 19 Dec 23:50 UTC build: `sgo: ... calls 0, objects 0, monthObjects 2446`,
the month spent with twelve days left. The same build: `espn: nba 3/22`,
"Card unpriced, other sports: 16 (nba 15, rugby 1)", every NBA game from
20 Dec evening to 22 Dec unpriced.

## What SGO had been worth to the Card

From the pool, the first real price of each NBA and college basketball row,
December: SGO first priced 47 NBA rows (15 to 20 Dec almost all of them) and
about 230 college rows. NBA legs at 60%+ from 10 Nov (207 legs): first priced
by ESPN 103, SGO 78, API-Sports 3, The Odds API 4; 11 never priced; median
lead on the start 29 hours, none under 12. The rows for 21 and 22 Dec: 15
NBA, none priced. The NBA is the Card's second sport (39 legs clear of every
condition in the 5 to 19 Dec funnel, football 48).

## The change

- The day's spend is kept in `sgo-ledger.json` (`days`, today only, UTC);
  the share is `(SGO_MONTH - spent before today) / days left`.
- A call asks for no more objects than the day has left (`limit` =
  min(100, room)); no room, no call (`sgoSkipped`).
- Leagues of a sport the Card takes go first, then the most Daily List games.
- The log line adds `dayObjects` and `dayShare`.

About 77 objects a day in a 31-day month: the NBA slate first, college
basketball the rest. College basketball list picks still have ESPN's line.

## What it does not do

December's allowance is spent; this changes nothing before 1 Jan 2027. No
price reaches a model; no Card rule touched (`CARD_RULE` stays 14).

Tests: `tests/test_free_prices.py` `SgoDayShare` (four). Roll back: revert
the commit.
