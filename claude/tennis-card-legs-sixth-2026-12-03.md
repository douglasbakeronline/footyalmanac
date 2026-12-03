# Card tennis legs, 8 of 16 v 12.2 expected: sixth read (3 Dec 2026)

Task (HQ planner, 3 Dec): tennis legs on the Card since 29 Oct, 8/16 landed (50%) v 12.2 expected (77% quoted), z -2.5. Find the kind of favourite the Card over-rates and replay a rule leaving it out; propose `CARD_SPORTS_OFF` if the sport is two standard errors under on 50+ legs.

## Read
- `groupings-record.json` `cardLegsBySport.tennis` at 3 Dec: 42 legs, 23 landed v 29.9 (z -2.38). At today's 75% floor (`atFloor`): 16 legs, 11 landed v 12.68 (z -1.04). The planner's 16-leg window is this floor population, but it counts 8, not 11: it reads a different slice of the same record (likely settled groups only) and its z is on 16 legs, one standard error of about 1.7 legs.
- The 42 are the same population read on 13, 19, 26 and 28 Nov (`tennis-legs-gap-2026-11-13.md`, `tennis-card-legs-reread-2026-11-26.md`, `tennis-legs-gap-2026-11-28.md`); legs since the floors are on quote.
- Neither tripwire is met: 16 legs at the floor is under the 50-leg rule, and the all-legs count sits at z -2.38 mostly from legs the 75% floor and the 85% / 75% changes already removed.

## Why no rule was replayed
The pool holds no tennis price history before 30 Oct, so the Rule 3 gates (250+ check games, fit season then check season) cannot run on a leg rule. Cuts on cells of a few legs read from the scoreboard would be fitting on the record (Rule 1). Graded tennis overall lands on quote from 70% up.

## Standing
No code change, no `CARD_SPORTS_OFF` proposal. The tripwire (50 legs at the floor, z -2) decides. The planner's tennis task should read `atFloor`, not a settled-groups slice of 16.
