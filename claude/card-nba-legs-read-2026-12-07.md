# Card NBA legs read, 7 Dec 2026 (no change)

Task: the planner's "Card nba legs: 38/57 against 42 expected" (z -1.1).

**Sport level.** `groupings-record.json` `cardLegsBySport.nba` at 7 Dec: 42 of 61 landed v 44.6 expected, z -0.76. Under the two-standard-error, 50+ leg tripwire for `CARD_SPORTS_OFF`; not proposed.

**Where the gap sits (located on the archive's Card 2x legs, settled from `sports-graded.json`, 64 legs, 43 landed v 46.7 expected; locating only, nothing fitted, Rule 1):**
- Home picks 26 of 43 v 31.8 (z about -2.0); away picks 17 of 21 v 14.9.
- By price: 1.2-1.3 12/16 v 12.6; 1.3-1.4 12/20 v 14.6; 1.5-1.6 5/9 v 5.8; no band stands out.
- By opposition price: 2.0-3.0 3 of 9 v 6.2; 3.0-4.0 13/17 v 12.7. Small cells.

**Whole NBA ledger, the broader check (sports-graded.json, every NBA pick, not the Card):** 65%+ home picks 78 of 112 v 84.0 expected, away 48 of 62 v 45.2; at 70%+ home 61 of 81 v 63.1. A mild home shortfall at 65-70%, nothing near a gate. The model-reevaluation note (28 Nov) found no NBA fault.

**Verdict.** The home cut is one of four looked at after the fact, on 43 legs, and the wider NBA record does not repeat it at two standard errors. A rule excluding home NBA legs would be fitted on the scoreboard (Rule 1) and cannot pass the 250-game paired gate on history without a model-side finding. No rule change; `CARD_SPORTS_OFF` unchanged. Re-read at 50+ home legs: if the NBA's 65%+ home picks on the whole ledger reach z -2, test a home-side intercept on `history-sports/` (fit 2025-26, check this season).
