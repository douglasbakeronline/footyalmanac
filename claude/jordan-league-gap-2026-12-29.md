# Jordan League (af.387) lands below its quotes, 29 Dec 2026

HQ planner task: Jordan League, every graded call 25 of 45 against 31.1 expected, z -2.0. Outcome: **no fix shipped, gates not run**. The league cannot be tested on history from here.

## Why no history test
- `history/` holds no af.387 file and `current/` carries none. Jordan is an API-Football league (`engine.AF_EXTRA`, seasons 2026 with 2025 and 2024 prior in `af-leagues.json`); its results exist only in API-Football's day files, fetched with `API_FOOTBALL_KEY`. This cloud session has no key and no network to it.
- Rule 3 needs a fit season plus a 250+ game check season. One league of about 12 clubs plays roughly 130 games a season, so even with data the league alone could never reach 250 check games. A league-level fix cannot pass the gate on this league by itself.

## Location of the gap (live record, diagnostic only, nothing fitted)
`record-graded.json`, 45 graded rows (strict "won" counts 18 of 45 v 31.1 expected; the planner's 25 counts differently):
- Picks of the home side: 35, won 11 v 24.2 expected. Picks of the away side: 10, won 7 v 6.9. The whole gap is the home pick.
- 12 of 45 games were drawn (27%); the model expected 8.2 wins lost to draws on those rows, and 0 of the 12 landed.
- Celtic's Law rows: 9, won 2 v 6.4; the rest 16 of 36 v 24.7.
- By date: before 15 Nov 10 of 25 v 17.2; since 15 Nov 8 of 20 v 13.9. The shortfall is not a start-of-season effect.
- By confidence: under 55% 14 of 30 v 21.0; 55-65% 2 of 10 v 6.4; 65%+ 2 of 5 v 3.8.

## Reading
Consistent with the model's home advantage being too high for this league (home picks under-land, away picks on quote) plus a high draw rate. That is the shape `home-advantage.json`'s weekly gated per-league refit exists for, but it fits only football-data / openfootball leagues, not API-Football's wider tier. A hand fix to a league's home advantage on 35 live picks would be fitting on the scoreboard (Rule 1).

## What would settle it
Pull Jordan 2024 and 2025 from API-Football in a CI job (needs the key), replay walk-forward, and test `HOME_MULT` for af.387 fitted on 2025 and checked on 2026. Expect the check to be under 250 games; pool all `AF_EXTRA` leagues with a home-advantage term (one test, not 227) if a league-level fix is wanted. Not built here.
