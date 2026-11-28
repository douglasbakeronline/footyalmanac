# The model re-evaluated: what a quoted chance is worth in every sport (28 Nov 2026)

Douglas, 28 Nov 2026, after a week of lost accumulators: "I feel that perhaps
some sports are inconsistent and we're getting a lot wrong. So I want a
complete re-evaluation of the model and the confidence we are giving fixtures
across all sports."

## The answer in four lines

- The quotes are honest in every sport bar one fault. At 70%+ every sport
  lands within a standard error and a half of its quote, and the Daily List
  has landed 88% against 87% quoted since September (734 of 832).
- The one real fault is **college basketball on a neutral court**. It is the
  whole of the last fortnight's slump, and college basketball is two thirds
  of the list's volume, so it is what he has been feeling.
- Its tested fix had been sitting switched off since 27 Nov, waiting for a
  by-hand refit. **Switched on in this release.**
- Three smaller inconsistencies are measured below and not changed, each
  with the test that would settle it. Two were decisions for Douglas, and he
  took them that evening ("Yes and push"): see "Douglas's answer" below.

## Method

`tools/confidence_review.py` (new, advisory). Two reads:

1. The live record, every graded pick (`record-graded.json` 15,953 football
   from 20 Aug, `tennis-record.json` 1,519, `sports-graded.json` 2,227):
   landed v quoted by sport, confidence band and the segment each sport
   splits on, strict win test, z against the quotes. A tally (Rule 1).
2. `--replay`: each Elo sport replayed with its live parameters and curve on
   the fit season (2024-25), the check season (2025-26, never fitted on) and
   this season. A gap that shows on the check season is the model's. A gap
   on the record alone may be luck.

Football's replay (`tune.py`, `tools/home_away_tilt.py`) was re-run on the
check season as it stands: 1,792 fixtures, double October's 902.

## The record by sport

| 70%+ picks | Picks | Landed | Quoted | Gap | z |
|---|---|---|---|---|---|
| Football | 844 | 78.8% | 77.4% | +1.4 | +1.0 |
| Tennis | 407 | 81.3% | 78.9% | +2.4 | +1.2 |
| College basketball | 799 | 83.0% | 84.3% | -1.3 | -1.0 |
| College football | 227 | 77.5% | 80.6% | -3.1 | -1.2 |
| NBA | 94 | 80.9% | 77.5% | +3.4 | +0.8 |
| NFL | 41 | 87.8% | 77.8% | +10.1 | +1.6 |
| Rugby | 40 | 90.0% | 81.8% | +8.2 | +1.4 |

| Daily List picks | Picks | Landed | Quoted | z |
|---|---|---|---|---|
| Football | 231 | 82.3% | 82.1% | +0.1 |
| Tennis | 120 | 82.5% | 82.6% | -0.0 |
| College basketball | 387 | 92.8% | 91.6% | +0.8 |
| College football (off the list since 19 Oct) | 41 | 73.2% | 82.0% | -1.5 |
| NBA | 27 | 88.9% | 84.4% | +0.6 |
| Rugby | 33 | 97.0% | 83.1% | +2.1 |

Week by week on the ledger, 70%+ picks without college basketball have landed
above their quote in every one of the last five weeks (81% to 85% v 78 to
79%). With it, the last two weeks fall to 81.5% v 82.2% and 78.0% v 81.8%.

## The fault: college basketball on a neutral court

| College basketball, live, 60%+ | Picks | Landed | Quoted | z |
|---|---|---|---|---|
| Home pick | 817 | 84.2% | 82.2% | +1.6 |
| Away pick | 55 | 58.2% | 70.1% | -2.0 |
| Neutral court | 171 | 57.9% | 71.8% | -4.1 |
| ... the side ESPN lists first | 120 | 53.3% | 72.8% | -4.9 |
| ... the side ESPN lists second | 51 | 68.6% | 69.4% | -0.1 |

