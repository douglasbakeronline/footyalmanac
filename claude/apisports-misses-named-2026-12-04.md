# API-Sports misses named in the build log (4 Dec 2026)

Build session, 4 Dec 2026 (afternoon). No Card rule touched; `CARD_RULE` stays 14.

## What the 3 Dec note asked for, and what Friday's build said

`claude/card-unpriced-other-sports-2026-12-03.md` said the weekend's rugby
legs should leave "Card unpriced, other sports" on Friday's builds, once
API-Sports' free plan (`AS_AHEAD` 1) reached 5 Dec. On the 4 Dec 16:22 UTC
build six of the eleven 5 Dec rugby games were priced by API-Sports
(Sharks v Stormers, Perpignan v Clermont, Castres v Lyon, Saracens v
Northampton, Glasgow v Benetton, Zebre v Munster) and five were not, all
Card-reachable at rugby's 60% floor, four within 24h:

| game | model |
|---|---|
| Stade Toulousain v Racing 92 | 89% |
| Gloucester Rugby v Newcastle Falcons | 94% |
| Cardiff Blues v Ulster | 70% |
| Montpellier Herault v La Rochelle | 78% |
| Pau v Stade Francais Paris | 74% |

The summary read `apiSports: matched 9, legs 14, calls 0`: every day's
games list was cached, so the five were not a cap or an error. The pool
archive shows the same clubs missing before (28 Nov: La Rochelle, Pau,
Racing 92, Bordeaux Begles, Bayonne and Lyon v Stade Toulousain went to
PinnWire or stayed estimates while Stade Francais, Castres and Clermont
priced from API-Sports). The likely cause is spelling (ESPN's "Stade
Toulousain", "Newcastle Falcons", "Cardiff Blues" against API-Sports' own
names), but the sandbox has no API-Sports key, and a guessed alias is worse
than a miss (Rule 6).

## What changed

- `groupings._as_miss`: each API-Sports leg no game matched is kept with the
  number of games its days listed, the games sharing one of its names or
  starting within the hour of it (`near`), whether both names matched a game
  three hours or more away (`why` "kickoff"), and whether the Card could take
  it (`card_reach_other`). Card-reachable first, up to `NOFIXTURE_KEEP`, in
  `groupings.json` `sources.apiSports.noGame` / `noGameN`.
- `apisports_miss_line`: the build log's "apiSports noGame:" line. "0 games"
  means the day was not read (cap or error), not a spelling.

Log and report only: no price, leg, rule or record changes.

## What to read next

The next CI build prints the line. Each "near" game that is plainly the same
fixture under another spelling earns an alias in the API-Sports match (both
names and the kick-off must still agree); a leg with no near game is a game
API-Sports does not list.

## The first read (4 Dec 16:48 UTC build) and what followed

`apiSports noGame: 4`, 71 rugby games listed for 5 Dec:

- URC: Cardiff Blues v Ulster beside **Cardiff Rugby v Ulster 15:00**.
- Top 14: Pau v Stade Francais Paris beside **Section Paloise v Stade
  Francais Paris 20:00**.
- Premiership: Gloucester Rugby v Newcastle Falcons and Top 14: Montpellier
  Herault v La Rochelle beside games that only shared the hour: the four
  places in `near` filled with same-time games before any that shared a name.
- Stade Toulousain v Racing 92 was not named: it matched a game whose odds
  list was empty, a case the first line left out.

Shipped the same afternoon (second release): `AS_SPELLINGS` (Cardiff Blues
-> Cardiff Rugby, Pau -> Section Paloise; normalised and exact, the kick-off
still within three hours) read by `as_same` in the match and in `_as_miss`;
games sharing a name listed before games sharing only the hour; a matched
game with no match-winner price named as "game listed, no price yet"
(`why` "noOdds"). Gloucester, Newcastle and La Rochelle wait for the next
read; each spelling goes in only beside its game.

## The second read (4 Dec 17:23 UTC build) and the third release

`apiSports: matched 6, legs 14, calls 7`: Cardiff Blues v Ulster priced, and
Pau v Stade Francais Paris matched its game. The line named:

- Gloucester Rugby v Newcastle Falcons beside **Gloucester v Newcastle Red
  Bulls 15:00** (the Falcons' name since 2025), Montpellier Herault v La
  Rochelle beside **Montpellier v Stade Rochelais 15:35**: both in
  `AS_SPELLINGS` now.
- Six games "listed, no price yet", four of which (Glasgow v Benetton, Zebre
  v Munster, Castres v Lyon, Saracens v Northampton) had priced from
  API-Sports at 01:05 that day. The games list was re-read past its four
  hours, each odds list came back empty, and the empty copy replaced the
  priced one, so the build sent them back to estimates. API-Football's
  one-fixture prices carry a copy only when the feed gives no answer
  (`_odds_for`); here the feed answered with nothing.

`price_api_sports` now keeps the last priced odds copy when an odds read
comes back empty, up to `ODDS_CARRY_MAX` (36h), stamped with its own read
time (`pricedAt`, so the page marks it stale and `price_timing.is_carried`
leaves it out of the first-v-last read), counted as `carried` in the
"prices:" line. A fresh non-empty answer always replaces it.

What to read next: Saturday's early builds should show the Glasgow, Zebre,
Castres and Saracens legs priced again once API-Sports answers with prices,
Gloucester and Montpellier priced, and "apiSports noGame:" down to games
with no price yet.

## 5 Dec 2026: "no price yet" says why

The 03:37 UTC build of 5 Dec still had Stade Toulousain v Racing 92 (89%,
Card-reachable, 10h out) and Montpellier Herault v La Rochelle (78%, 12h
out) unpriced from every source: API-Sports listed both games ("game
listed, no price yet"), Pinnacle had no Top 14 event near either, and The
Odds API's active union keys were the NRL and the Six Nations only. The
line could not say whether API-Sports' odds answer was empty or carried
bookmakers under a bet `AS_BETS` does not read ("Home/Away", "Match
Winner", "3Way Result", "Moneyline", "Winner"), and only the second is
ours to fix.

`_as_no_price` now tells them apart on every such leg: "(no bookmaker lists
it yet)" for an empty answer, or "(n bookmaker(s), no match-winner bet;
bets: ...)" with the bet names seen, also in `groupings.json`
`apiSports.noGame` (`odds`, `books`, `bets`). What to read next: if a
rugby leg shows bets with a match-winner market under another name, add
that name to `AS_BETS` with a test; if it says no bookmaker, the supply is
API-Sports' and nothing in the build will price it.
