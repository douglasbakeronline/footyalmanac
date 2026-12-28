# The Daily List, and what actually predicts a game — 27 September 2026

## What Douglas asked for

A daily list of the obvious wins across world football, nothing else. Higher
bar, wider pool, and it must stay the model's own independent read: **no
bookmaker input**, by his decision. If a game is not obvious it is not served.

## What predicts whether a pick lands (predictability.py)

Question tested: among games quoted at the same probability, does anything
separate the calls that land from the ones that don't? Binary target (did the
pick land), baseline is a two-parameter recalibration of the model's own
confidence, candidate adds one signal. Fit 2025/26 (5,648), judged on 2026/27
(789), paired bootstrap, tune.py gates.

| Signal | Δ log loss | p(worse) | |
|---|---|---|---|
| Fewest games played | 0.0000 | 0.70 | nothing |
| New to the division | −0.0001 | 0.31 | nothing |
| Rating drift off the prior | +0.0001 | 0.69 | nothing |
| Form against the pick | 0.0000 | 0.49 | nothing |
| Last season's head-to-head | −0.0004 | 0.03 | fails the gain gate |
| Draw probability | −0.0001 | 0.45 | nothing |
| Total expected goals | −0.0011 | 0.22 | marginal |
| Away pick | −0.0010 | 0.22 | marginal |
| League record | −0.0014 | 0.16 | marginal |
| All of the above | −0.0032 | 0.07 | the ceiling of self-derived signals |
| Bookmaker agreement (470 priced) | −0.0217 | 0.02 | real, ~7x everything else |

Conclusion: the model's own probability already contains everything it can
compute. Form and head-to-head, the things a person checks by hand, add
nothing measurable. What a person actually adds is team news and context,
which is what the market prices. Douglas ruled the market out to keep the
list independent, so it is not used. `predictability.py --market` still
reports it as evidence, and changes nothing.

## Threshold evidence (league walk-forward, pick landed)

| Model ≥ | 25/26 n | hit | 26/27 n | hit |
|---|---|---|---|---|
| 60% | 920 | 71.0% | 112 | 78.6% |
| 70% | 348 | 78.7% | 36 | 77.8% |
| 75% | 211 | 81.0% | 18 | 77.8% |
| 80% | 120 | 85.0% | 9 | 88.9% |
| 85% | 52 | 76.9% | 2 | 50.0% |

Hit rate stops climbing around 75-80% and falls back at 85%: the model's most
extreme numbers are its least calibrated. Internationals (separate fit,
tune_international.py, calibrated through engine.temper) on the 2026 holdout:
75%+ landed 81.6% of 49 (82.6% quoted), 80%+ 86.7% of 30. So 75% is the bar.

## What was built

- **build.py** `LIST_MIN = 0.75`, `LIST_BACKTEST`, `list_eligible(g)`. A row
  is on the list when: win pick (never a draw), ≥75%, no Celtic's Law flag, not
  unrated, and every club has a prior season on file (`team["last"]`). That
  last gate is not on the board: a club in a league with no history counts as
  rated once it has played, which is how El Salvador got through (below).
  National teams need only a rating. `g["list"]` is set per row, archived in
  `predictions/<date>.json`, and `data.json` carries `list: {min, backtest}`.
- **score.py** `record.list` (summary of archived list rows only) and
  `record.listDays`. Membership is read from the archive, never recomputed, so
  the list is graded on what it said before kick-off. Empty until the first
  list plays out.
- **index.html** "Daily List" is the first nav item and the default view.
  States the rule and the backtest, shows the live record once it exists,
  reuses `appendFixture` for the rows, says plainly when nothing qualifies,
  and lists recent list results. The rule lives only in build.py.

## Data-integrity fixes found on the way

1. **El Salvador was published as Slovenia.** `svn.1` pointed at ESPN
   `slv.1`, which is El Salvador's league. Salvadoran fixtures appeared as
   PrvaLiga from 10 September, rated from their own season. Never graded
   (not in `record.byLeague`). Slug removed.
2. **Evening kick-offs in the Americas were dropped.** ESPN's `dates=` is a
   US Eastern day; rows carry the UTC date; `fetch_espn` clipped to the
   window. Backfill lost about half of every Americas season (MLS 2025: 259
   of 541). `fetch_espn(clip=False)` for backfill; `score.live_results` now
   queries the day before as well, so late kick-offs get graded.
