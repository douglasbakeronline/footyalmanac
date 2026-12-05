# Reserve (other sports) below quote, third read (5 Dec 2026)

HQ planner task, 28 days: 249 of 394 landed v 288.1 expected, z -4.5. Read from `sports-graded.json` non-list rows, tally only, nothing fitted (Rule 1). Follows `claude/reserve-other-sports-gap-2026-12-04.md`, whose findings stand.

Non-list graded picks 7 Nov to 5 Dec (1,394; includes picks below the reserve's 62% floor, so z is milder than the planner's): 66.1% v 68.2% quoted, z -1.66.

| Cut | n | landed | quoted | z |
|---|---|---|---|---|
| College basketball neutral | 245 | 58.8% | 64.6% | -1.93 |
| College basketball home | 542 | 68.8% | 70.9% | -1.09 |
| College basketball away | 109 | 64.2% | 61.9% | +0.50 |
| NFL home | 28 | 46.4% | 63.3% | -1.88 |
| College football | 262 | 71.8% | 71.4% | ~0 |

Since the neutral-court fix (published from 29 Nov): college basketball neutral 15 picks, 73.3% v 60.3% (z +1.04); away 25, 72% v 61.7% (z +1.07); home 99, 58.6% v 70.0% (z -2.54), the only slice now under. NBA 39 picks 59% v 65% (z -0.9).

Reading: the neutral and away fault is gone since the fix (small n). The new under-quote is college basketball home over 99 picks in a week of a 4-week window, one slice of many read (multiple looks), with no mechanism and no fit-and-check test behind it. The previous week's home figure for the whole window is -1.09. Nothing here passes a gate; a reserve exclusion chosen on a live-record slice is the kind of change Rule 1 forbids and the 21 Nov and 4 Dec notes already declined.

Open: if college basketball home 70%+ stays under quote after 150 post-fix picks, replay it (`tools/confidence_review.py --replay`) on the fit and check seasons before any change. NFL home (28 picks, 2 SE under) is a thin sample and is covered by the pre-registered NFL home-advantage review in `claude/model-reevaluation-2026-11-28.md`.

No code, pick, probability or reserve membership changed.
