# Pinnacle's miss reads: "Top 14" is not Japan Top League (19 Dec 2026)

Build session, 19 Dec 2026, 04:34 London. Log only: no price, no Card rule
(`CARD_RULE` 14), no model number changed.

## What the log said

The 01:14 UTC build (run 50423851903) named four rugby Card-reachable legs
within 24 hours of the start that no source priced (La Rochelle v Castres
Olympique 88%, Racing 92 v Vannes 84%, Bayonne v Perpignan 78%, Northampton
Saints v Exeter Chiefs 89%). Its "pinnwire noGame:" line read each Top 14 leg
as "its competition: Toyota Shuttles v Skyactivs Hiroshima [Japan Top
League] ... (+5)", which says the Top 14 is on Pinnacle's feed under other
names. It is not: `_pw_in_comp` took any league sharing one distinctive word
with the competition, and "top" was the one. A session chasing a spelling
from that line would have looked for French clubs among Japanese ones.

The same line named Pau Lacq Orthez v Elan Chalon (French basketball) beside
Bordeaux Begles v Pau. The 17 Dec sport scope keeps an event to the leg's own
sport only once the feed's sport id for each board sport is read, and the
build read no basketball id: overnight every NBA leg is a day or more out and
Pinnacle lists the NBA close to the start, so no board game matched
("events by sport ... read as cfb 5, football 1, nfl 5, tennis 2").

## The change (`groupings.py`)

- `_pw_in_comp` asks an event's league to share `PW_COMP_NEED` (2)
  distinctive words with the leg's competition, or every one where the
  competition has fewer ("Premiership", "NBA" still need one). "France -
  Top 14" passes, "Japan Top League" does not; the Next Gen ATP Finals read
  of 8 Dec ("next", "gen") passes as before.
- `_pw_sport_ids` fills a board sport no matched game told from the events
  whose league is named exactly as that sport's own competition, a name no
  other board sport on the build carries ("NBA" yes, "Premiership" never,
  being football's and rugby's). A sport read from a game keeps that id.

## Tests

`tests/test_pinnwire_comp_words.py` (six; three fail on the old code), the
17 Dec and 8 Dec Pinnacle tests unchanged and passing; nametest and the full
suite (2,344) pass. No fast build: the sandbox cannot reach ESPN.

## What to read next

The next build's "pinnwire noGame:" line should read the Top 14 legs as
"competition not on the feed" (or name "France - Top 14" events if Pinnacle
lists them), and "events by sport" should read basketball as nba.
Pricing the Top 14 and Premiership legs is still API-Sports'
("no bookmaker lists it yet", `claude/apisports-copy-age-2026-12-19.md`).
