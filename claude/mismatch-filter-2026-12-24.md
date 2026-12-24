# Mismatch: a Daily List filter (24 Dec 2026)

Douglas turned down a new bar for the Daily List and asked for "sports fixtures
around the world on any given day that are going to win, have good odds, and
maybe even will win by a considerable margin", then "keep going along this
line". The list, its bar and the 1.05 college floor are untouched.

## The rule

`groupings.mismatch_flag`: the model's pick (never the draw) in one of
football-data's leagues, its average price 1.10 to 1.40, the other side at 9.0
or longer. No model bar and no Celtic's Law exclusion, because the replay had
neither. It is the `opp9` cut of `tools/prime_seasons.py`, registered on 1 Dec.

## Evidence (runs 51503654402 and 51505564572, five seasons)

| Cut | Won | By two or more | Average price | Best price | p(loss) at best | Ahead |
|---|---|---|---|---|---|---|
| opp9, the filter | 1,144 of 1,379 | 786 | +1.3% | +3.7% | 0.001 | 5 of 5 |
| homeFav, home at 1.20-1.30 | 461 of 578 | 314 | -0.8% | +1.6% | 0.229 | 4 of 5 |
| awayFav, away at 1.20-1.30 | 146 of 174 | 101 | +5.0% | +7.5% | 0.014 | 3 of 4 |

- `homeFav` was drawn from this autumn (165 of 196) and given its own pass mark
  before the past seasons were read: it failed on 2022-23 to 2025-26 (408 of
  514, +1.2% at best, p(loss) 0.285). Not built.
- Backing the margin does not pay: on the Asian handicap line `opp9` returned
  -6.8% at the average price and -3.9% at the best.
- On this site since September, football-data leagues: 97 of 116 by the
  record's own tally at the last price. The same prices outside those leagues
  lost (wider leagues 183 of 227, -1.7% at the best price), so the filter does
  not cover them.

The second run followed a fix: a helper added to `odds.py` shadowed `_num`,
which refuses prices of 1.0 or less. The unit suite caught it; the numbers did
not move.

## The page and the record

A button in the Daily List's Sport row (`mismatchOk`), shown whatever the
Confidence filter says; a game on neither tier shows as Board, as under Edge.
Archived as `mismatch`, graded in `record.json` `mismatch` (`mismatch_record`:
all, live from the first build with it, won by two or more, days). Display
only. No list, card, email or model reads it.