The last two rows are the diagnosis. The early-season curve adds +0.31 in
log-odds for the home side (November home sides win more than the ratings
say). On a neutral court there is no home side, and the curve gave the +0.31
to whichever team ESPN names first: about seven points of confidence for
nothing. The side listed second, which never got it, lands on quote.

It was invisible until the tournament fortnight:

| Week from | 60%+ picks | On a neutral court | Landed | Quoted | z |
|---|---|---|---|---|---|
| 2 Nov | 296 | 6% | 84.5% | 80.2% | +1.9 |
| 9 Nov | 285 | 6% | 81.1% | 79.7% | +0.6 |
| 16 Nov | 264 | 15% | 76.5% | 80.8% | -1.8 |
| 23 Nov | 197 | 48% | 69.0% | 78.3% | -3.3 |

The bookmakers saw it. On the 490 graded college basketball games with
ESPN's moneyline on file (kept since 16 Nov), the model's log loss is 0.606 against their 0.526, and the
158 picks the model rated 10+ points above them landed 47% (model 72%,
bookmakers 52%). College football (82 games, 0.515 v 0.527) and the NBA (83,
0.657 v 0.661) are level with the bookmakers.

### Switched on: the curve without its home term at a neutral site

`sports.NEUTRAL0`, built and tested on 27 Nov
(`claude/ncaab-neutral-intercept-2026-11-27.md`), inert until a
`sports.py --tune --only ncaab` run wrote the flag. Run here, at Douglas's
request for the re-evaluation. The refit printed what the note said it
should: early curve a 0.3151, b 1.0099, late a -0.063, b 0.9106, list bar 85%.

| | Games | Log loss | Gain | p(worse) |
|---|---|---|---|---|
| Check 2025-26 (the gate) | 5,814 | 0.5475 to 0.5466 | 0.0009 | 0.03 |
| This season | 1,243 | 0.4967 to 0.4935 | 0.0032 | 0.06 |

On the 291 college games on the board at the switch: the 266 at a venue move
by under a point (the curve is now fitted on venue games alone); the 25 at a
neutral court lose 3 to 7 points for the side listed first, five picks change
side, and reserve-level neutral picks fall from 14 to 9.

### What it does not mend

Neutral picks at 80%+ come back to quote on this season's replay (28 picks,
86% v 86%). Neutral picks at 60 to 80% do not: 141 picks, 52.5% landed v
68.1% quoted (z -4.0). These are November tournament games between sides from
different conferences that the ratings have never seen meet.

The fix for that is a flatter slope at a neutral court in November and
December (0.71 against 1.01, fitted on 2024-25's 376 such games, standard
error 0.135). A session tested it this morning and rejected it by the letter
of the gate (`claude/ncaab-neutral-slope-2026-11-28.md`): the gain on the
check season is 0.0003 against the 0.0005 bar. The bar is an average over
every game and this touches six in a hundred. On the games it touches:

| Early-season neutral games, slope v the curve now live | Games | Log loss | p(worse) | 60 to 80% picks before | After |
|---|---|---|---|---|---|
| Check 2025-26 | 349 | 0.6374 to 0.6328 | 0.26 | 63.5% v 68.8% | 66.9% v 67.4% |
| This season | 252 | 0.6909 to 0.6744 | 0.01 | 52.5% v 68.1% | 60.0% v 66.8% |
| Both, neither fitted on | 601 | 0.6598 to 0.6503 | 0.02 | 58.7% v 68.5% | 64.0% v 67.2% |

Not shipped with the review: the gate failed and Rule 3 is the rule. It was
put to Douglas as his call, as with the Card rules. The case for: same sign
in three seasons, 601 unseen games at p 0.02, and it only ever lowers a
quote. The case against: one more exception to the gate. He switched it on
that evening (below).

## The smaller inconsistencies, measured and left

### College basketball's middle bands (60 to 80%)

