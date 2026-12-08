# Pinnacle's misses read against their competition (8 Dec 2026)

## What the 8 Dec 11:05 UTC build said

`pinnwire: matched 0, legs 81, events 1354`. Misses: NBA not listed 10,
college basketball 61, rugby 2, tennis 8. One Card-reachable tennis leg, Rei
Sakamoto v Moise Kouame (Next Gen ATP Finals, 76%, over rule 14's 75% tennis
floor), had sat "nothing sharing a name" on every build, with The Odds API
holding no key for the tournament ("no key ATP Next Gen ATP Finals"), so it
stayed an estimate and the Card could not take it.

Two things in the line could not be read:

- "Nothing sharing a name" cannot tell a spelling (the tournament on the
  feed, its players named another way, say "Sakamoto R") from a tournament the
  feed does not carry.
- The same-start sample (`_pw_same_time`, 7 Dec) took the soonest four
  not-listed legs, all college basketball, so the tennis and rugby legs the
  Card can take never appeared in it.

## The first read of 7 Dec, corrected

The 7 Dec note's first read (the 20:59 UTC build) found no college game at the
college legs' starts and concluded the feed did not carry college basketball.
On the 11:05 UTC build of 8 Dec the same-start leagues were the OHL 68,
**NCAA 42**, the AHL 38, the QMJHL 34, the NHL 23 and ITF Hamilton 16, and the
sample set "UMKC v Denver [NCAA]" beside the board's Denver Pioneers at Kansas
City Roos, 8 Dec 23:30 (`predictions-sports/2026-12-08.json`). So Pinnacle does
list at least some college games, under short school names. "Denver" already
matches `same()` (a name inside the other); "UMKC" does not.

## What was built

- `groupings._pw_in_comp`: a Card-reachable leg Pinnacle left "nothing sharing
  a name" is read against the events within `PW_NEAR_H` (48h) whose league name
  shares a distinctive word with its competition (`PW_COMP_STOP` leaves out
  group, stage, ATP, finals and the like). Kept on the leg as `inComp` (up to
  three, "home v away [league]") and `inCompN`; the "pinnwire noGame:" line
  ends "its competition: ..." or "competition not on the feed".
- `_pw_same_time`'s sample takes the soonest leg of each sport first, then the
  soonest of the rest, each tagged with its sport.
- `PW_SPELLINGS` "Kansas City Roos" -> "UMKC", from the read above.

## What the next build should say

- "its competition: Sakamoto R v Kouame M [...]": a spelling. Map it (a
  tennis surname-and-initial rule in `pw_same`, with a test), and the leg
  prices from Pinnacle.
- "competition not on the feed": Pinnacle's free feed does not carry the
  Next Gen Finals; the leg stays an estimate, nothing to fix.

## Tests

`tests/test_pinnwire_miss.py` `PinnWireCompetitionRead` (6) and
`PinnWireCollegeSpelling` (1). Full suite green (1,985), `nametest.py` clear.

## Not changed

`CARD_RULE` 14, how a leg is matched beyond the one spelling, any price or
record.
