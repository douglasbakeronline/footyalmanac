# The gap between divisions in cup ties (22 Dec 2026)

Douglas, on Barnet 47% v Leicester City, a division above: "surely Leicester
... would be favourite". The bookmakers had Leicester at 56%. He was right
about the pattern: the model underrates the higher division's side in cups.

## Cause

`engine.LEAGUES` carries a hand-set strength per division (League One 0.66,
League Two 0.58). In a league it cancels out, so no league replay ever tested
it; `tune_domestic_cups.py` was built to and has no recorded run. Run today:
fitted gaps larger, gain -0.0160, but 53 check ties (gate 150), and it drops
every tie that went to extra time, which removes draws and overstates the gap,
and rates every club as its division's average.

## The fit

`tools/domestic_strengths.py`: openfootball's FA Cup, League Cup, DFB-Pokal,
Copa del Rey and Coppa Italia, 2018-19 on, each tie priced as of its own
morning through the live engine (prior carried across, this season blended in,
form, `cup_match`), scored at 90 minutes. One number: a stretch `g` of every
gap, 1.0 = hand-set. Split fixed first: fit to 2023-24, check after.

| Ties | n | log loss, live to 1.7 | p(worse) | higher side won | live said | 1.7 says |
|---|---|---|---|---|---|---|
| Fit, to 2023-24 | 973 | 0.9650 to 0.9428 | 0.001 | 59.8% | 47.6% | 56.2% |
| Check, 2024-25 and 2025-26 | 188 | 0.8902 to 0.8493 | 0.009 | 66.0% | 49.1% | 58.2% |

Each country's own best on the fit seasons: England 1.7, Germany 1.6, Italy
1.8, Spain 3.0 (35 ties). Leaving one season out gives 1.6 to 1.8 each time,
better on five of six held-out seasons. Less shrink on conversion (`k` 5 or 0)
is no better once `g` is fitted.

This season's graded cup ties through `build.cup_replay` (2 Oct to 20 Dec, an
offline build): applied to every country, 81 ties changed and it was level
(+0.0016): better in the four fitted countries (67 ties, -0.0179) and worse in
the rest (14, +0.0946). So it is held to the divisions the fit had ties for
(`engine.DOMESTIC_FITTED`), as `europe.json` is. That limit was drawn after
seeing those 14 ties. Every tie the fit never saw, in the fitted countries:
255, -0.0349, p(worse) 0.007. Gates (250, 0.30, 0.0005) pass.

## Change

`engine.DOMESTIC_STRETCH` 1.7, read by `engine.tie_strengths` for a tie
between two fitted divisions of one country. `build.py` and `cup_replay`
(`CUP_REPLAY_VERSION` 7) use it. League fixtures, a promoted or relegated
side's carried rating, continental ties, U21 sides and every other country are
unchanged. 1.0 switches it off.

Barnet v Leicester, offline: 43 / 27 / 30 to 39 / 28 / 34. Still level-ish:
Barnet are at home and 1.95 points a game. The fit was not pushed to flip it.

## Open

- `CUP_CALIBRATION` was fitted on the old gaps; it applies to API-Football
  cups, where two ties changed here. Re-read it on the version 7 replay.
- Whether a promoted or relegated side's carried rating wants the same stretch
  is a league question: the league replay can test it, and it was not touched.
- Live and fitted both still sit under what the higher side wins (58% v 66% on
  the check ties). Re-run the tool after the season.
