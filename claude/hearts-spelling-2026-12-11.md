# The Odds API's "Hearts" (11 Dec 2026)

Build session, 11 Dec 2026, 03:17 London.

## What the first read of #742 showed

The 04:20 UTC build of 11 Dec was the first scheduled build with
`confirm_moves(second_for=)` (#742, `claude/confirm-odds-api-events-2026-12-11.md`).
Its two cases:

- **nl.1, FC Twente '65 v Sparta Rotterdam** (board 6 Feb 2027, API-Football
  13 Dec 16:00): "ESPN not listed ... Odds API not listed". The Odds API's
  Eredivisie list mapped whole but does not hold the game yet. Working as
  designed; it moves once the bookmakers list it.
- **sco.1, Saint Johnstone v Rangers** (board 12 Dec 15:00, API-Football
  13 Dec 12:00): "Odds API names unmatched: Hearts". The Odds API spells Heart
  of Midlothian "Hearts"; `sources.match_team("Hearts", sco.1 board)` returned
  None, and as the match is all or nothing on names (Rule 6) the whole list
  was refused. The other eleven Odds API spellings (St Johnstone, St Mirren,
  Dundee FC ...) already mapped.

The same spelling sat on the price side: `groupings.as_same("Hearts",
"Heart of Midlothian")` was False (and `as_same("Hearts", "Kelty Hearts")`
True, by containment), so The Odds API football fallback and Pinnacle could
not price a Hearts leg, a core-league side and Card-reachable.

## What changed

- `sources.ALIASES`: `"hearts": "heart of midlothian"`. Exact normalised name
  only: "Kelty Hearts" and "Hearts U21" (both in the settled cache) are not
  touched, and `match_team("Hearts", [Kelty Hearts, ...])` stays None.
- `groupings.AS_SPELLINGS`: "Heart of Midlothian" (and the board's
  "Heart Of Midlothian", 7 rows in the last 60 archive days) to "Hearts", read
  by `as_same` (The Odds API, API-Sports, `sports_check`) and `pw_same`.
- Tests: `test_confirm_moves.test_scotland_odds_api_names_map` (the live
  sco.1 board's twelve names against The Odds API's spellings),
  `test_apisports_miss` new-spellings lines.

## What to watch

The next build's confirm line for sco.1 should either move Saint Johnstone v
Rangers ("1 fixture(s) moved ... (1 on The Odds API's kick-off ...)") or name
the Odds API's own kick-off for it. Nothing else should change: no Card
constant (`CARD_RULE` 14), no model number.
