# Best-of-three game 3s dropped once a series ends 2-0 (30 Nov 2026)

Build session, 30 Nov 2026, 09:17 London slot.

## Why

The 08:00 UTC build's price log read "football Card unpriced: 3 ... Major
League Soccer (USA): Nashville v FC Cincinnati (68%, 65h out); Vancouver
Whitecaps v Real Salt Lake (68%, 66h out)", and "noFixture 6 (Major League
Soccer 5 ...)" with no fixture of the same names near.

MLS's first round is best of three. Game 1 was played 21 to 25 Nov, game 2
on 28 and 29 Nov, game 3 "if necessary" on 2 Dec US time (3 Dec UTC). The
season-so-far cache (`current/us.1-2026.json`, through 29 Nov) has four
series over at 2-0:

| game 3 on the board | game 1 | game 2 | series |
|---|---|---|---|
| Nashville v FC Cincinnati (68%, reserve) | 0-1 | 1-0 Cincinnati | Cincinnati 2-0 |
| Vancouver Whitecaps v Real Salt Lake (68%, reserve) | 2-0 | 0-1 | Vancouver 2-0 |
| Inter Miami v Columbus Crew (48%) | 0-3 | 1-0 Columbus | Columbus 2-0 |
| Chicago Fire v Charlotte (40%) | 1-2 | 2-1 Charlotte | Charlotte 2-0 |

Those four games will not be played, yet the board priced them, two sat in
the reserve and both were reachable by the Card (only the missing price kept
them off it). New England v Philadelphia, St. Louis v LAFC and San Jose v
Houston are 1-1 and play; FC Dallas v Portland's game 2 is still to come.

## What shipped

`build.decided_series` drops an unplayed row from the build's first day on
when its pair met exactly twice in the `SERIES_DAYS` (14) before it, the
first meeting at this row's home ground and the second at the other's (the
best-of-three order), both won, by the same club. Left alone: a drawn
meeting (MLS settles a level game on penalties, which the score cannot
read), a 1-1 series, a game 2 still to play, a two-legged tie (two meetings,
never a third), meetings outside the window, cups and internationals. Each
drop is in the build log ("series over: ...").

The Daily List reads archived copies (`daylist.pinned`), and the copies
written before game 2 was played would still pin the game to 3 Dec. The
build keeps what it dropped in `current/series-over.json` (key
`f|league|date|home|away`, as `daylist.football_item`, 60 days, committed
with `current/`), and `pinned` leaves those keys out, so the list, At a
glance, Scale and the emails do not show them.

## Checked

On the archived 30 Nov board (1,581 fixtures) with the committed cache: the
four games above and nothing else. On every archived board of the last 60
days: the same four, no other drop in any league. `tests/test_decided_series.py`
(11 tests). `nametest.py` all clear; the full suite passes.

## Not changed

Any model number, the record and its grading (the four archived copies have
no result and stay in the ledger's ungraded report until they age out), the
Card's rules (`CARD_RULE` 14), the tie mark. A game 3 that ESPN later strikes
off would have gone anyway; this takes it off as soon as game 2 is scored.
