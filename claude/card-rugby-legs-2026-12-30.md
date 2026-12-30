# Card rugby legs, 12 of 18 v 13.9 expected (30 Dec 2026)

HQ planner task (29 Dec): rugby Card legs since 29 Oct landed 12 of 18 (67%) v
13.89 expected (77% quoted), z -1.08 (`groupings-record.json`
`cardLegsBySport.rugby`, tripwire False).

**Outcome: no change, a note.**

- The Card is stopped (`CARD_ON` False, Douglas, 24 Dec 2026). No session
  changes a Card constant (`CARD_SPORTS_OFF` included) or acts on a Card
  tripwire without asking him. Nothing new builds, so there are no new rugby legs.
- The sport is nowhere near the tripwire: 18 legs v the 50 needed, z -1.08 v -2.
  A shortfall of 1.9 legs on 18 is inside noise (one leg is about 0.4 SE).
- 18 legs cannot be split by competition, price, venue and opposition price
  without every cell holding a handful of legs; any rule found there would be
  fitted on the scoreboard (Rule 1), and no history with rugby prices exists
  to confirm it (football-data covers football only; the pool has rugby from 30 Oct).
- If the Card is ever restarted, re-read rugby at 50 legs and put
  `CARD_SPORTS_OFF` to Douglas then.
