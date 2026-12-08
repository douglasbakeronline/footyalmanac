# Which legs land at their quote? Seventh look, no rule, no change (8 Dec 2026)

**Result: no leg-selection change shipped. A dated note only: the evidence still cannot meet the Rule 3 gates.**

Not repeated: the football-data scans (`leg-property-scan-2026-10-23.md`, `leg-property-rescan-2026-10-31.md`), the edge retests (latest `odds-edge-retest-2026-12-08.md`: no cell with 250+ legs positive on both seasons), and the fifth and sixth looks.

## What was counted

`groupings-archive/pool-*.json.gz`, 43 daily files (30 Oct to 8 Dec). Football legs, real price (not `est`), not `multOnly`, `p` 65%+, one row a fixture id: about 115 by a quick count of the leg's own `p`. The sixth look's stricter filter (no draws, min(model, fair)) found 131 on 1 Dec, so the pool is still in the same range and under the 250 a fit / check split needs. No outcomes were read, since a cut of this size cannot pass a gate either way and the scoreboard is never fitted on (Rule 1). Celtic's Law is still not carried per pool leg. The "lose no more than a fifth of eligible legs" condition is moot with no rule to test.

## Verdict

Seven looks, one answer: no property (sport, tier, tested band, side, price, rating gap) holds on both football-data seasons, and the pool is under the leg count for a split. Rescan once, via `tools/card_replay.py`, when the pool holds 250 settled real-priced football legs. Nothing to repeat before then.
