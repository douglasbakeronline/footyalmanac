# API-Sports' "Aviron Bayonnais" read as the board's Bayonne (11 Dec 2026)

Build session, 11 Dec 2026 15:17 London. No Card rule changed (`CARD_RULE` 14), no model number.

## What the 11:32 UTC build said

`apiSports noGame: 13: Challenge Cup: Ulster v Bayonne (79%, Card-reachable, 54 games;
near: Ulster v Aviron Bayonnais 12 13:00, ...)`. Every other rugby leg on that line was
"game listed, no price yet" (matched, no bookmaker yet); Ulster v Bayonne was the one
true name miss. `groupings.as_same("Aviron Bayonnais", "Bayonne")` was False: the two
spellings share no word. Pinnacle and The Odds API did not price it either, so a 79%
Card-reachable leg was unpriced for that reason alone.

The results ledger has eight Bayonne games from 3 Oct: four priced (The Odds API spells
it "Bayonne"), four not, the latest two Vannes v Bayonne (5 Dec) and Ulster v Bayonne (12 Dec).
Vannes v Bayonne is also the case in `tests/test_sports_check.py` that showed the results
cross-check missing it on the same spelling.

## The change

`groupings.AS_SPELLINGS["Bayonne"] = "Aviron Bayonnais"`, read through `as_same` by the
API-Sports pricing, its noGame report, Pinnacle (`pw_same`), the Odds API football fallback
and `sports_check.py`. Exact name only: `same()` is tried first, and the alias adds one
spelling for one board name (tests: Bayonne matches, Ulster and Biarritz Olympique do not).
The sports-check test that used the real Vannes v Bayonne miss now uses invented names, as
the real pair would match.

## Also seen in the same build

- The Hearts alias (#744) worked: `sco.1` now reads The Odds API's event list and says
  "Odds API not listed" for Saint Johnstone v Rangers, as `nl.1` does for Twente v Sparta.
  Names map; The Odds API simply has not posted either game. Nothing to fix; they move when
  ESPN or The Odds API posts them.
- Football pricing is clean: no `noFixture`, no `moved`, three Card-reachable legs
  unpriced, none within 24h of the start.
- Pinnacle's feed carries one NBA event and two Champions Cup events, so its 2 of 146 is
  the feed, not the matcher (as `claude/pinnwire-competition-2026-12-08.md` read).

## What the next CI build should print

Ulster v Bayonne off the "apiSports noGame:" line, or on it as "game listed, no price yet"
until a bookmaker lists it.
