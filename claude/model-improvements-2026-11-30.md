# Model improvements, 30 Nov 2026

Douglas, 30 Nov 2026: "Can you make any other suggested improvements to the
model? We want a higher rate of accurate ratings that is better at predicting
winners and also highlights potential upsets."

Follows `claude/model-reevaluation-2026-11-28.md`. Everything below was fitted
on the 2024-25 season and judged on games the fit never saw: the check season
(2025-26) and this season so far (rule 3). Nothing was fitted on the record.
Re-run with `python3 tools/elo_extras_eval.py`.

## What shipped

Three additions to `sports.Elo`, each a key in `sports.json` `params`, written
by `sports.py --tune` from `sports.sport_extras`.

### 1. The summer pull goes to a team's own level (`oppMix`)

`regress` pulled every team towards 1500 at the summer break. In the college
sports that squeezes a strong conference and a weak one together every
autumn, so the favourite in an early cross-conference game starts under-rated.
With `oppMix` the target is `1500 + oppMix x (mean rating of last season's
opponents - 1500)`: the level of the company a team keeps, with no conference
table to maintain. A team with fewer than `OPP_MIN_GAMES` (5) games last
season is pulled to 1500 as before. `sports.OPP_MIX`: college basketball 1.0,
college football 1.0.

Chosen on the fit season from mix (0.5, 1.0) x regress (0.25, 0.35, 0.5), the
curve refitted for each (rule 4). College basketball keeps its early K and
moves regress 0.25 to 0.35; college football moves regress 0.25 to 0.5 and
takes an early K of its own.

### 2. A faster start for college football and rugby (`earlyK`)

`sports.EARLY_K`: college football x1.5 for a team's first 4 games after the
summer, rugby x2 for 6. College basketball's (x1.5, 6) is unchanged.

### 3. Rugby's club home advantage (`hfaPool`)

Rugby's three pools never meet and do not share a home advantage: club sides
win 71% at home, internationals 57%. One number (100, the top of the old
grid) under-rated every club home side. `sports.HFA_POOL` gives the club pool
150; internationals and Super Rugby keep 100 (a pool needs
`HFA_POOL_MIN_N` 250 fit-season games to take its own; they have 67 and 82).

The fit season's best was 175, by 0.0019 (0.5412 v 0.5431 on 666 games:
noise). 150 was taken as the smaller step because 175 over-quoted the top on
later games (check 80%+ 84.1% landed v 87.7% quoted, z -1.8; this season's
65%+ five points over) and 150 does not (85.6% v 87.2%; one point over). That
choice read the check season, in the cautious direction (rule 9).

## The numbers, against what was live

Log loss, lower is better; p(worse) from the paired bootstrap; "picked the
winner" on decided games; the 65%+ gap is quoted minus landed (positive is
over-quoting).

| sport | window | games | log loss | p(worse) | picked the winner | 65%+ gap |
|---|---|---|---|---|---|---|
| College basketball | check | 5,814 | 0.5463 to 0.5433 | 0.00 | 70.7% to 70.8% | +1.8 to +1.9 |
| | this season | 1,339 | 0.4920 to 0.4830 | 0.00 | 75.2% to 75.1% | +2.0 to +2.6 |
| College football | check | 1,032 | 0.5396 to 0.5253 | 0.00 | 72.8% to 73.6% | -3.8 to -5.0 |
| | this season | 778 | 0.5697 to 0.5629 | 0.07 | 71.3% to 72.0% | -0.1 to -0.1 |
| Rugby | check | 731 | 0.5609 to 0.5487 | 0.01 | 71.8% to 74.0% | -3.6 to +0.9 |
| | this season | 140 | 0.5582 to 0.5394 | 0.05 | 68.6% to 70.7% | -3.0 to +1.0 |

The strongest picks, which is what the Daily List takes:

| sport | window | strongest | landed before | landed after |
|---|---|---|---|---|
| College basketball | this season | 300 | 95.7% | 96.7% |
| | this season | 600 | 90.5% | 91.8% |
| | check | 600 | 96.7% | 97.5% |
| College football | check | 200 | 93.0% | 94.5% |
| | this season | 200 | 85.5% | 87.5% |
| Rugby | check | 50 | 92.0% | 94.0% |
| | this season | 50 | 86.0% | 90.0% |

College basketball's gain is in how sure it is, not in which side it picks:
this season 90%+ picks go from 332 (94.6% landed) to 382 (95.8%).

## What to know before trusting it

- **College football misses the honesty guard by 0.2 of a point** on the check
  season, in the under-quoting direction: its 65%+ picks landed 5.0 points
  above their quote, 3.8 before (the guard allows the gap to widen by one
  point). This season both are on quote. Rule 3's three gates pass. College
  football stays off the Daily List (`LIST_OFF`); its stored bar reads 80%.
