# Women's cup ties rated from this season's table (11 Dec 2026)

Build session, 11 Dec 2026, 15:17 London.

## What the log said

The 16:05 UTC build's "unrated sides:" line (`build.unrated_line`, 10 Dec)
named 22 Women's League Cup sides (`en.w.cup`: Aston Villa, Brighton & Hove
Albion, Charlton Athletic...) and 18 Women's Champions League sides (`uwcl`:
Arsenal, Barcelona, Bayern Munich, Benfica...). Every name but the WSL2 clubs is
spelt exactly as in the WSL's own current table (`current/en.w1-2026-27.json`),
so this was not a spelling for `LIVE_NAMES`. Over the last 30 archive days
`uwcl` never reached the board and `en.w.cup` once.

## Why

A cup tie is rated in each club's division (`domestic_of`). That division was
found only through the prior seasons (`team_leagues(history)`,
`last_league`), and the build's "no data for:" line shows no prior season for
any women's league (en.w1, es.w1, fr.w1, de.w1, it.w1, se.w1, us.w1: openfootball
carries none). So `domestic_of` returned nothing, the tie was rated against the
cup's own code, which has no table, `played` came back 0 and the side was
unrated. The same clubs' league games are rated from this season's table (no
prior, past `NO_PRIOR_GAMES`).

## The change

`build.current_league_of`: when no prior season names a cup side, its division
is the league whose current-season table holds it under the fixture's exact name
with a game played, among the leagues `engine.eligible_league` admits for that
cup (same gender, the cup's country or confederation; never a cup), strongest
first. The club is then rated exactly as in its league games.

What follows on the page, by the rules already there:

- The ties reach the board only. `list_reason` returns "thin" for a side with no
  prior season, so none reaches the Daily List or the reserve; cups are off the
  Card (`card_league`).
- A cross-country Women's Champions League tie is priced off the leagues' hand-set
  strengths, as any unfitted continental tie is. Where the two leagues' strengths
  differ by more than 0.05 the row carries the Celtic's Law cross-division flag:
  the WSL and Liga F (both 0.70) sit within that, so an English v Spanish tie is
  not flagged; D1 Arkema (0.64) against either is. Worth knowing before anyone
  proposes listing them.
- WSL2 clubs (Bristol City, Burnley) have no table here and stay unrated, as do
  the clubs of the women's leagues with no current table on file either (de.w1,
  it.w1, se.w1 answer nothing: Bayern Munich, BK Häcken) and of leagues the site
  does not carry (Austria Vienna, Benfica).

## Checks

`tests/test_current_league_of.py` (6: the WSL for the League Cup, any European
women's league for the Champions League, never the men's league or a cup, exact
name only, a table with no game played refused, another country refused in a
domestic cup). Full suite 2,145 green, `nametest.py` clear. The sandbox cannot
fetch, so the first CI build is the check: the "unrated sides:" line should lose
most of `en.w.cup` and `uwcl`, and the board gain their ties.

## Not changed

No model constant, curve or Card rule (`CARD_RULE` 14). Men's cups take the same
path only where no prior season names the club, which `domestic_of` already
tried first.
