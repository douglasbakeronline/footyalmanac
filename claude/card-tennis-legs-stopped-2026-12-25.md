# Card tennis legs 9 of 18 v 14 expected: no action, the Card is stopped (25 Dec 2026)

HQ planner task (24 Dec): tennis legs on the Card since 29 Oct, 9 of 18 landed v
13.9 expected, z -2.8; replay a rule excluding the kind of favourite, or propose
tennis for `CARD_SPORTS_OFF`.

## Read

- `groupings-record.json` `cardLegsBySport.tennis` on 25 Dec: 44 legs, 24 landed
  v 31.56 expected (z -2.57). At the live floor (`atFloor`, 75%+): 18 legs, 12
  landed v 14.35 (z -1.38). The planner's 9 of 18 is not the record's
  figure; its tennis count is another cut of the same legs and I did not
  reproduce it.
- The tripwire (50+ legs at the floor, two standard errors under) has not fired:
  18 legs is a third of the way there, and z -1.38 is inside it.
- The record is used only to locate the gap (Rule 1). 18 legs cannot be split
  by competition, price, side and opposition price without every cell holding
  two to five legs; any rule found that way is a fit to noise.

## Decision

**No change.** Douglas stopped the Card on 24 Dec
(`claude/card-stopped-2026-12-24.md`): no session changes a Card constant or acts
on a Card tripwire without asking him. `CARD_SPORTS_OFF` is a Card constant and
`build_card` no longer runs, so a tennis exclusion could change nothing a reader
sees. Tennis on the Daily List is untouched; its own record is graded
separately and is on quote at 75%+ over the whole record.

## If the Card is turned back on

Re-run the cut on `card_replay.py`'s pool (tennis legs, by tour, competition
tier, price band, opposition price) once the tennis legs at the floor pass 50,
then put `CARD_SPORTS_OFF` to Douglas with the numbers.
