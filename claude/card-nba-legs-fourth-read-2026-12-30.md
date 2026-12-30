# Card NBA legs, fourth read, 30 Dec 2026 (no change)

Task: the planner's "Card nba legs: 45/67 against 49 expected" (z -1.2). Earlier reads: `card-nba-legs-read-2026-12-07.md`, `-reread-2026-12-15.md`, `-third-read-2026-12-22.md`.

**Sport level.** `groupings-record.json` `cardLegsBySport.nba`: 49 of 70 landed v 51.51 expected, z -0.69, tripwire False. Not near the 50+ leg, two-standard-error line for `CARD_SPORTS_OFF`.

**Locating (whole NBA ledger, graded picks, not only the Card; nothing fitted, Rule 1):**
- 65%+ home: 106 of 155 v 116.4 expected, z -1.96.
- 65%+ away: 64 of 86 v 62.9, z +0.27.

The 22 Dec trigger was "65%+ home NBA picks reach z -2 on 150+ picks, then test the home intercept on history". It stands at 155 picks and z -1.96: touching, not reached. The cut is post hoc and the sport as a whole is on quote.

**Verdict.** No rule or model change; `CARD_RULE` 14 and the stopped Card untouched. Next session: if the 65%+ home cut passes z -2 on the ledger, run the home-intercept paired test on `history-sports/` (fit 2025-26, check this season, 250-game gate) and put the NBA blend (`learn.EARLY`) in its baseline, since the NBA is now rated at a blend with the bookmakers' line.
