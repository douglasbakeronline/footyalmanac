# Prime's football rule on five seasons (1 Dec 2026)

Douglas, 1 Dec 2026, after the November review deck and the rules back-test:
"so is prime selection the absolute best example of proven returns? or can
it be bettered?" Told that Edge is the better-proven and that Prime's football
half could be replayed on five seasons with the opposition condition beside
it: "yes".

Advisory. No rule, page, model or record changed.

## Why

Prime (`PRIME` in `index.html`, `prime-filter-2026-11-28.md`) was drawn from
one month of the results ledger and is measured on that month. On the ledger
as built 1 Dec 07:32 UTC (first recorded price, a price of exactly 1.00 left
out): 63 of 72, +3.8% at a level stake, a day-resampled range of -7.2% to
+12.7%, 9 of 10 since the filter went live. By sport: football 30 of 35
(+1.2%), NBA 18 of 22 (-3.3%), NFL 8 of 8, rugby 5 of 5, tennis 2 of 2.
Without the thirteen NFL and rugby winners it is 50 of 59 and 0.0%. The
ledger cannot say more than that, and football is the one sport with a free
price history.

## The tool

`tools/prime_seasons.py`. The model's pick (never the draw) wherever
football-data's average price for it is 1.10 to 1.40, both ends in, by season
and pooled, with the return at the average and the best price and a
day-resampled p(loss). Six cuts: `band` (every pick in the price band),
`prime` (the model at 80%+ as the row reads), `primeOpp9` (and the opposition
at 9 or longer), `primeNear` (and the model no more than 5 points above the
bookmakers), `opp9` (the opposition at 9+, any model number) and `model75`
(75 to 80%). `pairs_for` is the first half of
`card_legs_history.replay_split`, kept apart so the Monday report cannot be
disturbed. `--from-history card-legs-history.json` reads the legs tune.yml
commits, offline.

`.github/workflows/prime-seasons.yml` runs it on a pull request that touches
the tool, and by hand (`seasons`, default 2022-23,2023-24,2024-25). The cloud
sandbox cannot reach football-data.co.uk.

## The gate, written before the three past seasons were read

A cut holds when, pooled at the best price, it has 250+ legs, a positive
return and p(loss) 0.10 or less, and is ahead in four of the seasons that
gave it 20+ legs (`GATE_N`, `GATE_P`, `GATE_SEASONS`, `SEASON_MIN_N`). The
Edge flag's own standard.

## What was already seen: two seasons, 1.15+ only

From `card-legs-history.json` (30 Nov), whose legs passed the Card's gate, so
the 1.10 to 1.15 picks and anything the bookmakers rate under 60% are
missing. 2025-26 and 2026-27 to date, pooled:

| cut | picks | landed | model | bookmakers | average price | best price | p(loss) at best |
|---|---|---|---|---|---|---|---|
| band | 533 of 677 | 78.7% | 66.4% | 72.7% | +0.8% | +3.5% | 0.05 |
| prime | 53 of 64 | 82.8% | 83.0% | 77.2% | -0.1% | +2.5% | 0.32 |
| primeOpp9 | 46 of 55 | 83.6% | 83.3% | 78.1% | -0.2% | +2.2% | 0.32 |
| primeNear | 25 of 29 | 86.2% | 81.6% | 79.2% | +1.2% | +3.6% | 0.30 |
| opp9 | 283 of 339 | 83.5% | 69.8% | 76.1% | +2.3% | +4.9% | 0.03 |
| model75 | 76 of 92 | 82.6% | 76.8% | 75.1% | +2.5% | +5.0% | 0.14 |

By season, `prime`: 2025-26 44 of 54 (-1.9% average, +0.5% best); 2026-27
9 of 10. `opp9`: 2025-26 195 of 232 (+3.3%, +5.8%), 2026-27 88 of 107
(+0.1%, +2.8%).

The read so far, before the full run:

- Prime's football picks land as the model says (82.8% v 83.0%) and are
  level at the average price. The model's 80% bar is honest and is not where
  a return comes from.