- **College basketball's 60 to 80% band is no better and this season worse**:
  60-70% picks landed 55.9% v 64.9% quoted on 222 (61.1% on 234 before); at a
  neutral court 60-80% picks landed 55.8% v 66.7% on 129. On the check season
  the bands are unchanged. The stronger picks leave that band, and what stays
  is harder. It is under the list bar (85%); the January re-read in the
  re-evaluation note stands.
- **Rugby's Daily List bar moves from 70% to 85%** (`list_threshold`, the
  repo's own rule: the 80-85% band landed 79.2% on 87 check picks, one pick
  under the 80% it needs). The model now quotes club home sides what they are
  worth, so the same games carry higher numbers and each band lands nearer
  its quote. On the check season the list goes from 331 picks landing 83% to
  138 landing 88%; the rest are in the reserve.
- `GRID_SPORT` pins college football and rugby at their live K, home
  advantage and margin setting: each addition was tested on those alone.

## Tested this round and not shipped

| idea | read | verdict |
|---|---|---|
| NBA back-to-back (a rest term) | fit season better, check +0.0024, p(worse) 0.87 | rejected |
| Early K for the NBA | nothing on the fit season (-0.0001) | rejected |
| Early K for the NFL | fit +0.0027, check -0.0022, p(worse) 0.76 | rejected |
| `oppMix` for the NBA and the NFL | nothing on the check season (-0.0003, 0.0000): no conferences of unequal strength | left out |
| Rugby club home advantage 175 | best on the fit season, over-quotes the top later | 150 taken |
| Rugby home advantage for internationals, Super Rugby | 67 and 82 fit games | too few |
| College basketball without its early K (mix 1.0, regress 0.5) | the fit season's best (0.5455 v 0.5461 with it), check 0.5444 v 0.5433 | early K kept: the incumbent, and better on the check season |

## The bookmakers' number (not built: Douglas's decision)

Advisory only, read on the results ledger and nothing shipped from it. A
blend of the model's chance and the bookmakers' fair chance was fitted on the
first half of the priced picks by date and judged on the later half:

| | picks judged | weight on the model | weight on the bookmakers | log loss: model | bookmakers | blend |
|---|---|---|---|---|---|---|
| football | 4,242 | -0.03 | 1.05 | 0.6656 | 0.6466 | 0.6466 |
| college basketball | 512 | -0.31 | 1.29 | 0.6222 | 0.5446 | 0.5392 |
| every sport | 5,013 | -0.02 | 1.08 | 0.6457 | 0.6182 | 0.6184 |

Once the bookmakers' price is known, the model's number adds nothing
measurable in football or college basketball. College football, the NBA and
tennis are too thin to read (95 to 140 picks judged; there the model holds
its own). The list takes no bookmaker input by Douglas's standing decision;
this is the largest accuracy gain on file and it is his call, not a
session's. Short of that, Upset watch (below) shows the gap without letting
it into a model.

## Upset watch

Picks the model rates above the bookmakers land at the bookmakers' rate, in
every sport (ledger, 60%+ picks with a first real price, college basketball
left out because its November fault dominated it):

| model against bookmakers | picks | landed | model | bookmakers |
|---|---|---|---|---|
| 10+ under | 164 | 78.7% | 66.1% | 80.7% |
| 5 to 10 under | 240 | 80.4% | 69.0% | 76.3% |
| within 5 | 790 | 73.3% | 71.5% | 71.3% |
| 5 to 10 over | 279 | 62.4% | 70.8% | 63.7% |
| 10 to 15 over | 112 | 61.6% | 69.4% | 57.2% |
| 15+ over | 82 | 61.0% | 69.0% | 47.3% |

That is the one upset signal the record supports. Table position and form,
team news, hot form and the mismatch rule were each tested and add nothing
(`claude/bookies-mark-2026-11-20.md`). The page's Upset watch filter is built
on it: `claude/upset-watch-2026-11-30.md`.

## Still to do

- Tennis: `price_match` ignores best-of-five. Test a best-of-five lift for
  men's Grand Slam matches on the Sackmann archive before the Australian Open
  (mid January).
- Football: ratings from shots or expected goals (API-Football carries them).
  Cannot be tested from a cloud sandbox; needs a workflow run.
- The NFL home advantage, pre-registered for after the Super Bowl.
- College basketball's 60 to 80% band and the early neutral slope, January.

## Roll back

`git revert` the merge. Or take a sport out of `OPP_MIX` / `HFA_POOL` /
`EARLY_K`, restore its `GRID_SPORT` line, and run
`python3 sports.py --tune --only <sport>`.
