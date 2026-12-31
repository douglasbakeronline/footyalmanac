# Card legs priced 1.00-1.30: no change, the Card is stopped (31 Dec 2026)

Kofi (Value Analyst), unattended, from the HQ planner of 30 Dec.

## The gap

Planner read of the live record since 29 Oct: Card legs at 1.00-1.30, 43 of 58
landed (74%) against 46.3 expected (80% quoted), z -1.1. Under the 2-standard-error
line the repo uses for taking anything off, and a record read, never a fit (Rule 1).

## Already covered

- Live `CARD_ODDS` is (1.15, 1.90), so the band is really 1.15-1.30 (a leg under
  1.15 cannot be on the Card).
- The 1.30 floor is already pre-registered and read: `m7floor130`
  (`claude/card-floor130-row-2026-12-10.md`): fit season +0.29 units a day, p(worse)
  0.164 on 63 legs; check season +0.08, p(worse) 0.413 on 6 legs; ahead in 1 of 2
  by the gate, 69 legs, and it builds on 19 days v live's 43, so much of the lead is
  sitting out. `short` (1.15-1.35) and `m7short` are also replayed.
- Price-band read of the Card's own legs (`claude/card-price-band-row-2026-11-30.md`,
  row due at 150 legs).

A different test would be the same band on the same replays, so none was run.

## Why nothing ships

The Card is stopped (`groupings.CARD_ON` False, Douglas, 24 Dec 2026) and no session
changes a Card constant or acts on a Card tripwire without asking him. The shortfall
is z -1.1, no gate (Rule 3: 250+ check games, p(worse) <= 0.30, gain >= 0.0005) is
met on the evidence on file, and the pool and football-data replays could not be
rerun in this sandbox. If the Card is ever restarted, `m7floor130` is the variant to
read first.

Not changed: `CARD_ODDS`, `CARD_RULE`, the model, the page.
