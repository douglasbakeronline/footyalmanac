# Card-grade legs of the other sports left unpriced, now named in the log (3 Dec 2026)

Build session, 3 Dec 2026 (evening). No Card rule touched; `CARD_RULE` stays 14.

## What was missing

The build log's price lines told a session about football alone: "football
Card unpriced: N" (`card_unpriced`, 20 Nov) counts Card-reachable football
legs no source priced. Tennis, rugby and the NBA, the Card's other sports
under rule 14, had no such line, and two parts of the "prices:" summary hid
what they did:

- `espn:` printed nothing on every build: `price_espn` reports per sport
  (`{"nba": {"matched", "legs"}}`) and the summary read only flat keys.
- The Odds API's `skipped` (keys the day's cap left unread) and `noKey`
  (tennis tournaments and rugby competitions with no key) were in
  `groupings.json` but never in the log.

## The numbers (pool archive, 19 Nov to 3 Dec, rule 14's floors)

| sport | Card-reachable legs | still an estimate at the start |
|---|---|---|
| NBA (60%+) | 84 | 0 |
| tennis (75%+) | 24 | 6 (Argentina Open and Quito Open WTA 125 rounds, a WTA 125 in Angers) |
| rugby (60%+) | 5 | 1 (Lyon v Stade Toulousain, Top 14, 28 Nov) |

The weekend of 5 and 6 Dec has ten Top 14, URC and Premiership legs at 64% to
94% on estimates as of 3 Dec. API-Sports' free plan reads only yesterday to
tomorrow (`AS_AHEAD` 1), so these should price on Friday's builds; the new
line says whether they did. PinnWire priced 6 legs in the whole month
(`pinnwire: matched 0, legs 165` on the 3 Dec 20:14 build); `events` is now
in its summary so a session can tell an empty feed from a name miss.

## What changed

- `groupings.card_reach_other`, `card_unpriced_other`: unstarted legs of a
  sport the Card takes (not `CARD_SPORTS_OFF`) at the sport's floor
  (`CARD_SPORT_MIN`, else `CARD_FAIR_MIN`) that every source left unpriced,
  counted by sport, within 24h, and named with whether The Odds API's UK
  slate was read for them (`ukChecked`). In `groupings.json` as
  `sources.otherCardUnpriced` and in the log as "Card unpriced, other sports:".
- "Odds API unread: capped ...; no key ..." in the log when either is non-empty.
- `price_source_line` (the summary's per-source text, now testable): ESPN by
  sport ("espn: nba 9/10, ncaab 40/53"), `events` for PinnWire.

Display and log only: no price, leg, rule or record changes.

## What to read on the next CI builds

- Friday 4 Dec: the weekend rugby legs should leave "Card unpriced, other
  sports" as API-Sports reaches them. Any still there within 24h with "not
  asked of The Odds API" is a key or cap question (`ODDS_RUGBY`, `ODDS_API_DAY`).
- A tennis leg named "UK slate read" is a WTA 125 / Challenger round no UK
  book lists; nothing to fix there.
