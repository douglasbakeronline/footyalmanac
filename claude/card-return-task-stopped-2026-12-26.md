# Planner task "The Card returns 0.637 a unit over 58 groups" (26 Dec 2026)

Not acted on. The Card was stopped on 24 Dec 2026 (`groupings.CARD_ON` False,
`claude/card-stopped-2026-12-24.md`) and Douglas's decision is that no session
turns it back on, changes a Card constant or acts on a Card tripwire without
asking him. A new leg-exclusion rule or a `tools/card_replay.py` variant aimed
at changing what the live rule builds is that kind of change, and nothing
builds a new group for it to improve.

## State of the evidence

- The planner's 15 of 58 (26%) v 22.3 expected (z -2.0), 0.637 a unit, is the
  same loss the stop answered (rule 14: 5 of 27 v 11.29, -53%; whole Card 19 of
  71 v 26.34, -28%).
- Every classification the task names (sport, price band, opposition price,
  model-v-market gap) has a note and was replayed on the pool and five
  football-data seasons: `card-builder-price-2026-12-18`,
  `card-near-market-2026-12-07`, `card-m7cap160-2026-11-18`,
  `card-m7opp5` and `card-m7opp7`, `card-publish-drift-2026-12-09`,
  `card-seasons-2026-11-09`. None passed the gate on both football-data
  seasons and the pool; the shortfall sits inside every cut, so it is not a
  leg class. Day of the week is the one cut not tried, and with 58 groups
  split seven ways it cannot reach 100 legs or p(worse) 0.30.
- Dredging the live record for a losing class and then replaying a rule that
  drops it would fit on the scoreboard (Rule 1) and, at this sample, find noise.

## If Douglas turns the Card back on

Pre-register a day-of-week variant in `tools/card_replay.py` before reading
it, and test on five football-data seasons plus the pool, paired and
bootstrapped.

## Changed

Nothing in code or data.
