# Austria's 2025-26 prior filled, and refused fills name their disagreements (13 Dec 2026)

## Austria off trial

The first CI read of the Austrian Bundesliga's fill (`claude/prior-fill-austria-2026-12-13.md`),
deploy run 49061183242 (03:22 UTC, 13 Dec):

    PRIOR FILL at.1 2025-26: openfootball scored 71 of 132 fixtures (last 2025-11-02);
    football-data 192 results, 71 of 71 scored pairs agree; would fill 58 unscored
    + 63 after the file's fixtures (192 in all)
    PRIOR FILL at.1 2024-25: ... 192 of 192 scored pairs agree; would fill 0 + 0

192 is the season's full count (22 regular rounds of six, 132, plus ten
championship and ten relegation rounds of three, 60). Every scored pair
agrees and no name was refused, the note's condition for taking it off
trial. `sources.PRIOR_FILL_TRIAL` is now empty: from the next build every
Austrian club (Salzburg, Sturm, Rapid, LASK, Austria Wien...) is rated with
its November 2025 to May 2026 results. 2024-25 needs nothing (one unscored
fixture, which football-data does not list either).

## The English refusals, named

The same run, after the League One year-slip fix (#770):

    PRIOR FILL en.3 2025-26: ... 256 of 342 scored pairs agree; refused: 86 of 342 scores disagree
    PRIOR FILL en.4 2025-26: ... 178 of 274 scored pairs agree; refused: 96 of 274 scores disagree

openfootball's `2025-26/en.4.json` (read here today): 564 rows, rounds 1-23
scored (276 results, 2 Aug to 29 Dec 2025), round 24 listed twice (12
duplicate unscored pairs), no date outside the season. A pair is matched on
the date (a day either side) and both names in order, and the name map is
one-to-one (no clash), so a third of the pairs carry a different score in the
two sources. Which source is wrong could not be read here: the sandbox cannot
reach football-data.co.uk, and the fetch tool's request for the CSV was not
answered.

So a refused line now names up to `PRIOR_FILL_DIFFER_KEEP` (4) disagreeing
pairs with both scores and dates, and counts how many are the same score
reversed (a home/away swap in one source). The next CI line tells a swapped
score, a date drift or a wrong file from noise. Neither fill is forced; the
2% bar stands.

## What it changes

Austrian ratings move (a full prior season in place of half). Austria is a
core league, so its Card legs read on the fuller rating. No model constant,
calibration or Card constant moves; `CARD_RULE` stays 14. Roll back Austria
by putting "at.1" back in `PRIOR_FILL_TRIAL`.

## Next

Read the next deploy log's en.3 / en.4 refused lines. If the disagreements
are mostly reversed scores, the reversed source is identified by the
openfootball text schedule or ESPN in CI; a fill is never forced past the bar.
