# Which legs land at their quote? Sixth look, no rule, no change (1 Dec 2026)

**Result: no leg-selection change shipped. A dated note only: the evidence cannot meet the Rule 3 gates yet.**

Not repeated: the football-data scans (`leg-property-scan-2026-10-23.md`, `leg-property-rescan-2026-10-31.md`), the edge retests (latest `odds-edge-retest-2026-12-01.md`: no cell with 250+ legs positive on both seasons, the model-below-market control +2.3 / +2.0) and the fifth look (`leg-property-fifth-2026-11-24.md`).

## What was counted

`groupings-archive/pool-*.json.gz`, 36 daily files (30 Oct to 1 Dec). Legs: football, real price (not `est`), not `multOnly`, no draws, model 65%+, one row a fixture. **131 eligible legs**, of which only the ones already started have a result; the 24 Nov look had 98 settled. The 250 the gates need is about three weeks away at about 5 a day. No outcomes were read this time, since a cut of a window this size cannot pass a gate either way, and the scoreboard is never fitted on (Rule 1).

Celtic's Law is still not carried per pool leg, so it cannot be cut. The "no more than a fifth of eligible legs lost" condition is moot with no rule to test.

## Verdict

Six looks, one answer: no property (sport, tier, tested band, side, price, rating gap) holds on both football-data seasons, and the pool is under the leg count for a fit / check split. Rescan at 250 settled real-priced football legs via `tools/card_replay.py`. Nothing to repeat before then.
