# Serie D Girone C (af.428): second look, still no history to test on (2 Dec 2026)

Task: the league now shows 31% over 81 games (home rate 33%, 25 drawn out). Find why, test one change paired and bootstrapped, fit 2025-26, confirm 2026-27 (Rule 3 gates).

## Outcome: no test, no change (the evidence cannot be built here)

- Re-checked the checkout: `history/` has no `af.*` file, `cache/` and `current/` hold no per-game af.428 results (`current/af-seasons.json` only names the season), and `API_FOOTBALL_KEY` is not set in the unattended run. The only per-game data is `predictions/` and `record-graded.json`, the scoreboard, which Rule 1 forbids fitting on. Nothing was used.
- Nothing has changed since `claude/serie-d-girone-c-2026-11-13.md` (54 games, 30%); the sample grew to 81 and the shortfall persists, so it is not just noise: 31% against a 55-60% quote is under by roughly 4 standard errors. The cause (home advantage, draws, thin priors after summer promotions and relegations, or changed girone membership) is still unidentified.
- 25 of 81 drawn out is 31% draws, high for the model's draw share, which fits the earlier hypothesis that draw handling or a shrink-to-league-mean on early-season ratings is the lever. This is a hypothesis from the scoreboard, not a tested finding.

## Not done, on purpose

- No `HOME_MULT`, `home-advantage.json` or draw-lift entry from 81 scoreboard games (Rules 1 and 5).

## What would settle it

Run from a workflow with the key: pull af.428 for 2024-25 (prior), 2025-26 (fit) and 2026-27 (check) through `sources.AF`; compare calibrated log loss for live vs a per-league draw lift vs a shrink-to-mean for ratings in the first games, paired and bootstrapped, gates 250+ check fixtures, p(worse) <= 0.30, gain >= 0.0005. Girone C has about 18 clubs, so 2026-27 will reach 250 check fixtures only after roughly 28 rounds; pool with the other Serie D gironi (af.426 to af.434) if a draw lift is tested as a group rule.
Also check whether girone membership changed between seasons (the prior then rates the wrong peer group).
