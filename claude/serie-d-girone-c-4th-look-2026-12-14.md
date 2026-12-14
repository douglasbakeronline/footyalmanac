# Serie D Girone C (af.428): fourth look, still no history to test on (14 Dec 2026)

Task (HQ planner): 54 of 99 landed (55%) against 63.3 expected (64% quoted), z -2.0. Test one league-level fix.

## Outcome: no test, no change

Re-checked before doing anything: `history/` holds no `af.*` file (0 of its files), `cache/` and `current/` hold no per-game af.428 results (`current/af-seasons.json` names the season only), and `API_FOOTBALL_KEY` is unset in this unattended run. The only per-game data is the scoreboard, which Rule 1 forbids fitting on. No paired, bootstrapped fit (2025-26) / check (2026-27) can be built, so Rule 3's gates cannot be met.

Earlier reads, unchanged: `serie-d-girone-c-2026-11-13.md`, `-2026-11-30.md`, `-recheck-2026-12-02.md`. The gap has narrowed on the planner's lenient "landed" read (z -2.1 at 81 games to -2.0 at 99), consistent with a thin-data league drifting back towards quote; the strict-win shortfall located before (home side 9 points under quote, 66 of 81 picks under 50% confidence) was not re-measured.

## Not done, on purpose

No `home-advantage.json`, `HOME_MULT` or draw-lift entry from scoreboard games (Rules 1 and 5). Repeating the same note adds nothing: this task should not be re-run until the data exists.

## What would settle it

A workflow with the key that writes af.428 (2024-25 prior, 2025-26 fit, 2026-27 check) to a committed history file; then the weekly `tools/model_ideas.py --fit-home` pass can read the league on its own gates. Pooling Serie D's gironi (af.426 to af.434) is the way to reach 250 check games. Not tested, not rejected.
