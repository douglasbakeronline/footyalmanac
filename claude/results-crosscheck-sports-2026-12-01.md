# Graded US sports and rugby results against a second source (1 Dec 2026)

Issue #472 asks for every graded result to be checked against an independent
source. Football has had one since 25 Nov (`periods.py` against API-Football's
day files, `claude/results-crosscheck-2026-11-25.md`). That note said the US
sports and rugby had no second source the runners could reach. They do: the
build already calls API-Sports with the same key (`groupings.price_api_sports`,
the NBA, NFL, MLB and rugby prices and UK books), and its `/games?date=` list
carries each game's final score.

## What it does

`sports_check.py`, run from `periods.py`'s main (so `deploy.yml` needed no new
step; its failure never costs the football half times):

- Takes the graded games in `sports-graded.json` of the sports the Card can
  take (`SPORTS`: NBA, WNBA, NFL, MLB, rugby) that started yesterday or today
  (UTC; the free plan serves yesterday to tomorrow).
- One `/games?date=` call per product per date with games still to check,
  cached two hours, paced and counted in the price ledger
  (`apisports-ledger.json`, `groupings.AS_DAY`). No call on a push build
  (`AF_FRUGAL`) or without `API_FOOTBALL_KEY`.
- Matches by both names (`groupings.same`, the prices' matcher) and a start
  within three hours, either way round (a neutral ground). Reads both of
  API-Sports' shapes (American football nests id, date and status under
  `game`; rugby's scores are plain numbers).
- `periods/sports-check.json`: `agree` (ESPN id to date, 60 days), `missed`
  (unmatched or unfinished, tried at most twice), `disagree` (both scores,
  API-Sports' names and id, name similarity). A disagreement is dropped when
  the record is regraded.
- The build log names up to five ("graded 0-0, API-Sports 123-132 ...").
- `tools/card_integrity.py` `result-disagrees` now covers these sports: a
  settled leg of a staked slip (the Card, the Daily 2x, the List card) from
  `SPORTS_FROM` (30 Nov) whose game is in the file with both names at 0.8 or
  closer opens the nightly `office-backlog` issue, as football's do.

Volume: 24 graded games in the window on 30 Nov's file, so one or two calls a
product a build at most, a handful a day against the 85 the prices may use.

## What it does not do

- Regrade anything (Rule 1: the file is for a person or a session to read).
- Cover the college sports (`AS_SKIP`: names too loose to match safely, and
  off the Card) or tennis (no second source on the runners).
- Look back past yesterday: the free plan does not serve older dates.

## What the first CI build should print

A `sports check:` line after the `periods:` line: games looked for, how many
agree, how many API-Sports scores another way, calls. If it says "0 agree"
with games looked for, the shape or the names are wrong: read the cached
`apisports2-<product>-results-<date>.json` in the run's `.afcache`.