3. **ESPN slugs probed for real.** 52 competitions answered 400 (no such
   league) on every slug and were deleted, plus `svn.1` above. ESPN does not carry Poland, Croatia, Serbia, Ukraine, Hungary,
   Korea, the UAE, Germany's 3. Liga, Liga Portugal 2 or most smaller European
   leagues at all; no slug will fix those. Cup and international slugs were
   corrected from ESPN's own index
   (`sports.core.api.espn.com/v2/sports/soccer/leagues?limit=1000`).
   Date ranges (`dates=A-B`) are rejected by ESPN; probe day by day.
4. **The probe picked an international break.** `backfill.py --probe --on
   2026-09-20,2026-09-13` now takes explicit club dates.

## Backfill

Prior seasons walked for the 14 leagues with a working slug: calendar-year
`us.1 us.2 cl.1 uy.1 pe.1 ec.1` (2025) and split-year `mx.1 sa.1 ru.1 nl.2
dnk.1 au.1 in.1 sco.2` (2025-26). Libertadores, Sudamericana and the
CONCACAF Champions Cup rate clubs through their domestic leagues.

| Season | Matches | Release |
|---|---|---|
| us.1 2025 | 541 | release-2026-09-27 |
| us.2 2025 | 375 | release-2026-09-27 |
| cl.1 2025 | 240 | release-2026-09-27 |
| uy.1 2025 | 300 | release-2026-09-27 |
| pe.1 2025 | 332 | release-2026-09-27 |
| ec.1 2025 | 312 | release-2026-09-27-2 |
| mx.1 2025-26 | 358 | release-2026-09-27-2 |
| sa.1 2025-26 | 306 | release-2026-09-27-2 |
| au.1 2025-26 | 163 | release-2026-09-27-2 |
| in.1 2025-26 | 91 (season cut short; flagged partial) | release-2026-09-27-2 |
| ru.1 2025-26 | 249 | release-2026-09-27-3 |
| nl.2 2025-26 | 380 | release-2026-09-27-3 |
| dnk.1 2025-26 | 200 | release-2026-09-27-3 |
| sco.2 2025-26 | 180 | release-2026-09-27-3 |

MLS and USL are not round robins: `"games"` on their LEAGUES entries (34,
30) lets `sources.completeness` judge a season with no older one on file.
Without it every MLS row was flagged "rated from a partial season".

## Local environment

This Mac has Python 3.7.3 only; Homebrew cannot install 3.12 on this macOS.
`nametest.py` was made 3.7-compatible (one walrus removed). `eurotest.py`
still needs 3.8+. CI runs 3.12.

## Open

- The list's backtest is league fixtures plus internationals. Cup ties are
  mostly excluded by Celtic's Law; continental ties between fitted leagues are
  not, and have no list-specific backtest yet.
- The 14 backfilled leagues have no walk-forward of their own (the harness
  needs two prior seasons). Their list picks rely on the global evidence.

## Replay of the league bar, 5 Oct 2026 (Nina, office agent): no change

