# Untimed football legs and the Odds API fallback (1 Dec 2026, evening)

Build session, 1 Dec 16:34 London.

## The gap

La Liga, the Süper Lig and Brazil's Serie A reach the board with no kick-off
(`sources.AF_UNTIMED`): `build.fill_untimed` takes API-Football's date and
time. API-Football has been lapsed since 30 Nov (`claude/af-plan-lapse-2026-12-01.md`),
so the fill now reads the day files cached before the lapse. On the 15:54 UTC
build of 1 Dec every row was still timed (`untimed es.1: 10`, `tr.1: 9`,
`br.1: 10`; `predictions/2026-12-01.json` has a kick-off on every es.1, tr.1,
br.1, en.1 and it.1 row to 7 Dec). Those files were fetched for a seven-day
window, so rows dated from about 8 Dec on will arrive with no time if the plan
is still lapsed.

A football leg with no `when`:

- was never asked of the Odds API fallback (#627): `football_odds_wanted`
  reads the hours to the start, and an untimed leg has none;
- is refused by the Card (`claude/football-no-kickoff-2026-11-19.md`), however
  it is priced. football-data.co.uk prices La Liga and the Süper Lig, so most
  such legs would sit priced and still off the Card.

## The change

- `football_odds_wanted`: a Card-reachable football leg with no kick-off,
  dated from yesterday to `UNTIMED_NEAR_DAYS` (2) days ahead (UK), is wanted,
  priced or not.
- `price_odds_api(football=True)`: such a leg is matched on both names with a
  kick-off within `UNTIMED_MATCH_DAYS` (3) days of the board's date (a round
  date can sit days off the real one, `daylist.ROUND_DAYS`) and not under way,
  and takes The Odds API's kick-off (`whenSrc` "The Odds API"), as the
  API-Football path does. An unpriced leg also takes the price; a leg priced
  elsewhere keeps its price and takes only the time. Named in the report as
  `oddsApiFootball.timed`.
- A timed leg is read exactly as before.

## Cost

Nothing while API-Football answers: the fill times every row and no leg is
untimed. During a lapse, one credit a league slate (es.1, tr.1, br.1) at most
every four hours (`ODDS_API_TTL`), inside the same day and month caps; the
football pass runs before the Daily List's UK-books pass, so a heavy weekend
can leave fewer list picks with a Hill mark.

## What to check

From the first build with untimed rows: the "prices:" line's
`oddsApiFootball` with `timed` naming the games, and those legs eligible for
the Card on its day.

## Not changed

Any Card rule (`CARD_RULE` 14), the model, the board rows (the time is the
leg's, not the fixture's), the record. Tests: `tests/test_odds_api_football.py`
(six new cases).
