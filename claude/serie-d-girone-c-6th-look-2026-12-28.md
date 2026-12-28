# Serie D Girone C (af.428): sixth look, still no history; rest this task (28 Dec 2026)

Task (HQ planner): 33% over 107 games, home rate 37%, 32 drawn out. Test one league-level fix (home advantage or draw handling), fit on the last completed season, confirm on the current one.

## Outcome: not tested, no change (a note, not a gate pass)

Checked first: `history/` holds no `af.*` file (0), `current/` has only `af-seasons.json` (season names), `cache/` holds no API-Football pages, `API_FOOTBALL_KEY` is unset in this run. Rule 1 forbids fitting on the scoreboard, so `record.json` was not read. No paired, bootstrapped fit/check can be built, so Rule 3's gates cannot be met. Nothing is rejected on evidence: the hypotheses (home advantage near zero, draw share around 30%, thin priors after summer promotions and relegations) are untested.

The sample grew 54, 81, 99, 100, 107 games across the six looks. Earlier reads: `serie-d-girone-c-2026-11-13.md`, `-2026-11-30.md`, `-recheck-2026-12-02.md`, `-4th-look-2026-12-14.md`, `-5th-look-2026-12-19.md`. The cross-league draw tests (`draw-shape-all-leagues-2026-12-12.md`) already rejected a global draw lift or cut.

## What would settle it

A workflow with the key that writes af.428 (2024-25 prior, 2025-26 fit, 2026-27 check), ideally pooled over Serie D's gironi (af.426 to af.434) to reach 250 check games, to a committed history file; the weekly `tools/model_ideas.py --fit-home` pass then judges it on its own gates. Until that exists this planner task cannot produce a change and should be rested.