- Adding the opposition condition to Prime changes nothing (55 of its 64
  picks already meet it).
- The opposition at 9+ with no model bar at all is the stronger cut, on five
  times the picks. That is the Edge flag's first line, which is where the
  five-season evidence already was (`edge-accas-2026-11-10.md`).
- Every favourite in the band returned +3.5% at the best price and +0.8% at
  the average: most of what any of these cuts shows is the best price.

## The five-season read

Run 46623081554 on pull request #625, 1 Dec 2026: 2022-23 to 2026-27 (to
date), 2,049 model picks priced 1.10 to 1.40. Pooled:

| cut | picks | landed | model | bookmakers | average price | best price | p(loss) at best | seasons ahead | gate |
|---|---|---|---|---|---|---|---|---|---|
| band | 1,617 of 2,049 | 78.9% | 69.2% | 74.4% | +0.3% | +2.8% | 0.014 | 5 of 5 | holds |
| prime | 270 of 326 | 82.8% | 83.9% | 80.4% | -2.5% | -0.4% | 0.54 | 2 of 4 | does not hold |
| primeOpp9 | 257 of 308 | 83.4% | 84.0% | 80.9% | -2.4% | -0.2% | 0.52 | 2 of 4 | does not hold |
| primeNear | 178 of 206 | 86.4% | 83.1% | 82.1% | -0.4% | +1.7% | 0.27 | 3 of 4 | does not hold |
| opp9 | 1,036 of 1,251 | 82.8% | 72.4% | 77.4% | +1.3% | +3.7% | 0.004 | 5 of 5 | holds |
| model75 | 252 of 307 | 82.1% | 77.0% | 76.1% | +2.0% | +4.4% | 0.06 | 3 of 4 | does not hold |

`prime` by season, average price then best: 2022-23 78 of 92 (-0.4%, +1.6%);
2023-24 44 of 52 (-1.0%, +1.3%); 2024-25 80 of 101 (-6.8%, -4.8%); 2025-26
57 of 69 (-2.6%, -0.2%); 2026-27 11 of 12 (too few to count as a season).

`opp9` by season: 232 of 281 (+1.8%, +4.2%); 213 of 256 (+2.1%, +4.3%); 282
of 344 (+0.3%, +2.5%); 210 of 250 (+2.3%, +4.8%); 99 of 120 (-0.4%, +2.2%).

What it says:

- **Prime's football rule does not hold.** Its picks land a point under the
  model (82.8% v 83.9%) and above the bookmakers (80.4%), which at an average
  price of 1.18 is a loss of 2.5% and level at the best price. Two seasons of
  four ahead. November's +1.2% on 35 football picks was inside that.
- **The opposition condition does not rescue it** (`primeOpp9`: 308 of its
  326 picks already meet it).
- **The opposition at 9+ with no model bar holds**: 1,251 picks, ahead at the
  best price in all five seasons, p(loss) 0.004. At the average price it is
  +1.3% with p(loss) 0.16, so the return is the best price. This is the Edge
  flag's first line, where the evidence already was.
- **The model's 80% bar costs return in this band.** Every pick in the band
  made +2.8% at the best price; the 80%+ picks among them -0.4%. They are the
  shortest priced (1.18 v 1.28) and the price has them right.
- "Best price" is the highest of the books in football-data's file. One
  bookmaker's account will not get it on every bet; the average price is the
  floor of what was on offer.

Not acted on: `PRIME` on the page, its wording ("A read of past results, not
a tested rule") and every rule. Whether the page should now say the football
half was tested and did not hold is Douglas's call.

## What it cannot replay

The Daily List's own bar (a tested rate of 80%, the blind-spot exclusions) is
not rebuilt, so `prime` is the model's number alone. football-data's leagues
are the main leagues of eleven countries, not the list's whole football
board. The NBA, NFL, rugby and tennis halves of Prime have no price history
before this autumn.

## Roll back

`git revert` the merge. Nothing reads the tool's output.
