# The Odds API's football fallback for core leagues with no key (1 Dec 2026, night)

## Why

The fallback shipped earlier today (`claude/odds-api-football-fallback-2026-12-01.md`) prices a Card-reachable football leg left bare inside 24h, but only in the 39 core leagues `ODDS_API_FOOTBALL` maps to a soccer key. The other 70 core leagues (the National League and step 3 to 4 leagues, the Primera RFEF, Liga Portugal 2, the Eerste Divisie, the Scottish Championship, Czechia, most of central and eastern Europe, the rest of South and Central America, North Africa, the Gulf, Thailand, the women's leagues) had no route at all. The 16:48 UTC build named one such leg: `football Card unpriced: 1 (0 within 24h of the start): 2026-12-02 División Profesional (Bolivia): Always Ready v Blooming (65%, 26h out)`. With API-Football lapsed since 30 Nov, its cached prices thin out day by day, so these leagues are the next to go bare.

Which of those leagues The Odds API carries is not on file: the repo holds no copy of its `/sports` list, and the sandbox cannot reach it.

## What changed

- `groupings._country_keys`: a core league with no key of its own tries every active soccer key that starts with `soccer_<country>_` (`ODDS_COUNTRY_SLUG` for the few countries whose slug differs) and that no league here maps to. Never a cup or cup-like key (`ODDS_KEY_SKIP`), never an outright (`has_outrights`), never a women's key for a men's league or the reverse. A mapped league never widens.
- One credit a key, inside the existing day and month caps and the floor. The event is still matched on both team names and the kick-off (6h, or the untimed rule), so a key for another division of the same country prices nothing.
- The `oddsApiFootball` report carries `soccerKeys` (every active soccer key no league maps to) and `countryKeys` (league and key pairs tried this build), printed as one "Odds API football:" line in the build log.

## What the first CI build should print

On a build where a Card-reachable leg in an unmapped league is wanted (unpriced within 24h, or untimed near today): the "Odds API football:" line, listing what The Odds API carries beyond the map. If a country key prices a leg, the next session adds that league to `ODDS_API_FOOTBALL` so it is asked directly. If `soccerKeys` holds nothing for the leagues that go bare, The Odds API is not the source for them, and this route costs nothing (no key, no call).

## Not changed

Any Card rule (`CARD_RULE` 14), the model, the Daily List, the record, the mapped leagues' behaviour. Prices never feed a model.

## Tests

`tests/test_odds_api_football.py`: an unmapped league (Bolivia) priced through its country's key with one call; mapped leagues, cups, outrights and women's keys refused; a mapped league never widens; `soccerKeys` listed. Full suite 1,690 tests OK, `nametest.py` all clear.

## The first CI read (2 Dec 2026, 03:17 London session)

Three builds after #629 (1 Dec, 20:53, 21:07 and 23:55 UTC) printed the same line: `Odds API football: tried by country none`, and every active soccer key no league maps to is a cup or a continental competition (EFL Cup, FA Cup, DFB-Pokal, Coppa Italia, Copa del Rey, the three UEFA club competitions, the Nations League). The Odds API carries no league beyond the 39 already in `ODDS_API_FOOTBALL`, so the country route cannot price anything today; it costs nothing (no key, no call) and stays in case a league key appears.

The leg that started this, Always Ready v Blooming (Bolivia, 64-65%), was still unpriced 19h before its start on the last of the three builds; League One's Leyton Orient v Peterborough United (61%) went to its kick-off unpriced on the 20:53 build, a mapped league where no UK book priced the game in time.

What follows: while API-Football stays on the free tier, a Card-grade leg in any of the 70 unmapped core leagues reaches the Card only from API-Football's cached day files (written before 30 Nov, none for 5 Dec on) or the free feeds, and the Card's football volume will thin to the 39 mapped leagues. Renewing API-Football Pro is the one lever, and it is Douglas's (`claude/af-plan-lapse-2026-12-01.md`). No code changed for this read.
