# Football ratings from shots as well as goals (26 Dec 2026)

Douglas, 26 Dec 2026: "I want as many optimisations as possible without bookies
odds" and "We need to work within the variables of each sport to determine an
accurate rating". The largest gain a football model change has made on file.

## What it is

`shots.py`. For the 19 divisions football-data.co.uk counts shots for (England's
top four, Scotland's top two, the top two in Germany, Italy, Spain and France,
the top flights of the Netherlands, Belgium, Portugal, Turkey and Greece), a
side's goals for and against become 0.50 goals + 0.35 all shots + 0.15 shots on
target, each kind of shot at what that division scored from one last season.
Ratings only: results, tables, form and grading stay as played. The shrink is
1 rather than 4 (`shots.SHRINK`), because shots settle sooner, and the rating
has its own curve (`shots.CALIBRATION`); `calibration.json` stays the goals
model's. The files hold bookmaker prices too; none is read here.

## Evidence (`tools/shots_rating_eval.py`, CI run 51882355837)

Chosen on 2022-23 to 2025-26 pooled (27,271 fixtures), judged on 2026-27.

| Season | Log loss | p(worse) | Picked the result |
|---|---|---|---|
| 2022-23 | -0.0065 | 0.000 | 49.9% to 50.6% |
| 2023-24 | -0.0058 | 0.000 | 49.4% to 50.1% |
| 2024-25 | -0.0066 | 0.000 | 49.1% to 49.9% |
| 2025-26 | -0.0062 | 0.000 | 48.8% to 49.2% |
| **2026-27 (check, 3,022)** | **-0.0082** | **0.000** | 50.2% to 50.6% |

| All five seasons | Goals model | With shots |
|---|---|---|
| 80%+ | 413 of 498 (83%, quoted 85%) | 610 of 716 (85%, quoted 85%) |
| 85%+ | 172 of 203 (85%, quoted 88%) | 290 of 337 (86%, quoted 89%) |
| 88%+ | 81 of 96 (84%, quoted 90%) | 169 of 189 (89%, quoted 91%) |
| 90%+ | 39 of 46 (85%, quoted 92%) | 91 of 101 (90%, quoted 92%) |

On goals alone a higher number stopped meaning a likelier winner past 80%. With
shots it goes on climbing, so these leagues' list bar is 88%
(`build.LIST_MIN_SHOTS`): about nine in ten, and rare, some 40 picks a season
across all 19.

Tried beside it: shots on target alone or in larger shares, more or less of
either, the prior's hold at 3, 4 and 9, no form term. The replay's promoted
sides start at average; the live build carries their rating across as before.

## In the build

- `build.shot_ratings` pairs the files with the build's own results
  (`odds.match`, and the score must agree). 90% of last season and 60% of this
  one or the league stays on goals, whole. The build log says which: 19 of 19
  on 26 Dec, all but a handful of games paired.
- League fixtures only. Cups, Europe and every other league keep the goals
  ratings they were tested on.
- The files are posted about twice a week; a game not in them yet counts its goals.
- A row rated this way carries `shots: true`, archived with the prediction, and
  shows the tested rate of these five seasons (`ACCURACY_BANDS_SHOTS`).

## Known gaps

- `tune.py`, `backtest.py` and the weekly refits still replay the goals model,
  so their figures understate these leagues and never move `shots.py`.
- The other 200-odd football leagues have no free shot counts. API-Football
  has them, one call a fixture: a season is several days' allowance.

## Review

100 graded 60%+ picks carrying `shots`: landed against quoted, and against the
goals model replayed on the same games.

## Roll back

`shots.ON = False` puts every league back on goals; or `git revert` the merge.
