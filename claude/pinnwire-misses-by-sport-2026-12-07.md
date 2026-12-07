# Pinnacle's misses counted by sport and reason (7 Dec 2026)

Build session, 7 Dec 2026 16:34 London. A log line, no rule or price changed.

## What the builds said

The "prices:" line's Pinnacle part, every scheduled build from 4 to 7 Dec
(deploy logs):

| build (UTC) | legs asked | matched | events |
|---|---|---|---|
| 4 Dec 12:48 | 155 | 7 | 2,018 |
| 5 Dec 02:06 | 117 | 20 | 2,190 |
| 5 Dec 16:05 | 60 | 3 | 2,100 |
| 6 Dec 07:05 | 77 | 2 | 1,679 |
| 6 Dec 14:24 | 78 | 2 | 1,335 |
| 6 Dec 19:32 to 7 Dec 16:05 (12 builds) | 68 to 95 | 0 | 918 to 1,059 |

Pinnacle has matched nothing for a day, and its feed halved. The only
miss it names is a Card-reachable one ("pinnwire noGame:"), so the 80-odd
legs it is asked each build, mostly college basketball (ESPN priced 11 of 93
on the 16:05 build), went by without a word. On 6 Dec night it named two
Card-reachable NBA games with "nothing sharing a name" and a college game
beside them ("near: Iowa v Indiana"), which suggests the feed carries
college basketball and not the NBA, but not why the college legs did not
match: the names do (`pw_same("Iowa", "Iowa Hawkeyes")` and the rest are
true), so either the start times are 6h+ apart, the games are not listed,
or the money line is no longer where the parser reads it
(`periods.num_0.money_line`).

## Why it matters

A college basketball Daily List pick shows on the list only with a price on
file of 1.05 or more (Douglas, 11 Nov). On the results ledger from 20 Nov,
116 of 364 college list picks had no price at all, so they were never shown
on the list (99 of 99 graded unpriced list picks won, at 93% quoted: these
are the lopsided games, most of which would sit under 1.05 anyway). For the
Card, Pinnacle is the second source for tennis, rugby and NBA legs; a feed
change there would show first as Card legs left at estimates.

## The change

`groupings.price_pinnwire` now counts every leg it leaves unpriced by sport
and reason (`missBy`: not listed, kick-off differs, no money line), counts
Pinnacle's events by sport where the feed names one (`eventSports`, from
`sport_name`, `sport` or `sport_id`), and keeps the key names of the first
event that had the game but no money line (`noPriceShape`). The build log
prints them on one line after "pinnwire noGame:":

    pinnwire misses: ncaab not listed 70, no money line 12; rugby not listed 1 | events by sport: ... | no money line, feed shape: {...}

The same fields go into `groupings.json` `sources.pinnwire`.

## What the next build should tell us

- "no money line" on most college legs, with a feed shape that has no
  `num_0` or no `money_line`: the feed changed; map the new keys.
- "kick-off differs": Pinnacle's start field changed format or zone.
- "not listed" on all of them, with events by sport showing no basketball:
  the free plan's coverage changed; nothing to fix here.

## Tests

`tests/test_pinnwire_miss.py` `PinnWireWhy` (3 tests): every sport counted,
not only Card legs; a changed shape named; no line when nothing is missed.
Full suite green, `nametest.py` clear.

## Not changed

Any Card rule (`CARD_RULE` 14), how a leg is matched or priced, any record.
