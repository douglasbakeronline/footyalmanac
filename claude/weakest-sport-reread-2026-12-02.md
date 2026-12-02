# Weakest of the other sports, re-read (2 December 2026): no change

Task: lift the weakest of the other sports. `tools/confidence_review.py` on the live record at 2 Dec:

| Sport | Picks | Landed | Quoted | z |
|---|---|---|---|---|
| NFL | 132 | 62.9% | 66.0% | -0.8 |
| College football | 493 | 69.6% | 70.7% | -0.6 |
| College basketball | 1,367 | 75.6% | 75.8% | -0.2 |
| Tennis | 1,547 | 64.2% | 64.1% | 0.0 |
| NBA | 303 | 66.3% | 66.0% | +0.1 |

Nothing is two standard errors under quote overall. Segments that are:

- NFL 60-70% band: 21 of 44 v 64.9% (z -2.4); NFL home picks 58.5% v 68.1% (z -1.9). This is the home advantage question pre-registered on 28 Nov (`model-reevaluation-2026-11-28.md`: test hfa 25 / 35 after the Super Bowl at 250+ games, p(worse) 0.30 or under, gain 0.0005+). The shrink test of 25 Nov (`nfl-shrink-2026-11-25.md`) flipped sign by season. Running the home advantage test now would be a third look at the same 2026-27 games the pre-registration told us to wait for; not run.
- College basketball neutral court, listed first, 60%+: 54.0% v 72.8% (z -4.8), away 60%+ z -1.9. These are the all-time record, mostly before the 28 Nov `neutral0` refit and the early neutral slope (`claude/model-reevaluation-2026-11-28.md`), which are the fix. The record has to collect games under the new curve before it can say whether the fix holds; re-read in January as already noted.
- College basketball 70-80% (70.2% v 75.0%, z -1.9): the open item already named for January.

Tennis is on quote by tour and band (ATP +0.2, WTA 0.0; only 60-70% is 2.4 points under, z -1.1).

Outcome: every candidate is either already treated (college basketball neutral), pre-registered for a later date (NFL home advantage), or inside noise (tennis, college football). No test was run, nothing shipped, no model number moved. Next action stays: NFL after the Super Bowl, college basketball in January.
