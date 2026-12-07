# A game brought forward by weeks in a confirm league (7 Dec 2026)

## What the build said

The 03:24 UTC deploy of 7 Dec warned:

> nl.1: API-Football fixture(s) with no row on the board: FC Twente '65 v Sparta Rotterdam 2026-12-13 (board 2027-02-06)

The Eredivisie is a core league, so the game is Card-reachable. openfootball
holds it on 6 Feb 2027; API-Football lists it on 13 Dec, inside the 7-day
window. It was off the board: no rating shown, no price asked, no Card or
Daily List place.

## Why nothing moved it

The Eredivisie is in `sources.AF_CONFIRM`, so its rows are moved only by
`build.confirm_moves`, which needs ESPN to agree with API-Football. That reads
rows from 3 days before the window to 3 days past its end (the TV-pick moves
of a day or two, `claude/confirmed-moves-2026-12-03.md`). The brought-forward
step that moved Real Sociedad v Real Madrid on 3 Dec
(`claude/brought-forward-fixtures-2026-12-03.md`) lives in
`build.fill_untimed`, which runs only for the `AF_UNTIMED`, `AF_RETIME` and
`AF_RESCHEDULE` leagues. So a game in the other confirm leagues (Ligue 1 and
2, Serie B, the Eredivisie, the Bundesliga and 2. Bundesliga, the Segunda, the
Austrian Bundesliga) brought forward by weeks had no route onto the board.

## The change

`confirm_moves` now also reads an unplayed row dated past its usual range
when:

- the file holds its ordered pair once, played or not (a league that plays
  each ordered pair once a season, so that row is the game);
- API-Football lists the pair exactly once in what it returned, with a time,
  dated inside the window;
- ESPN lists the same pair within a day of that listing, 15 minutes or less
  from its kick-off (the same check as every other confirmed move).

The row takes API-Football's date and time and carries `broughtForward`,
`rescheduledFrom` (the file's date), `movedFrom`, `timeFrom` and
`confirmedBy`, as both earlier routes do. A refused move is named on the
"confirmed nl.1: ... not moved:" line with ESPN's answer. Split leagues
(`AF_SPLIT`: Scotland, Greece, Czechia) are never brought forward, as their
post-split meetings are not in the file. When the game is played,
`fill_lagging(forward=True)` already fills and re-dates the far row from the
result.

## Tests

`tests/test_confirm_moves.py` `BroughtForwardConfirmed`: the 7 Dec case moves
when ESPN agrees and `unboarded` goes quiet; ESPN silent refuses and names it;
no move when the pair is held twice or already played, when API-Football lists
it twice, in a split league, when the listing is past the window's end, or
when it has no time. Full suite 1,934 tests.

## What the next build should print

"confirmed nl.1: 1 fixture(s) moved where API-Football and ESPN agree", and no
"no row on the board" line for Twente v Sparta. If ESPN does not list the game
on 13 Dec, the "not moved:" line says so and the row stays: two sources must
agree.

## Not changed

Any Card rule (`CARD_RULE` 14), any model number, `fill_untimed`, which
leagues are in `AF_CONFIRM`.
