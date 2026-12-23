# Card rugby legs, 12 of 18 v 13.9 expected (23 Dec 2026)

HQ planner task: rugby Card legs since 29 Oct landed 12 of 18 (67%) v 13.89 expected (77% quoted), z -1.08 (`cardLegsBySport.rugby`). Read from `groupings-record.json` `days`, Card 2x legs only, to locate the gap, never to fit (Rule 1).

## Where the 18 legs sit

| Cut | Landed | Expected |
|---|---|---|
| URC | 7 of 9 | about 7.0 |
| Top 14 | 4 of 4 | 3.1 |
| Premiership | 1 of 5 | 3.83 (z -3.1 on five legs) |
| Opposition 5.0+ (10 legs with a price) | 7 of 10 | |
| Opposition under 5.0 (8 legs) | 5 of 8 | |

By price: 1.17-1.26, 5 of 8; 1.31-1.47, 6 of 8; 1.52-1.74, 1 of 3 (Bristol, Sharks; 1.74 and 1.52 lost, Cardiff 1.47 lost). By home or away: the pick was away in 3 legs (Bath at Newcastle, Munster at Zebre, Leinster at Ospreys), all won. No price, opposition or venue cut separates the misses; the only pattern is Premiership, five legs chosen after the fact from about eight cuts.

## Why nothing ships

- The sport as a whole is z -1.08 on 18 legs; the `CARD_SPORTS_OFF` tripwire needs 50+ legs at two standard errors under. Not met (cf. NBA, z -0.88 on 71, `claude/card-nba-legs-third-read-2026-12-22.md`).
- A Premiership-only exclusion rests on five legs. The 10 Dec chain of rugby spelling and price-coverage notes show the rugby leg count itself is small because the books are priced thinly; there is no rugby history with real bookmaker prices at 250+ games to fit on the last completed season and confirm on the current one (Rule 3), and the football-data replay holds no rugby. The gate cannot be run, so a rule cannot be shown to pass it.
- The chance on these legs is the model's own under rule 14 (`CARD_CHOOSE_BY` "model"), not the bookmakers'; the planner's "the chance is the bookmakers' own" does not apply to rugby legs here.

## Revisit when

Rugby Card legs reach 50 (about 32 more) and sit two standard errors or more under quote: propose `"rugby"` in `CARD_SPORTS_OFF`. Or if Premiership legs reach 15 and land under the model by two standard errors, pre-register a `norugbyprem` replay variant on the pool. Until then no change.