On the check season, never fitted on, 60 to 80% calls landed 66.6% against
69.9% quoted (2,516 games, z -3.6), home picks worst (66.5% v 70.6%),
in both halves of the season. The top band runs the other way (90%+: 95.2% v
94.0%). The curve was fitted on 2024-25, where the middle landed on quote,
and the fit window is now a season stale: `sports.FIT` is 2024-25 and
`CHECK` 2025-26, set when 2025-26 was the newest season.

Tested here, not shipped: the same curve fitted on both completed seasons
and judged on this season's replay (1,243 games, log loss 0.4967 live before
this release). The line alone: 0.4947, p(worse) 0.20. With the neutral slope
above: 0.4904, p(worse) 0.00, home picks at 60 to 80% still 68.4% v 71.4%.
With a cubic term as well: 0.4903, home picks 69.8% v 71.2%. So most of the
gain is the neutral slope again and the cubic is what straightens the middle.
It needs a decision
first, because it moves the windows `sports.py` caps on purpose (bug 16,
25 Oct): football already fits on the last completed season and checks on
the current one's replay; the Elo sports do not. Worth settling before
January, when the late-season curve takes over: on the check season it
over-quoted home picks at 60 to 80% by five points (998 games, z -3.6).

### Football: two points too modest, in the safe direction

Every band lands above its quote (60 to 70%: 66.3% v 64.2%; core leagues at
60%+: 72.9% v 67.3%, z +3.1). Away picks carry most of it (50.6% v 44.8%,
4,075 picks, z +7.7) and draws are quoted too often (26.6% v 24.4% happened).

- The weekly gated refit is already walking the curve sharper (1.135 / -0.30
  on 30 Sep to 1.085 / -0.20 on 23 Nov). Leave it to the gates.
- The home/away tilt was re-run on the larger check season and fails more
  clearly than in October: `ha_scale` 0.90 is level on the fit season and
  worse on the check (+0.0004, p(worse) 0.82, 1,792 fixtures). Stays rejected.
- This season simply has fewer draws in the core leagues (23.1% v 26.3%
  quoted on the replay). `RHO` towards zero wins on the check season and
  loses on the fit season, so nothing to fit.

A football 75% is worth slightly more than it says. It costs list places,
not bets.

### NFL: the home advantage

Home picks at 60 to 80% have landed 51% against 69% (37 picks, z -2.3) and
the check season leans the same way (109 games, 65.1% v 69.4%). The live
home advantage is the default 50 points. At 25, all else live: fit -0.0019
(p(worse) 0.32), check -0.0029 (0.26, 317 games), this season -0.0049 (0.18,
167). At 35: -0.0017, -0.0023 (0.18), -0.0035 (0.13). It clears the gate on
317 games by a whisker and moves a home quote about three points, a fifth of
the live gap. Not shipped on that. Pre-registered: after the Super Bowl, if
25 or 35 beats live on the 2026-27 replay at the gate (250+ games, p(worse)
0.30 or under, gain 0.0005+), pin it in `GRID_SPORT["nfl"]` and refit.

### Rugby: club home advantage is bigger, internationals' is not

Rugby is the one sport clearly above quote (80%+: 26 of 26; home picks
82.9% v 71.0%, z +2.3; away picks 11 of 22 v 62%). The fitted home advantage
sits on the grid's top edge (100). A wider grid picks K 16 and 150 points and
passes the gate overall (check -0.0057, p(worse) 0.12), but by pool:

| Check season | Games | Gain | p(worse) |
|---|---|---|---|
| Club (Premiership, URC, Top 14, cups) | 560 | 0.0100 | 0.03 |
| Internationals | 88 | -0.0082 | 0.71 |
| Super Rugby | 83 | -0.0079 | 0.67 |

The fit season splits the same way. One number would improve the club game
and worsen the tests, so it is not shipped. The right change is a home
advantage per pool (`Elo.predict` reads one `hfa`), tested pool by pool.

### College football, NBA, tennis

On quote, live and on the replay. College football's list shortfall (30 of
41) is the October run that took it off the list; on this season's replay
its 80%+ calls have landed 85.7% against 86.7% quoted (196 games). Tennis is on
quote on both tours at every band from 50% up.

