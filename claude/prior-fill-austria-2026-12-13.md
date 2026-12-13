# The Austrian Bundesliga's 2025-26 prior, read from football-data's extra file (13 Dec 2026)

## What was found

The 23:20 UTC build of 12 Dec (run 49039562393) still prints

    PRIOR at.1: 2025-26 incomplete (71 of ~194), rated from 2024-25 weighted with those 71

after `sources.PRIOR_FILL` went on. Austria is a core league (Card-reachable),
and `claude/prior-season-fill-2026-12-12.md` left it out because football-data
has no main-division file for it. openfootball's `2025-26/at.1.json` (read
from raw.githubusercontent.com today) lists 132 fixtures, the 22 regular
rounds only, 71 scored, the last on 2 Nov 2025; none of the 60 championship
and relegation round games is listed. Every Austrian rating (Salzburg, Sturm,
Rapid, LASK, Austria Wien...) misses November 2025 to May 2026.

football-data.co.uk carries Austria in its extra-league family, `new/AUT.csv`
(Country, League, Season "2025/2026", Date, Home, Away, HG, AG), the same
format `sources.FDX` already reads for Poland and Switzerland.

## What was built

- `sources.PRIOR_FILL_FDX` `{"at.1": ("AUT", "Austria", "Bundesliga")}`:
  `_prior_fill_fetch` reads that file through `_fdx_text` (cached, last good
  copy on an outage) and `fd_result_rows(season=, league=)` keeps the one
  season and league.
- The same all-or-nothing `prior_fill`: 70% of openfootball's scored rows
  paired, no more than 2% disagreeing, a one-to-one name map, split-round
  results appended only under that map, openfootball's spelling kept.
- `sources.PRIOR_FILL_TRIAL` `{"at.1"}`: a league on trial logs "would fill"
  and keeps openfootball's rows, as the first leagues did before their read.

Name check here (`odds.name_sim`, football-data's usual Austrian spellings v
openfootball's): Salzburg / RB Salzburg, Rapid Vienna / Rapid Wien, Austria
Vienna / Austria Wien, Hartberg, Altach, Tirol, Ried all 1.0; Blau-Weiss
Linz 0.9; "BW Linz" would be 0.67, still above the 0.5 bar. The Vienna derby's
cross pairing is 0.64, so the right pairing wins by the 0.25 margin. The
sandbox cannot reach football-data.co.uk, so the real read is CI's.

## What the next session does

Read the deploy log's "PRIOR FILL at.1 2025-26" line. Expected: about 71 of 71
scored pairs agreeing, about 61 unscored filled and about 60 appended (some
192 in all). If so, take "at.1" out of `PRIOR_FILL_TRIAL` in a release. A
refusal names its cause (a spelling for `odds.ALIASES`, or a real
disagreement to leave alone). No Card constant moves; `CARD_RULE` stays 14.
