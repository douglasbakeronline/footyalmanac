# Reserve (other sports) below quote, second read; the college side tripwires on the review (4 Dec 2026)

HQ planner task `hq-reserve-other-sports`: other-sports reserve picks, 28 days, 312 of 475 landed v 348.5 expected, z -3.8. First read 21 Nov (`claude/reserve-other-sports-gap-2026-11-21.md`, z -0.24 then). Read from `sports-graded.json` reserve rows, tally only, nothing fitted (Rule 1).

## Where the gap sits (reserve, graded, 6 Nov to 3 Dec)

| Cut | n | landed | quoted | z |
|---|---|---|---|---|
| All | 980 | 68.9% | 73.6% | -3.39 |
| College basketball | 638 | 67.4% | 73.6% | -3.58 |
| ... home | 448 | 72.5% | 74.6% | -1.01 |
| ... away | 53 | 52.8% | 70.8% | -2.90 |
| ... neutral | 137 | 56.2% | 71.4% | -3.96 |
| College football | 196 | 76.0% | 76.4% | -0.13 |
| NBA | 115 | 67.0% | 70.1% | -0.73 |
| NFL | 26 | 61.5% | 68.9% | -0.81 |
| Rugby | 5 | 60.0% | 69.6% | -0.47 |

By week: 6 Nov +0.86, 13 Nov -1.63, 20 Nov -3.22, 27 Nov -2.17. The gap is college basketball away from home, and above all on a neutral court in the tournament weeks: the fault the 28 Nov neutral-court fix (`neutral0`, the early neutral slope, `claude/model-reevaluation-2026-11-28.md`) was made for. Published from 29 Nov, college basketball neutral picks number 7 (4 landed v 4.3), too few to read the fix.

## What shipped

The college side mark's tripwire (`sports.WARY_TRIP_N` 100, `WARY_TRIP_Z` -2, away picks at 70%+, 15 Nov) was pre-registered with "a release and a note, no further question", but no review printed it, so nobody would have seen it fire. Now:

- `sports.by_side` also reads neutral picks at 70%+ **published from `NEUTRAL_TRIP_FROM` (2026-11-29)**, `neutralSinceFix`, with the same line (`neutralTripwire`: 100 picks, z -2). Pre-registered today, forward only: neutral picks before the fix (55 of 88 at 70%+, z -3.7) are the fault already treated and are not counted again.
- The nightly Card review's decisions table has a row per college sport and side (`decisions_section(sides=)`, read from `sports-record.json` `bySide`). When a row fires, the next session takes that side of that sport off the reserve (a release, a note) without asking.

Tonight: college basketball away 28 picks, 46% v 77%, z -3.87 (waiting on count); neutral since the fix 1 pick; college football away 77, z -1.03.

## Not changed

No pick, probability, list or reserve membership. No Card rule (college sports are off the Card). The 21 Nov reasons stand for cutting nothing on a live-record slice.
