# Odds tab group legs, 272 of 380 v 284.9 expected, read on 31 Dec 2026 (Jade)

Task: find which sport, price or competition carries the shortfall. Result: no code change.

## Measured (`groupings-record.json`, a locator, never a fit; Rule 1)

Card legs since 29 Oct, by sport (`cardLegsBySport`): football 50 of 77 v 69.9% quoted (z -0.97), NBA 47 of 68 v 73.7% (z -0.87),
rugby 12 of 18 v 77.2% (z -1.08), tennis 12 of 26 v 75.1% (z -3.45; 10 of 16 at the 75% floor, z -1.69, tripwire not fired).
Every sport sits under its quote, none past 2 standard errors except tennis before the floor, which is the known leak.
The live rule only (`cardLiveLegsBySport`): NBA 15 of 25 (z -2.03) on 25 legs, football 28 of 43 (z -0.99).

## Why nothing ships

- The shortfall is spread across sports (about 1 standard error each), so no one cell carries it. Cells by price or competition hold
  2 to 6 legs, far under the 250-game gate; no priced history exists for tennis, rugby or the NBA to run Rule 3.
- The cut already read and parked: price band 1.0-1.3 (`claude/card-short-band-stopped-2026-12-31.md`), tennis
  (`card-tennis-legs-stopped-2026-12-30.md`), NBA (`card-nba-legs-fourth-read-2026-12-30.md`), rugby (`card-rugby-legs-2026-12-30.md`).
- The Card is stopped and the slip retired (Douglas, 24 Dec 2026); the groups on the Odds tab are no longer built, so a leg-chance change
  would touch only a record that no longer grows. Prices never feed a model.

Nothing to reopen without new evidence: a priced non-football history of 250+ games.
