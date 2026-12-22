# Card NBA legs, third read, 22 Dec 2026 (no change)

Task: the planner's "Card nba legs: 45/67 against 49 expected" (z -1.2). Earlier reads: `card-nba-legs-read-2026-12-07.md`, `card-nba-legs-reread-2026-12-15.md`.

**Sport level.** `groupings-record.json` `cardLegsBySport.nba`: 49 of 71 landed v 52.25 expected, z -0.88, tripwire False. Under the 50+ leg, two-standard-error line for `CARD_SPORTS_OFF`; not proposed. The gap has narrowed from the 15 Dec read (z -0.69 on 62) and sits inside noise.

**Where it sits (whole NBA ledger, `results-ledger.json.gz`, every NBA pick, not only the Card; locating only, nothing fitted, Rule 1):**
- 60%+: home 124 of 185 v 133.7 expected (z -1.62); away 80 of 109 v 76.6 (+0.73).
- 65%+: home 97 of 141 v 106.3 (z -1.84); away 58 of 79 v 57.7 (+0.08).
- 70%+: home 77 of 102 v 80.0 (z -0.74); away 36 of 46 v 35.3 (+0.24).

Same shape as 7 and 15 Dec: a mild home-side shortfall at 60-70%, short of two standard errors at every cut and gone at 70%+. Away picks land on quote.

**Verdict.** No rule change, no `CARD_SPORTS_OFF`, `CARD_RULE` 14 unchanged. A home-NBA exclusion would be chosen on the scoreboard (Rule 1) and the sport as a whole is on quote; a model-side home intercept would need the 250-game paired gate on `history-sports/` (fit 2025-26, check this season) and no read has reached z -2 to justify running it. Trigger kept: if 65%+ home NBA picks on the ledger reach z -2 on 150+ picks, test the home intercept on history before any rule.
