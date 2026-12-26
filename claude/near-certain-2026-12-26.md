# Near certain: higher Daily List bars, best of five, a points rating (26 Dec 2026)

Douglas, 26 Dec 2026, on that day's list: "We need to change our model rating
and improve it", then "I want as many optimisations as possible without bookies
odds", "The daily list has to be near guaranteed winners from all sports
fixtures" and "We need to work within the variables of each sport to determine
an accurate rating".

No bookmaker number was used to choose, fit or judge anything here.

## Shipped

**1. The Daily List's bars** (`build.LIST_MIN`, `LIST_MIN_AFX`,
`build_tennis.LIST_MIN`, `sports.LIST_FLOOR`). What drops out goes to the reserve.

| Sport | Was | Now | At the new bar, fit / check season |
|---|---|---|---|
| Football leagues | 80 | 85 | core replay 24 of 36 / 5 of 6 (see below) |
| Internationals, ranked too | 75 | 85 | no replay read at this bar |
| Wider leagues | 75 | 85 | no replay on file |
| Tennis ATP / WTA | 80 / 75 | 85 / 85 | 91%, 95% / 92%, 92% |
| NBA | 75 stored, 80 live | 85 | 89% / 88% |
| NFL | 80 | 85 | 9 of 11 / 12 of 12 |
| Rugby | 85 | 90 | 92% / 94% |
| College basketball | 85 | 85 | 91% / 93% |

A ranked international still needs 75% on the model's own number (`RANK_OWN_MIN`).

On the published record, 10 Nov to 25 Dec, every sport (the college picks the
page hid for price included): the list as flagged 870 of 953, every pick right on
12 of 45 days; the same picks at 85%+ 750 of 805, 16 of 45. A tally, not a fit.

**Football is the weak point.** The published record at 85%+ is 77 of 83 against
72 of 85 at 80-85%, but on the core leagues' replay 85%+ landed no better than
80%+ (29 of 42 v 97 of 119). The bar is Douglas's demand for a stricter list,
not a proven gain there. Review at 50 graded football list picks from 26 Dec.

**2. Men's Grand Slams as best of five** (`build_tennis.best_of_five`,
`five_from_three`). The set chance is read back out of the best-of-three number
and played over five; nothing fitted. 2023 -0.0102 log loss (522), 2024 -0.0152
(520), 2025 -0.0087 (516), p(worse) 0.00 each, 2026 -0.0075 (250, 0.08). At
85%+: 248 of 264 landed over the four. `tools/tennis_best_of_five.py`. In
place for the Australian Open. Only the four tournament names in
`BEST_OF_FIVE`, main draw.

**3. College football: attack and defence in points beside the Elo**
(`sports.POINTS`, `Points`). Check 2025-26 0.5253 to 0.5175 (p(worse) 0.00, 1,032
games), this season 0.5631 to 0.5549 (0.00, 810). It picks slightly fewer winners
(73.6% to 72.7%, 72.2% to 71.7%); the gain is in how sure it is. Added on top
of the Elo at full weight it over-quoted (80-90% picks 75.7% v 85.0% this
season), so the Elo's share comes down to 0.72. Still off the list (`LIST_OFF`).
`tools/points_rating_eval.py`.

## Tested and not shipped

| Idea | Read |
|---|---|
| Points rating, NBA | check -0.0007, p(worse) 0.39; this season +0.0041 |
| Points rating, rugby | check -0.0043 (0.09), this season +0.0030 (0.73) |
| Points rating, NFL; college basketball | check -0.0008 (0.42); -0.0005 (0.20) |
| Rest gap, back-to-back, last five against expectation, all five sports | none passes the check season and this one |
| Football: a goal-margin Elo carried over seasons, as a second opinion on expected goals | fit -0.0002 (0.18), check -0.0009 (0.01): more 80%+ picks (94 to 115, 25 to 30) landing at the same rate, so nothing for the list |
| The same on the win / away split with its own curve | fit -0.0005 (0.07), check -0.0011 (0.03): passes narrowly, same verdict at the top |

## Being tested

Football ratings from shots and shots on target as well as goals, on
football-data.co.uk's season files, four fit seasons and this one
(`tools/shots_rating_eval.py`, `shots-rating-eval.yml`; CI only).

## Not changed

The learning loop still rates college basketball and the NBA with the
bookmakers' line (Douglas's calls of 9 and 24 Dec). `learn.MARKET = False`
turns both off. The football model, its calibration, Celtic's Law, every
published record, the reserve's floor.

## Roll back

`git revert` the merge.
