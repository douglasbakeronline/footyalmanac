# Pinnacle's and The Odds API's rugby misses: renames read, misses named (5 Dec 2026)

## What the log showed

The 4 Dec 23:39 UTC build, after #665 (API-Sports' allowance):

- `prices:` pinnwire matched 1 of 112 non-football legs (1,978 events);
  oddsApi matched 1 of 111, its day cap (15) spent, every slate from cache.
- "Card unpriced, other sports: 8 (nba 3, rugby 5), 4 within 24h": Stade
  Toulousain v Racing 92 (89%, 14h out), Gloucester Rugby v Newcastle Falcons
  (94%, 15h), Montpellier Herault v La Rochelle (78%, 16h), Pau v Stade
  Francais Paris (74%, 20h), Sale v Exeter (66%, 39h); all "UK slate read".
- "apiSports noGame:" had the four near games listed with no price yet.

On the results ledger, of 117 rugby predictions only 33 carry any price: 12
from API-Sports, 4 from Pinnacle, 17 from the pool, none from The Odds API.
84 (Top 14 31, URC 30, Premiership 20, tests 3) have none.

## Why it could not be read

The board's club renames (`AS_SPELLINGS`: Newcastle Falcons / Newcastle Red
Bulls, La Rochelle / Stade Rochelais, Pau / Section Paloise, Cardiff Blues /
Cardiff Rugby) were read by API-Sports' matching only. Pinnacle and The Odds
API compared names with `same` alone, so Gloucester v Newcastle Red Bulls
could never match there. And neither source said what it missed: Pinnacle's
line gave a count, The Odds API's "UK slate read" did not say which union
keys it reads, so a slate without the Premiership or Top 14 looked the same
as a spelling miss.

## What changed

- `pw_same` (Pinnacle) and The Odds API's event and pick matching read
  `AS_SPELLINGS` (`as_same`); the kick-off still has to agree within 6h.
- Each Card-reachable leg Pinnacle leaves unpriced is named in the build log
  ("pinnwire noGame:", `report["pinnwire"]["noGame"]`) with up to four events
  within 48h (`PW_NEAR_H`) sharing one of its names, and why: no game, the
  kick-off differs, or listed with no money line.
- When a rugby Card leg is unpriced, the log prints the union keys The Odds
  API has active ("Odds API rugby keys:").

Tests: `tests/test_pinnwire_miss.py` (renames price on Pinnacle and The Odds
API, the picked side through a rename, misses named with near events, the
kick-off and no-money-line reasons, legs under the Card floor not named).

## Not changed

Any Card rule (`CARD_RULE` 14), `AS_SPELLINGS` itself (no Pinnacle spelling
is guessed: "Toulouse" for Stade Toulousain is likely but unread), the caps,
the model, the record.

## What the next build should print

"pinnwire noGame:" with the near events for each Card-reachable rugby and NBA
leg, and "Odds API rugby keys:". A spelling there goes into `AS_SPELLINGS`
(and through it every source); a competition missing from the keys means The
Odds API cannot price it and its fallback slate spends a credit for nothing.

## The first read (5 Dec 2026, 07:31 UTC build)

"pinnwire noGame:" named 7 Card-reachable legs. Gloucester v Newcastle and
Montpellier v La Rochelle were gone from it: the renames above priced them.
One was a spelling: Stade Toulousain v Racing 92 (89%, 6h out) beside
Pinnacle's "Toulouse v Racing 92 05 13:30", the board's kick-off. API-Sports
spells it "Stade Toulousain" (and lists no bookmaker for it yet), so the
name went into a Pinnacle-only table, `groupings.PW_SPELLINGS`
(`"Stade Toulousain": "Toulouse"`), read by `pw_same` beside
`AS_SPELLINGS`. Normalised and exact, and the kick-off must still agree
(tests: priced at the right start, "kickoff" at a week's gap).

The other six are not spellings: Sale Sharks v Exeter Chiefs (31h out,
Pinnacle lists only Sharks v Stormers) and five NBA games 40-65h out that
Pinnacle's prematch feed does not carry yet (near events are unrelated
names sharing "Denver", "Indiana", "Charlotte"). They are a lead-time gap,
not a matching one; the NBA legs take ESPN's line nearer the tip.
