# Card tennis legs: 8 of 17 v 13 expected, read (10 Dec 2026)

HQ planner task: tennis legs on the Card 8/17 v 13.1 expected (z -3.0). Finding only; no rule change.

- `groupings-record.json` `cardLegsBySport.tennis` at 10 Dec: 43 legs, 23 landed v 30.7 (z -2.64); at today's 75% floor (`atFloor`) 17 legs, 11 landed v 13.5 (z -1.51). Both under the 50-leg tripwire, so `CARD_SPORTS_OFF` is not reached.
- Where the gap sits: the same tennis picks on the results ledger (every pick 75%+ since 29 Oct, 111 graded, none Challenger or ITF) landed 95 v 92.3 quoted. ATP 23 of 30 v 24.3, WTA 72 of 81 v 68.0. By band: 75-80 32 of 41 v 31.6, 80-85 21 of 27 v 22.2, 85-90 26 of 27 v 23.6, 90+ 16 of 16. The model is on quote for the whole population the Card draws from, so the shortfall is in which 17 the Card chose (a leg needs a price and a 1.10+ combination), not in a competition, tour or band.
- No history to fit on: no tennis price history exists beyond the pool (17 legs), far under the 250-game gate, and tennis has no football-data-style price archive. Rule 3 cannot be met, so no excluding rule was tested.
- Not repeated: a price/opposition cut on 17 legs would be a fit on the scoreboard (Rule 1).
- Re-read at 50 legs at the floor (`atFloor`), the existing tripwire; if z is -2 or worse then, add "tennis" to `CARD_SPORTS_OFF`.
