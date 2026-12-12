# Finished seasons openfootball stopped scoring, read from football-data (12 Dec 2026)

## What was found

The 16:49 UTC build's log (run 48999860206) carries 88 "PRIOR" lines. Seven
are core leagues whose 2025-26 prior is a quarter of a season:

| League | openfootball 2025-26 scored | listed | last scored |
|---|---|---|---|
| sco.1 | 63 | 198 | 2025-11-01 |
| at.1 | 71 | 132 | 2025-11-02 |
| be.1 | 104 | 240 | 2025-11-02 |
| gr.1 | 62 | 182 | 2025-11-03 |
| de.2 | 99 | 306 | 2025-11-02 |
| fr.2 | 116 | 306 | 2025-11-03 |
| es.2 | 131 | 462 | 2025-11-03 |

(read from `raw.githubusercontent.com/openfootball/football.json/master/2025-26/<code>.json`
today). Every fixture is listed; scoring simply stops in the first days of
November 2025, the same lag `claude/openfootball-lag-2026-11-13.md` found in
the 2026-27 files from 20 Sep. `build.pick_prior` reads such a season as
incomplete and rates those clubs from 2024-25 with the autumn of 2025-26
beside it, so every Scottish, Belgian and Greek top-flight rating, all
Card-reachable core leagues (Celtic v Hibernian at 74% is one), is missing
November 2025 to May 2026. The replays' fit season (`tune.load`, the Monday
refit, `card_legs_history.py`'s 2025-26 season) reads the same files, so its
2025-26 holds only those leagues' autumns.

The local fast build (no football-data) lists more seasons with unscored rows
dated before today: en.3, en.4, it.2, fr.1, nl.1, tr.1 2025-26 and es.2,
it.1, it.2, tr.1 2024-25. Most are likely a few postponed or abandoned
games; the CI line will say how many.

## What was built

`sources.prior_fill` and its hook in `fetch_season`: for a finished season
of a football-data main division (`odds.DIVS`) whose openfootball file has
unscored fixtures dated before today, football-data.co.uk's results for that
season are read (one cached file a league) and paired to openfootball's
fixtures with `odds.match` (same day or one either side, both names alike,
one clear candidate). All or nothing per league:

- at least `PRIOR_FILL_CHECK_MIN` (20) and 70% of openfootball's scored rows
  must pair, and no more than 2% of those may disagree on the score;
- every football-data name maps to exactly one openfootball name and back;
- a result after the file's fixtures (Scotland's split rounds) is added only
  under that map, and one matching a scored copy within 14 days is that copy;
- every row keeps openfootball's spelling, so nothing downstream sees a new
  name.

`PRIOR_FILL` is False: the build log prints one "PRIOR FILL" line per season
saying what it would do (scored, paired, agreeing, would fill N + M) or why
it refused, and the ratings are unchanged. Austria (no football-data main
file) is not covered.

Checked here on the real sco.1 and gr.1 files against football-data-style
spellings (Hearts, St Mirren, OFI Crete, Levadeiakos, Kifisia): 63 of 63 and
62 of 62 pairs, 135 and 120 rows to fill, no refusal. The sandbox cannot
reach football-data.co.uk, so the real read is the next CI build's line.

## What the next session does

Read the "PRIOR FILL" lines on the first deploy after the merge. If every
line it would apply shows the pairs agreeing and no surprise refusal, set
`sources.PRIOR_FILL = True` in a release. That changes the ratings of every
club in those leagues and the Monday refit's fit season (it gates itself);
`CARD_RULE` is untouched and no Card constant moves. A refusal names its
cause (a spelling for `odds.ALIASES`, or a real disagreement to leave alone).

## Also read today

Celtic v Hibernian (74%, sco.1, 13 Dec), the leg #761 watched: The Odds
API's `soccer_spl` slate (9 events) does not list it ("oneName"; near:
Hibernian v St Johnstone 19 Dec, Aberdeen v Celtic 20 Dec, Hearts v
Motherwell 13 Dec), and no other source priced it. Not a spelling. Whether
the game has moved (a cup date) is not settled from here.
