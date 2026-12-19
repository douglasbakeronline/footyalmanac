# Serie D Girone C (af.428): fifth look, still no history; do not re-run (19 Dec 2026)

Task (HQ planner): 33% strict over 100 games, home rate 37%, 29 drawn out. Test one league-level fix (home advantage or draw handling), fit 2025-26, confirm 2026-27.

## Outcome: rejected for want of evidence, no change

Re-checked before anything else: `history/` holds no `af.*` file (0), `current/` has no per-game af.428 results (`af-seasons.json` names the season only), `cache/` holds only openfootball pages, `API_FOOTBALL_KEY` is unset and api-sports answers HTTP 403 from this runner. The only per-game data is the scoreboard (`record-graded.json`, `predictions/`), which Rule 1 forbids fitting on, so it was not read. No paired, bootstrapped fit/check can be built and Rule 3's gates cannot be met.

Earlier reads, unchanged: `serie-d-girone-c-2026-11-13.md`, `-2026-11-30.md`, `-recheck-2026-12-02.md`, `-4th-look-2026-12-14.md`. The sample grew 54, 81, 99, 100 games; the hypotheses (home advantage near zero, draw share 29-31%, thin priors after summer promotions and relegations) stay untested.

## Not done, on purpose

No `home-advantage.json`, `HOME_MULT` or draw-lift entry from scoreboard games (Rules 1 and 5). The cross-league draw tests (`draw-shape-all-leagues-2026-12-12.md`) already rejected a global draw lift or cut.

## What would settle it

A workflow with the key writing af.428 (2024-25 prior, 2025-26 fit, 2026-27 check) to a committed history file, ideally pooled across Serie D's gironi (af.426 to af.434) to reach 250 check games; then the weekly `tools/model_ideas.py --fit-home` pass reads it on its own gates. Until then this planner task cannot produce a change and should be rested.
