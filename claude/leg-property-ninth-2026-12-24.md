# Which legs land at their quote? Ninth look, no rule, no change (24 Dec 2026)

**Result: no leg-selection change shipped. A dated note only: the evidence still cannot meet the Rule 3 gates.**

Not repeated: the football-data scans (`leg-property-scan-2026-10-23.md`, `leg-property-rescan-2026-10-31.md`), the edge retests (latest `odds-edge-retest-2026-12-16.md`), the eighth look (`leg-property-eighth-2026-12-16.md`), the builder and near-market variants. The Card is stopped (24 Dec 2026), so a leg rule for it has nothing to feed.

## What was counted

`groupings-archive/pool-*.json.gz`, 59 daily files (30 Oct to 27 Dec). Football legs, not `multOnly`, one row per event and date, model chance (`pModel`) 65%+: 225 on a deliberately loose filter (it does not drop estimate-priced legs exactly as the earlier looks did, so it is not comparable to their 141). Strictly real-priced legs at `p` 65%+ are fewer, so still under the 250 a fit / check split needs. No outcomes were read (Rule 1: never fitted on the scoreboard; a cut this size cannot pass a gate either way). The "lose no more than a fifth of eligible legs" condition is moot with no rule to test.

## Verdict

Nine looks, one answer: no property (sport, tier, tested band, side, price, rating gap) holds on both football-data seasons, and the pool is below the leg count for a split. Rescan once at 250 strictly real-priced legs (about late Feb 2027) via `tools/card_replay.py`.
