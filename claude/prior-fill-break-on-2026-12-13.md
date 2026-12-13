# The prior fill's break switched on: League One and League Two 2025-26 (13 Dec 2026)

Build session, 13 Dec 2026, 12:34 London. Follows
`claude/prior-fill-break-2026-12-13.md` and
`claude/prior-fill-break-window-2026-12-13.md`.

## The read that switched it on

The deploy of #775 (run 49111953283, 12:53 UTC), the first with the share
read to the break's last disagreement:

- en.3 2025-26: break 2025-11-06, 163 scored pairs before it clean, 86 of 97
  from it to 2025-12-29 disagree, 82 after that agree.
- en.4 2025-26: break 2025-11-08, 168 scored pairs before it clean, 96 of 106
  from it to 2025-12-29 disagree, 0 after.

Both are round 15, where both files change format, and every earlier pair
agrees: the condition the morning note set. ESPN, Betfred and SportyTrader
side with football-data on the examples (Reading 1-0 Stevenage, Blackpool
3-1 Cardiff).

## What changes

`sources.PRIOR_FILL_BREAK = True`. League One and League Two clubs are rated
from openfootball's 2025-26 rows to round 14 and football-data's results from
the break on, under the same one-way name map and duplicate guard, so a
season of about 552 games, where they had been rated from 2024-25 weighted
with 356 (en.3) and 276 (en.4) rows, the later ones mostly wrong. The build
log's lines should read "filled football-data from the break" with totals
near 552, and the "PRIOR en.3 / en.4 incomplete" lines go.

Both are core leagues, so Card legs and Daily List picks in them move with
the ratings. No model constant and no Card rule changes (CARD_RULE 14).
Monday's tune.yml fit season gains these games and gates itself.

## Roll back

`PRIOR_FILL_BREAK = False`.