Question: would a higher or lower league bar, or a per-league bar, raise the
list's hit rate without losing too many picks? Replayed with `tune.lambdas`
(the shared walk-forward, live calibration curve, openfootball/football-data
seasons only; the API-Football seasons were unreachable from CI, so n is below
the build's 131 at 80%). Win picks only, no draws. Celtic's Law and prior-season
gates not applied, so these rates are slightly harsher than the live list.

| Bar | 2025/26 n | hit | 2026/27 n | hit |
|---|---|---|---|---|
| 70% | 344 | 77.6% | 52 | 78.8% |
| 75% | 189 | 79.4% | 20 | 80.0% |
| 77.5% | 140 | 81.4% | 13 | 84.6% |
| **80% (live)** | 94 | 81.9% | 11 | 81.8% |
| 82.5% | 60 | 80.0% | 4 | 50.0% |
| 85% | 39 | 69.2% | 2 | 50.0% |

Paired bootstrap (2,000 resamples, 5th to 95th percentile of the hit-rate
change from the 80% list):

- Lower to 75%: +2.5 points median, interval -2.4 to +7.5 on 2025/26 (it does not
  differ from 80%, and the extra 95 picks landed about 76.9%). Below the 80% rule.
- Raise to 85%: -12.4 points median, interval -21.6 to -4.6 on 2025/26. Clearly
  worse, as the earlier table showed: the extreme end is the least calibrated.
- Hit rate is flat from 77.5% to 82.5%; nothing between 75% and 85% beats 80%.

Per-league bar: at 80% only pt.1 (22 picks, 17 landed) and de.1 (14, 11) have
more than ten picks across both seasons; no league has the 30 picks the shared
rule needs, and a bar tuned per league on 5 to 20 picks would be fitted noise.
Not built.

Verdict: the 80% league bar stays. Rejected without new evidence: a bar of 75%
or 85%, and per-league bars. Reopen per-league once 2026/27 gives a league 30+
calls at 80%.


## Today's list is pinned (5 Oct 2026)

`daylist.py` (run in deploy after the rebuild) writes `daylist.json` / `daylist.js`:
every list and reserve pick for the UK day, chosen by the latest archived price
published before its start, with results from the three record files. The page
merges started picks into today's section (`pinnedRow`), so a day no longer
empties as it is played. The office (footyalmanac-hq `pin_today`) reads the
same file. Results land with site builds, not live.

## Replay of the league bar rerun, 12 Oct 2026 (Nina): no change, script saved

The 5 Oct replay was not reproducible (no script). `tools/list_bar_replay.py`
now is: `tune.lambdas` walk-forward, live calibration, win picks only, paired
bootstrap (2,000 resamples, 5th to 95th percentile of the hit-rate change from
the 80% list). It reproduces the 5 Oct table exactly: 2025/26 n=344/189/140/94/60/39
at 70/75/77.5/80/82.5/85%, hit 77.6/79.4/81.4/81.9/80.0/69.2%. 2026/27 is
still thin (n=11 at 80%, 81.8%; 20 at 75%, 80.0%).

Bootstrap on 2025/26: 75% is -2.4 points (-7.5 to +2.5); 77.5% -0.3 (-4.3 to
+3.2); 82.5% -1.9 (-6.7 to +3.0); 85% -12.5 (-21.3 to -4.4). Only 85% differs
from 80%, and it is worse. Per league at 80%: pt.1 17/22, de.1 11/14, fr.1
7/8, es.1 7/7; none has the 30 calls the shared rule needs, so a per-league bar
would be noise. 2026/27 adds no league with 30+.

Verdict: 80% league bar stays; per-league bars not built. Reopen when 2026/27
has at least 100 calls at 80%.

## Replay of the league bar rerun, 22 Oct 2026 (Nina): no change

`tools/list_bar_replay.py` rerun unchanged. 2025/26 reproduces the 12 Oct table
exactly (n=344/189/140/94/60/39 at 70/75/77.5/80/82.5/85%; 77.6/79.4/81.4/81.9/
80.0/69.2%; only 85% differs from 80%, -12.5 points, interval -21.3 to -4.4).
2026/27 (check season) is still thin: 11 calls at 80% (81.8%), 20 at 75%
(80.0%), 54 at 70% (77.8%); every interval spans zero except 77.5% (+2.1,
0.0 to +8.3 on 13 picks, not evidence). Per league at 80% on 2026/27: pt.1 4/4,
es.1 2/2, nl.1 1/2, fin.1 1/2, de.1 1/1; none near the 30 a per-league bar
needs. Verdict: 80% stays, no per-league bars. Reopen at 100 calls at 80% on
2026/27, as set on 12 Oct; reruns before then add nothing.

## Replay of the league bar rerun, 29 Oct 2026 (Nina): no change

`tools/list_bar_replay.py` rerun unchanged. 2025/26 reproduces the earlier table
(n=344/189/140/94/60/39 at 70/75/77.5/80/82.5/85%; hit 77.6/79.4/81.4/81.9/80.0/
69.2%; only 85% differs from 80%, -12.5 points, interval -21.3 to -4.4).
2026/27 check season: still 11 calls at 80% (81.8%), 20 at 75% (80.0%), 55 at
70% (78.2%); all intervals span zero. Per league at 80%: pt.1 4/4, es.1 2/2,
nl.1 1/2, fin.1 1/2, de.1 1/1. The 100-call reopen condition is not met.
Verdict: 80% stays, no per-league bars.

## Replay of the league bar rerun, 6 Nov 2026 (Nina): no change

`tools/list_bar_replay.py` rerun unchanged. Fit season: 6,451 win picks; n=313/168/130/86/56/35 at 70/75/77.5/80/82.5/85%, hit 78.3/81.5/82.3/81.4/78.6/65.7%. Only 85% differs from 80% (-15.4 points, interval -25.8 to -6.8, and a cut, not a gain); 70% is -3.3 (-8.9 to +3.1). Check season: 1,555 win picks; 45/20/13/8/4/2 picks at the same bars, hit 77.8/75.0/84.6/75.0/50.0/50.0%; every interval spans zero. Per league at 80% on the check season: es.1 2/2, nl.1 1/2, pt.1 2/2, de.1 1/1, fin.1 0/1; no league near the 30 calls a per-league bar needs (fit season: pt.1 17/22 is the largest). The 100-call reopen condition (80% on the check season) is not met (8 calls). Verdict: 80% stays, no per-league bars. Fails the gates, so a write-up, not a change.

## Replay of the league bar rerun, 15 Nov 2026 (Nina): no change

`tools/list_bar_replay.py` rerun unchanged, now with the check season filled from the ESPN cache (735 results, `claude/replay-check-season-lag-2026-11-15.md`). Fit season (2025/26): 6,451 win picks; n=313/168/130/86/56/35 at 70/75/77.5/80/82.5/85%, hit 78.3/81.5/82.3/81.4/78.6/65.7%. Paired bootstrap against the 80% list: 70% -3.3 (-8.9 to +3.1), 75% +0.0 (-4.6 to +5.0), 77.5% +0.9 (-3.0 to +4.7), 82.5% -2.8 (-8.1 to +2.0), 85% -15.4 (-25.8 to -6.8). Only 85% differs, and it is worse.

Check season (2026/27): 2,318 win picks; n=68/31/22/11/6/3, hit 79.4/83.9/90.9/81.8/66.7/66.7%. Every interval spans zero except 77.5% (+8.2, 0.0 to +21.8 on 22 picks, 11 of them already in the 80% list; not evidence). Per league at 80% on the fit season: pt.1 17/22, de.1 12/15, es.1 7/7, nl.1 5/7, lva.1 5/7; the check season has at most 3 calls in any league. No league has the 30 calls a per-league bar needs.

Verdict: 80% league bar stays, no per-league bars. The reopen condition (100 calls at 80% on 2026/27) is not met: 11. Findings only; no rule changed.

## Replay of the league bar rerun, 22 Nov 2026 (Nina): no change

`tools/list_bar_replay.py` rerun unchanged. Fit season (2025/26): 6,451 win picks; n=313/168/130/86/56/35 at 70/75/77.5/80/82.5/85%, hit 78.3/81.5/82.3/81.4/78.6/65.7%. Paired bootstrap against the 80% list: 70% -3.3 (-8.9 to +3.1), 75% +0.0 (-4.6 to +5.0), 77.5% +0.9 (-3.0 to +4.7), 82.5% -2.8 (-8.1 to +2.0), 85% -15.4 (-25.8 to -6.8). Only 85% differs, and it is worse.

Check season (2026/27, 811 results filled from the ESPN cache): 2,394 win picks; n=73/34/24/12/7/3, hit 78.1/79.4/87.5/75.0/57.1/66.7%. Intervals (70% +3.1, -15.0 to +22.9; 75% +4.3, -11.8 to +22.1) span zero; 77.5% is +11.5 (+2.4 to +25.7) on 24 picks, 12 already in the 80% list, and its fit-season change is +0.9 (-3.0 to +4.7), so it fails the two-season rule. Per league at 80%: fit pt.1 17/22, de.1 12/15, es.1 7/7, nl.1 5/7, lva.1 5/7; check at most 3 calls a league. No league has the 30 calls a per-league bar needs; the 100-call reopen condition is not met (12 calls).

Verdict: 80% stays, no per-league bars. Fails the gates, so a write-up, not a change.

## Replay of the league bar rerun, 29 Nov 2026 (Nina): no change

`tools/list_bar_replay.py` rerun unchanged (check season filled with 943 results from the ESPN cache). Fit season (2025/26): 6,451 win picks; n=334/183/141/97/61/36 at 70/75/77.5/80/82.5/85%, hit 78.4/80.9/82.3/80.4/80.3/66.7%. The counts moved a little from 22 Nov (313/168/130/86/56/35) because the live calibration and home-advantage files changed since; the shape did not. Paired bootstrap against the 80% list (5th to 95th percentile): 70% -2.1 (-7.6 to +3.8), 75% +0.4 (-3.9 to +5.0), 77.5% +1.9 (-1.5 to +5.3), 82.5% -0.1 (-5.3 to +4.9), 85% -13.6 (-24.1 to -4.6). Only 85% differs, and it is worse.

Check season (2026/27): 2,549 win picks; n=93/43/28/17/9/4, hit 79.6/79.1/85.7/82.4/66.7/75.0%. Every interval spans zero (70% -3.4, -17.0 to +10.9; 75% -3.2, -16.2 to +8.4; 77.5% +3.0, -5.2 to +11.9). 77.5% is positive on both seasons but neither interval excludes zero, so it fails the gate. Per league at 80%: fit pt.1 17/23, de.1 12/15, es.1 8/8, fr.1 6/7, nl.1 5/7, lva.1 5/7; check at most 4 calls in any league. No league has the 30 calls a per-league bar needs. Reopen condition (100 calls at 80% on 2026/27): 17 calls, not met.

Verdict: 80% stays, no per-league bars. Fails the gates, so a write-up, not a change.

## Replay of the league bar rerun, 7 Dec 2026 (Nina): no change

`tools/list_bar_replay.py` rerun unchanged (check season filled with 1,077 results from the ESPN cache). Fit season (2025/26): 6,451 win picks; n=334/183/141/97/61/36 at 70/75/77.5/80/82.5/85%, hit 78.4/80.9/82.3/80.4/80.3/66.7%. Paired bootstrap against the 80% list (5th to 95th percentile): 70% -2.1 (-7.6 to +3.8), 75% +0.4 (-3.9 to +5.0), 77.5% +1.9 (-1.5 to +5.3), 82.5% -0.1 (-5.3 to +4.9), 85% -13.6 (-24.1 to -4.6). Only 85% differs, and it is worse.

Check season (2026/27): 2,706 win picks; n=102/47/30/19/10/5, hit 78.4/78.7/83.3/78.9/60.0/60.0%. Every interval spans zero (70% -0.7, -14.1 to +14.1; 75% -0.1, -12.3 to +12.4; 77.5% +4.4, -4.1 to +13.5). 77.5% is positive on both seasons but neither interval excludes zero. Per league at 80%: fit pt.1 17/23, de.1 12/15, es.1 8/8, fr.1 6/7; check at most 5 calls in a league (pt.1 5/5). No league has the 30 calls a per-league bar needs. Reopen condition (100 calls at 80% on 2026/27): 19 calls, not met.

Verdict: 80% stays, no per-league bars. Fails the gates, so a write-up, not a change.

## Replay of the league bar rerun, 14 Dec 2026 (Nina): no change

`tools/list_bar_replay.py` rerun unchanged (check season filled with 1,237 results from the ESPN cache). Fit season (2025/26): 8,951 win picks (the count rose from 6,451 as the replay's usable data grew); n=426/221/164/111/67/40 at 70/75/77.5/80/82.5/85%, hit 77.5/80.5/82.3/82.0/82.1/70.0%. Paired bootstrap against the 80% list (5th to 95th percentile): 70% -4.5 (-9.9 to +1.0), 75% -1.5 (-5.9 to +2.9), 77.5% +0.4 (-3.0 to +3.6), 82.5% +0.1 (-4.5 to +5.0), 85% -11.7 (-21.1 to -3.4). Only 85% differs, and it is worse.

Check season (2026/27): 2,888 win picks; n=116/53/34/20/13/5, hit 79.3/81.1/85.3/80.0/69.2/60.0%. Intervals: 70% -0.8 (-13.7 to +13.2), 75% +1.3 (-10.4 to +12.6), 77.5% +5.3 (-2.6 to +13.9), 82.5% -9.7 (-22.2 to -2.8). 77.5% is positive on both seasons but neither interval excludes zero, so it fails the gate. Per league at 80%: fit pt.1 17/23, de.1 12/15, es.1 8/8, fr.1 6/7, tr.1 6/7, sco.1 6/6; check at most 6 calls a league (pt.1 6/6). No league has the 30 calls a per-league bar needs. Reopen condition (100 calls at 80% on 2026/27): 20 calls, not met.

Verdict: 80% stays, no per-league bars. Fails the gates, so a write-up, not a change.

## Replay of the league bar rerun, 21 Dec 2026 (Nina): no change

`tools/list_bar_replay.py` rerun unchanged. Fit season (2025/26): 8,951 win picks; n=426/221/164/111/67/40 at 70/75/77.5/80/82.5/85%, hit 77.5/80.5/82.3/82.0/82.1/70.0% (identical to 14 Dec). Paired bootstrap against the 80% list (5th to 95th percentile): 70% -4.5 (-9.9 to +1.0), 75% -1.5 (-5.9 to +2.9), 77.5% +0.4 (-3.0 to +3.6), 82.5% +0.1 (-4.5 to +5.0), 85% -11.7 (-21.1 to -3.4). Only 85% differs, and it is worse.

Check season (2026/27, 1,337 results from the ESPN cache): 3,012 win picks; n=125/57/37/22/15/7, hit 80.0/82.5/86.5/81.8/73.3/71.4%. Intervals: 70% -1.9 (-14.0 to +11.2), 75% +0.8 (-10.3 to +11.5), 77.5% +4.5 (-2.6 to +12.3), 82.5% -7.5 (-17.3 to -2.0). 77.5% is positive on both seasons (+0.4, +4.5) but neither interval excludes zero, so it fails the gate. Per league at 80%: fit pt.1 17/23, de.1 12/15, es.1 8/8, fr.1 6/7, tr.1 6/7, sco.1 6/6; check nl.1 5/6, pt.1 6/6, es.1 3/3. No league has the 30 calls a per-league bar needs. Reopen condition (100 calls at 80% on 2026/27): 22 calls, not met.

Verdict: 80% stays, no per-league bars. Fails the gates, so a write-up, not a change.

## Replay of the league bar rerun, 28 Dec 2026 (Nina): no change

`tools/list_bar_replay.py` rerun unchanged (check season filled with 1,383 results from the ESPN cache). Fit season (2025/26): 8,951 win picks; n=426/221/164/111/67/40 at 70/75/77.5/80/82.5/85%, hit 77.5/80.5/82.3/82.0/82.1/70.0%. Paired bootstrap against the 80% list (5th to 95th percentile): 70% -4.5 (-9.9 to +1.0), 75% -1.5 (-5.9 to +2.9), 77.5% +0.4 (-3.0 to +3.6), 82.5% +0.1 (-4.5 to +5.0), 85% -11.7 (-21.1 to -3.4).

Check season (2026/27): 3,071 win picks; n=128/60/40/23/16/7, hit 80.5/83.3/87.5/82.6/75.0/71.4%. Intervals: 70% -2.2 (-13.9 to +10.7), 75% +0.7 (-9.6 to +11.8), 77.5% +4.7 (-2.4 to +12.8), 82.5% -6.8 (-15.9 to -1.9). Per league at 80%: fit pt.1 17/23, de.1 12/15, es.1 8/8, fr.1 6/7, tr.1 6/7, sco.1 6/6; check pt.1 7/7, nl.1 5/6, es.1 3/3. No league has the 30 calls a per-league bar needs. Reopen condition (100 calls at 80% on 2026/27): 23, not met.

Note: the replay's rows labelled 80% are no longer the live football bar. Douglas raised it to 85% on 26 Dec (`claude/near-certain-2026-12-26.md`) as a demand for a stricter list, not a replay gain; this rerun repeats that the replay does not back it: 85% landed 70.0% of 40 (fit, -11.7 against 80%, interval excludes zero) and 71.4% of 7 (check). It is his standing decision and the 50-graded-football-pick review from 26 Dec is the check; nothing is changed here. If that review finds football 85%+ landing under 80-85%, the replay's 77.5-80% rows are the evidence to put to him.

Verdict: no per-league bars, no change to the rule. Fails the gates, so a write-up, not a change.
