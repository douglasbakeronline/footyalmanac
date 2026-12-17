# API-Football matching kept to the board game's own competition (17 Dec 2026)

## What was wrong

`odds.match_af` pairs a board game with an API-Football fixture on both
names (`name_sim` 0.5+ each) and a kick-off within 90 minutes. It read every
fixture of the day, whatever its competition, so a game API-Football's day
pool did not list could take another league's fixture whose names happened to
share four letters or a loose character match.

`periods/disagree.json` (the graded results API-Football "scores another
way", #472) held eight entries on 17 Dec. All eight were such matches, none a
wrong grade:

| board game (league) | matched API-Football fixture | sims |
|---|---|---|
| FC Obermais v Altavilla (af.428, Serie D C) | Nocerina v Real Aversa | 0.50, 0.50 |
| USD Casatese v Crema (af.429, Serie D) | Sousense v Camacha (Portugal) | 0.50, 0.50 |
| Amurrio Club v R. Union B (af.442, Spain) | Real Murcia v Real Jaén | 0.56, 0.50 |
| Kastoria v Vatolakkos (af.578, Gamma Ethniki) | Kalamata v Levadiakos | 0.50, 0.60 |
| Iraklis Larissa v Pierikos (af.579) | Larisa v Panionios | 1.00, 0.59 |
| Mintack v Tonnerre (af.813, Cameroon) | Manacor v Porreres (Spain) | 0.57, 0.50 |
| Bamboutos v Sable (af.813) | Anorthosis v AEL (Cyprus) | 0.53, 0.50 |
| Sportivo Trinidense v Deportivo Recoleta (py.1) | Deportivo Lara v Fundación Lara Deportiva (Venezuela) | 0.55, 0.50 |

These are only the ones whose full time differed; a wrong match whose score
happened to agree kept another game's half time in `periods/` unseen. More to
the point, `build.py` attaches API-Football prices to football fixtures
("odds: API-Football priced n more") and `markets.py` its market prices
through the same matcher, with no full-time check, so a wrong match there is a
wrong price on the row: its chip, the Bookies mark and Upset watch, the
ledger's recorded price. The Card's own legs are priced by
`groupings.price_football`, which does not use `match_af`, and core leagues
rarely lack their own listing, so the Card was not touched by this directly.

## The guard

A candidate fixture is refused (`odds._other_competition`) when:

1. the board league has a known API-Football id (`odds.af_league_id`: the
   `af.<id>` codes, `sources.AF` with the cups, U21 and AF_NEW ids, the
   hand-set `AF_UNTIMED`, `AF_RETIME`, `AF_CONFIRM`, `AF_LAG`,
   `AF_RESCHEDULE`, a league's `afId`) and the fixture's league id is another;
   this catches seven of the eight, Kastoria's same-country case included;
2. otherwise, the names are not both strong (`MATCH_STRONG` 0.8) and the
   countries differ after `engine.canon_country` (continental and
   international board leagues skip this): the py.1 case. Strong names on both
   sides survive a country spelt another way, so a real match is not lost to a
   spelling.

Old day files without a country and index rows of four fields read as before.
`af_fixture_index` and `periods.cached_days` now carry the league id and
country; `build.py`, `markets.py` and `periods.py` pass the board league code.

A disagreement named before the guard (no `v`) is looked for again under it
(`periods.MATCH_V` 2) and, refused, goes to `missed.json`; a new one carries
`v`. So the eight entries leave `disagree.json` on the next build that has
their day files cached.

## What to read on the next CI build

The build log's "odds: API-Football priced ..." line now says how many
fixtures were "left unmatched rather than take another competition's
fixture", and names up to eight ("ODDS another competition's fixture
refused:"). Those are prices the board had been showing from the wrong game.
A core league among them would mean an id or country spelt another way: check
it before trusting the count. "periods: ... refused (full time disagreed)"
should fall to real disagreements only.

Not changed: the Card's rule and pricing (`CARD_RULE` stays 14), grading,
any model. Roll back with `git revert`.
