# A postponed game played late fills its old row (6 Dec 2026)

## What was wrong

The 6 Dec 19:30 UTC build printed `lag pt.1: 48 result(s) filled from ESPN
..., 1 with no fixture to fill` and the same for br.1, and its "unplayed
fixture(s) dated before ... are not on the board" warning named both games:

| league | board row (openfootball) | played (ESPN, `current/`) |
|---|---|---|
| pt.1 | Sporting Clube de Braga v Gil Vicente, 16 Aug, unplayed | 19 Oct, 1-2 |
| br.1 | Chapecoense AF v CR Vasco da Gama, 29 Jul, unplayed | 14 Nov, 0-2 |

`build.fill_lagging` fills a row only within `LAG_WINDOW` (21) days of the
result, and its `forward` step (3 Dec) covers a game played *before* its row's
date. A postponed game played weeks *after* its row's date matched nothing, so
both results were left out of the current-season ratings behind every Braga,
Gil Vicente, Chapecoense and Vasco price (all four core-league clubs, Card-
reachable), and the warning repeated on every build. `fill_untimed`'s
rescheduled step (22 Nov) could not help: both games had already been played
when it shipped, so API-Football no longer listed them in the window.

## The change

`fill_lagging(late=True)`, the mirror of `forward`: when no row of the pair
lies within the window and the source holds the pair once, unplayed and dated
before the result, the result fills that row and re-dates it to the day played
(`rescheduledFrom`, `playedLate`). Only a result dated on or before the file's
last fixture: leagues that split (Scotland, Greece, Czechia, Austria, Belgium)
repeat pairs after the split, and those meetings are not in the file. Passed
for both lag paths (ESPN and the API-Football `AF_LAG` leagues).

## Evidence

The openfootball files and the committed ESPN cache on 6 Dec, run through the
old and new code for the 14 lagging core leagues:

- pt.1 48 filled, 1 unplaced to 49, 0 (Braga v Gil Vicente)
- br.1 102, 1 to 103, 0 (Chapecoense v Vasco da Gama)
- gr.1, es.1, sco.1, tr.1, de.1, it.1, en.1, fr.1, nl.1, at.1, en.2: unchanged
- be.1 (exhausted, `append`): 116 filled either way, rows identical

Five new tests in `tests/test_lagging_results.py` (fills and re-dates; off by
default; needs the only row of the pair; never a played row; never past the
file's last fixture). Full suite 1,851 OK, `nametest.py` clear.

## Not changed

Grading (`score.py` reads its own results), the archive, any price, the model,
any Card rule; CARD_RULE stays 14. cze.1's "1 with no fixture to fill" comes
from API-Football (not cached here): the next CI build says whether `late`
places it.

## Watch

The next build should print `lag pt.1: 49 ...` and `lag br.1: 103 ...` with no
"no fixture to fill", and the unplayed warning should no longer name the two
games.