## Why it has felt worse than this

- The pick most likely to be on a slip was the one with the fault: college
  basketball is 387 of the 832 list picks, and last week half of its 60%+
  picks were at a neutral court.
- Accumulators compound an honest number. Ten list picks at the list's 87%
  land together about one day in four; thirteen about one in six. The list
  landing as quoted and the slips losing are the same fact
  (`claude/list-accas-2026-11-10.md`, `claude/daily-list-month-replay-2026-11-28.md`).

## Shipped

- `sports.json`: college basketball refitted with `neutral0` (the one
  number that moves; #593), then with the early neutral slope `nb` 0.7085
  (the owner's call, the same evening). No other sport's entry changed.
- `tools/confidence_review.py`: this review, re-runnable.
- `tests/test_sports_neutral_cal.py`: the live curve must carry the flag.

## Not changed

Football (engine, `calibration.json`), tennis, the NFL, rugby, the list
rule and every bar (college basketball stays 85%), the Card, the Neutral
mark, the record. Past picks keep the numbers they were published with.

## Douglas's answer (28 Nov, 21:38: "Yes and push")

Shown the review's summary with three calls (merge the fix, the neutral
slope, the fit windows). #593 merged at once. Then:

### The early neutral-court slope, switched on (the owner's call)

`sports.NEUTRAL_EARLY_B` (college basketball alone): the season-phase fit
also fits one slope, no intercept, on the fit window's early-season neutral
games (`fit_slope`; at least `NEUTRAL_B_MIN_N` 200 of them) and writes it on
the early curve as `nb`; `calibrate` uses it in place of `b` at a neutral
court in those months. `sports.py --tune --only ncaab` wrote 0.7085 (376
games); the check season's log loss reads 0.5463 and the list bar stays 85%.
Not a gate pass: the numbers are the table above. On the 25 neutral-court
games on the 28 Nov board, from the 16 Nov curve to the intercept fix to the
slope: picks at 70%+ 7, 7, 1; reserve level (62%+) 15, 10, 9; the one
list-level pick (Florida State v West Florida, 89%) 86% then 79%. The slope
step takes 3.4 points off a neutral pick on average, 7.9 at most, never
changes the side picked, and touches no venue game.

What it costs: a true mismatch at a neutral court is quoted lower than it
should be. What would take it off: `NEUTRAL_EARLY_B` emptied and a refit.
Review after next November's games with
`tools/ncaab_neutral_slope_eval.py`: if the check gain on the touched games
has gone or reversed, off.

### The fit windows, tested and not moved

Against the curve now live (intercept fix and slope), on this season's
replay (1,262 games), the phase curve refitted on newer seasons:

| Fitted on | Log loss | Change | p(worse) |
|---|---|---|---|
| 2024-25 (live) | 0.4899 | | |
| 2025-26 alone | 0.4911 | +0.0012 | 0.75 |
| 2024-25 and 2025-26 | 0.4901 | +0.0002 | 0.60 |
| Both, cubic early curve | 0.4902 | +0.0003 | 0.54 |

None passes; the earlier gain was the neutral slope, which is now live. So
the windows stay. This season's 60 to 80% picks still land under quote on the
replay (439 games, 65.6% v 70.1%) and no curve fitted on a past season mends
it. The late-season curve cannot be judged until there are January games:
re-run then (`tools/confidence_review.py --replay`), and roll the windows
only if a refit beats live at the gate.

## Roll back

`git revert` the merge. Reverting the slope's merge alone leaves the
intercept fix live; reverting #593 as well brings back the 16 Nov curve, with
the home term back at a neutral court.

## Re-run

```
python3 tools/confidence_review.py            # the live record, seconds
python3 tools/confidence_review.py --replay   # plus the Elo replays, a few minutes
python3 tools/ncaab_neutral_eval.py           # the neutral court's gate
python3 tools/ncaab_neutral_slope_eval.py     # the slope
python3 tools/home_away_tilt.py               # football's tilt
```
