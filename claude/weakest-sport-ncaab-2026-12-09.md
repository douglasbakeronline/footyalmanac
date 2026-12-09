# Weakest of the other sports: college basketball, note only (9 Dec 2026)

Task: find the sport or tour furthest under its quote with enough picks and test one improvement. Read: `tools/confidence_review.py` on the live record (a tally, never a fit).

## Where the gap is

60%+ picks, landed v quoted: college basketball 77.7 v 80.3 (1,431, z -2.6), the only sport past two standard errors. NFL 60-70% is 50.0 v 64.8 (52 picks, z -2.2) but 52 picks is under the 100-pick bar and 70-80% lands above. Tennis (ATP and WTA), the NBA and college football are within one standard error. Rugby and MLB land above.

## Before and after the 28 Nov neutral-court fix (`sports-graded.json`, 60%+, z against quotes)

| | Before (1-28 Nov) | After (29 Nov on) |
|---|---|---|
| neutral | 58.4 v 71.9, n 173, z -4.0 | 68.4 v 71.4, n 19, z -0.3 |
| home | 83.9 v 82.2, n 851, z +1.3 | 78.3 v 83.4, n 300, z -2.5 |
| away | 58.9 v 70.1, n 56, z -1.9 | 50.0 v 68.3, n 32, z -2.2 |

The neutral fault is mended on what little has landed (19 picks, too few to call). The shortfall has moved to home and away picks since 29 Nov: 60-80% home 63.7 v 71.2 (n 113, z -1.8). Under 4 weeks, so noise is a live explanation; the model's note already says the 60-80% band cannot be judged until the January late-season curve takes over, and that the check season over-quoted home picks at 60-80% by five points (998 games, z -3.6).

## Decision

No change. The one candidate (a cubic term in the college basketball calibration, check 0.4904 to 0.4903, `claude/model-reevaluation-2026-11-28.md`) adds nothing over the neutral slope already live, and the windows question it needs (Elo sports fit on the last completed season, check on the current) is the owner's. The new post-fix numbers are live-record reads, so by Rule 1 they cannot be fitted on. Re-read in January as already planned, on the replay, with these post-fix numbers as the forward tally.

Open: if post-28 Nov college basketball home picks at 60-80% are still 5+ points under quote at 200 picks (113 now), pre-register a home-pick slope variant in `tools/ncaab_neutral_slope_eval.py`'s style.
