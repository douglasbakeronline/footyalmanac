# Serie D Girone C (af.428): where the gap sits, test still blocked (30 Nov 2026)

Task (HQ planner): 43 of 81 "landed" (ok, a lenient read) against 51.7 expected, z -2.1. Test one league-level fix.

## Where the gap is (live record, used to locate only, Rule 1)

81 graded games. Strict wins 26 (32%). Mean model chances home / draw / away 42.3 / 29.8 / 27.9%; actual 27 / 26 / 28 of 81 = 33 / 32 / 35%.

- The shortfall is the home side. The model backs the home side 63 times: 20 won, 21 drawn, 22 lost to the away side. Away picks 4 of 14. Draws and away win rates sit near quote; the home rate is 9 points under.
- 66 of 81 picks sit under 50% confidence (25.8% won v 40.9% mean), 12 at 50-60% (42% v 55%), 3 above 60% (3 of 3).
- 9 rows unrated, none Celtic's Law.

So this league shows almost no home advantage (home 33%, away 35%) where the model gives the usual home lift. That points at a league-level home advantage entry (`home-advantage.json`, the weekly gated `tools/model_ideas.py --fit-home`), not draws or ratings.

## Why no test (same blocker as 13 Nov, `claude/serie-d-girone-c-2026-11-13.md`)

No `af.*` files in `history/`, no raw API-Football pages in `cache/`, no `API_FOOTBALL_KEY` in this run. A fit on 2025-26 and a check on 2026-27 cannot be built, so no paired bootstrap, so no change (Rules 1, 3, 5). A hand-set home advantage from 81 scoreboard games is exactly what Rule 1 forbids.

## What would settle it

From a workflow with the key: fit af.428's home advantage on 2025-26 (prior 2024-25), check on 2026-27, calibrated log loss paired and bootstrapped, gates 250+ check games, p(worse) <= 0.30, gain >= 0.0005. 81 live games would be ~5% under that, so expect the check season to be thin; the weekly `--fit-home` pass will pick it up on its own if the gates allow. Not tested, not rejected.
