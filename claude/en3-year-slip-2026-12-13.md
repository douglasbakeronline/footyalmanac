# League One's 2025-26 file dated half the season a year early (13 Dec 2026)

## What was found

The finished-season fill (`claude/prior-season-fill-2026-12-12.md`) refused
League One and League Two ("a third of the pairs disagree"). Reading
openfootball's 2025-26 `en.3.json` (raw.githubusercontent.com, today): rounds
1-22 are dated August to December 2025, rounds 24-46 January to May **2025**,
a year before they were played. 276 of the 552 fixtures carry the slipped
year, 85 of them scored (rounds 24-31, the last a 7 Feb game).

Every 2024-25, 2025-26 and 2026-27 file of the nineteen core and English
leagues was checked for a date outside its season (1 July to 30 June):
League One 2025-26 is the only one.

What it cost: the 85 results sat before the season they belong to (inside
2024-25's calendar), so the prior's date order and any recency read were
wrong for every League One club, the fill could not pair them, and the gap
check counted 191 unplayed "spring 2025" fixtures.

## What was built

`sources.season_date`, applied to every openfootball JSON row `fetch_season`
reads: in a two-year season "Y-(Y+1)", a date in January to May of year Y
moves to year Y+1. A calendar-year season, a date in June to December, a date
in any other year or an invalid day is kept as written. A season that needs
it prints one line in the build log ("PRIOR FILL en.3 2025-26: 276 fixture(s)
dated a year before the season re-dated into it"). Checked on the real file:
356 results, 1 Aug 2025 to 7 Feb 2026. `tests/test_season_year_typo.py`.

## What it does not settle

The fill's refusal of League One and League Two. League Two's file has no
year slip and still disagreed on 96 of 274 pairs, so the disagreement is
something else (openfootball's scores or football-data's); the next CI line
for en.3 will read with the January and February games paired too. Neither
fill is forced.

No Card constant moves; `CARD_RULE` stays 14. League One clubs' ratings move
a little (the same 356 results, in the right order).
