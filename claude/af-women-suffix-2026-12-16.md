# API-Football's women's " W" suffix (16 Dec 2026)

**Finding.** The 03:14 UTC build of 16 Dec logged one football `noFixture`
leg: 2026-12-19 Women's Super League, Brighton & Hove Albion v Chelsea, with
"Brighton W v Chelsea W 12:45" in `near`. API-Football marks a women's side
with a trailing " W". `groupings.same` reads one name inside the other, so
"Chelsea W", "Arsenal W", "Manchester City W" and "West Ham W" already matched
their board names; "Brighton W" (board: Brighton & Hove Albion) and
"Tottenham W" (Tottenham Hotspur) did not, so those clubs' WSL games went
unpriced by the one-fixture fallback.

**Change.** `groupings.af_same` asks its reads once more with the suffix
dropped (`_women_base`: the exact trailing " W" token only; "Wolves" and
"Brighton Women" untouched). The other name and the kick-off (90 minutes)
must still agree, as before, so the only new match is a pair whose names and
time all agree once the marker is read.

**Risk read.** A men's board leg could only meet a women's listing when both
clubs' men and women play each other on the same day within 90 minutes; the
substring rule already allowed that for every club whose short name sits
inside its board name, and none has been seen.

**Card.** None directly: the Card is core leagues only and the WSL leg was not
Card-reachable. It is price coverage for the board, the list and the Scale
tab. `CARD_RULE` stays 14.

**Tests.** `tests/test_af_women_suffix.py` (four).

**What to watch.** The next builds' "football noFixture:" line should no
longer name Brighton or Tottenham WSL games.
