# Tennis legs in the Odds tab's groups, 31 of 49 v 37 expected: no action, the Card is stopped (30 Dec 2026)

HQ planner task (30 Dec): tennis legs in groups since 19 Oct, 31 of 49 landed
(63%) v 37.4 expected (76% quoted), z -2.2; find the kind of leg that falls
short and replay a rule leaving it out.

## Read

- `groupings-record.json` `cardLegsBySport.tennis` today: 26 legs, 12 landed v
  19.52 (z -3.45); at the 75% floor (`atFloor`) 16 legs, 10 v 12.72 (z -1.69),
  tripwire (50 legs at the floor, z -2) not fired. The planner's 49 legs is a
  wider cut of group legs (older Doubles, Trebles, Wider, Multipliers included)
  which I did not reproduce exactly.
- Same finding as the 10 Dec, 18 Dec and 25 Dec reads
  (`card-tennis-legs-read-2026-12-10.md`, `tennis-card-legs-ninth-read-2026-12-18.md`,
  `card-tennis-legs-stopped-2026-12-25.md`): the shortfall sits mostly in legs
  under the Card's floors that were later raised; at today's floor the gap is
  inside two standard errors.
- Splitting 16 to 49 legs by tier, band, side and price leaves cells of two to
  six legs. Any rule found that way is a fit to the record (Rule 1); no
  history replay exists for tennis Card legs with prices (tennis has no
  football-data-style priced seasons), so Rule 3's gates cannot be run.

## Decision

**No change; a note, not a code change.** Douglas stopped the Card on 24 Dec
(`claude/card-stopped-2026-12-24.md`): no session changes a Card constant,
`CARD_SPORTS_OFF` included, or acts on a Card tripwire without asking him, and
`build_card` no longer builds, so a tennis exclusion could change nothing a
reader sees. Tennis on the Daily List is a separate record, rated by its own
model (dominance rating since 26 Dec, bar 88% for men) and untouched.

## If the Card is turned back on

Re-read `cardLegsBySport.tennis.atFloor` at 50 legs; if z is -2 or under,
`CARD_SPORTS_OFF` gets "tennis" (the standing tripwire).
