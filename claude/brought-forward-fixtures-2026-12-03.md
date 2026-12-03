# Brought-forward fixtures reach the board (3 Dec 2026)

Douglas, 3 Dec 00:14: "Why wasn't the Real Madrid game tonight on the almanac?"

## What happened

Real Sociedad 0-4 Real Madrid was played on Wed 2 Dec 2026, 18:00 UTC: La
Liga Matchday 23, brought forward. Barcelona v Atlético Madrid, same
matchday, was played that evening too. Neither is in `predictions/2026-11-28.json`
to `2026-12-02.json` (es.1 rows there run 28 to 30 Nov and 4 to 7 Dec). The
gap predates the API-Football lapse (30 Nov evening to 2 Dec 17:20) and was
not caused by it. Both are core-league games, so Card-reachable.

## Cause

- es.1 fixtures come from openfootball (`2026-27/es.1.json`), which dates
  every Matchday 23 game on its nominal day, 2027-02-07, with no time.
- `build.fill_untimed` moved a row to API-Football's date in two cases: a
  listing within 3 days of the row's date, or a row dated before the window
  whose pair is listed once in it (a postponed game replayed). A row dated
  67 days after its real day met neither, so there was no path for a game
  brought forward.
- `build.fill_lagging` filled an ESPN result only into a row within
  `LAG_WINDOW` (21 days) of the played date, so the 2 Dec results would not
  reach the es.1 table or the four clubs' ratings until openfootball scored
  them, and both games would have shown as upcoming around 7 Feb 2027.

## The fix

1. `fill_untimed` (`AF_UNTIMED`, `AF_RETIME`, `AF_RESCHEDULE` leagues): an
   unplayed row dated after the start whose pair the file holds once, and
   which API-Football lists once in everything it returned, dated from the
   start and before the row, with a time, moves there (`rescheduledFrom`,
   `broughtForward`). Split leagues (`AF_SPLIT`) are left out, as their
   post-split meetings are not in the file. A row that qualifies only for
   this step never reaches the ordinary retime path, so timed rows of an
   untimed league are untouched as before.
2. `fill_lagging(forward=True)`, set for every lagging league outside
   `AF_SPLIT`: a result whose pair the file holds once, unplayed and dated
   after the result, fills that row and re-dates it to the day played
   (`rescheduledFrom`). Rows within the window are still preferred; a pair
   the file holds twice (a league whose clubs meet more often) is left alone.
3. `build.unboarded`: after the untimed step, any API-Football fixture in the
   window with no row of its pair within a day is a `::warning::` naming it
   and the pair's board dates, so the next game moved where no rule reaches
   is loud. A build line also counts the games brought forward per league.

All or nothing on names (Rule 6) as before. Nothing is written to `current/`.

## Checked

Nine new tests (`tests/test_untimed.py` `BroughtForward`, `Unboarded`;
`tests/test_lagging_results.py`), failing on the old code: the 2 Dec pair
moved, a timed league (`postponed_only`) moved, split leagues, a pair held
twice, a pair listed twice or untimed, and a listing before the window all
left alone. Full suite OK; `nametest.py` all clear; fast build ran. The
sandbox cannot reach API-Football, so the first CI build is the live check.

## What the first CI build should print

On a build whose window holds a brought-forward game: "brought forward es.1:
n fixture(s) moved to API-Football's earlier date". On any build after 2 Dec:
"lag es.1: n result(s) filled from ESPN" should include the two 2 Dec games
(they fill through `forward`), and no `unplayed ... not on the board` line
for them. A `::warning::... no row on the board` line names anything still
missed.

## Not changed

Any Card rule (`CARD_RULE` 14), the model, the record. Past predictions for
the 2 Dec games cannot be made: a price or a pick is never published after
kick-off.
