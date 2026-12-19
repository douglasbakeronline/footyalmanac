# The Card's 0.619 return: where the gap sits (19 Dec 2026, no change)

Task from the HQ planner (17 Dec): 13 of 52 groups landed v 19.7 expected, z -1.9, return 0.619 a unit. Slices are from `groupings-record.json`, used only to locate (Rule 1). Fourth read of this question (see `card-return-locate-2026-11-17.md`, `card-nba-legs-read-2026-12-07.md`, `card-nba-legs-reread-2026-12-15.md`, `card-comp3-due-2026-12-19.md`).

- Live rule 14 alone (`cardLive`): 22 groups, 3 won, z -2.68; legs 40 of 66 won; 16.18 units back on 44 staked.
- By sport on rule 14 (`cardLiveLegsBySport`): football 22 of 34 v 24.25 expected (z -0.86); NBA 12 of 22 v 16.97 (z -2.55); rugby 5 of 7 v 5.59; tennis 1 of 3 v 2.45. The shortfall is the NBA, on 22 legs.
- The NBA over all rules (15 Dec read): 47 of 69 v 50.4, z about -0.7; the home-pick soft spot (28 of 45 v 33.2) is the one cut, chosen after looking.
- Weekday and price band: no class with 50+ legs under today's rule loses; the 17 Nov read stands.

**Why no variant.** The only class that stands out is rule 14's NBA legs, 22 of them, under the 50-leg floor for `CARD_SPORTS_OFF` and the 100-leg pool gate. A variant registered now would be picked from the scoreboard it is meant to be judged on, and `history-sports/` has no bookmaker price to replay a Card on. `comp3` (already due, for Douglas) goes the other way, adding NBA legs. Group-level z -1.9 on 52 is mostly this NBA run plus tennis legs closed since.

**Next:** when rule 14's NBA legs reach 50 and sit two standard errors under, the existing tripwire applies (`CARD_SPORTS_OFF`); home NBA at 60 legs, test a home intercept on `history-sports/` first. Nothing changed: `CARD_RULE` 14, `COMP_MAX` 2.
