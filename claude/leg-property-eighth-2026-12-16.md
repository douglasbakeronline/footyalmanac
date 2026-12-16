# Which legs land at their quote? Eighth look, no rule, no change (16 Dec 2026)

**Result: no leg-selection change shipped. A dated note only: the evidence still cannot meet the Rule 3 gates.**

Not repeated: the football-data scans (`leg-property-scan-2026-10-23.md`, `leg-property-rescan-2026-10-31.md`), the edge retests (latest `odds-edge-retest-2026-12-16.md`: no cell with 250+ legs positive on both seasons), the seventh look (`leg-property-seventh-2026-12-08.md`) and the builder and near-market variants (`card-builder-maximin-2026-12-12.md`, `card-m7opp7-2026-12-12.md`, `card-m7min70-2026-12-12.md`).

## What was counted

`groupings-archive/pool-*.json.gz`, 51 daily files. Football legs, real price (not `est`), not `multOnly`, `p` 65%+, one row a fixture id: 141 (115 on 8 Dec, 131 on 1 Dec by a stricter filter). The 250 a fit / check split needs is not reached. No outcomes were read: a cut this size cannot pass a gate either way, and the scoreboard is never fitted on (Rule 1). Celtic's Law is still not carried per pool leg. The "lose no more than a fifth of eligible legs" condition is moot with no rule to test.

## Verdict

Eight looks, one answer: no property (sport, tier, tested band, side, price, rating gap) holds on both football-data seasons, and the pool is under the leg count for a split. At the current rate (about 26 legs a week) 250 arrives around late February 2027. Rescan once then via `tools/card_replay.py`; nothing to repeat before.
