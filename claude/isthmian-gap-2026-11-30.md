# Isthmian League Premier (en.7i) v its quotes, third read, 30 Nov 2026

HQ planner (28 Nov): 61 of 104 landed against 70.5 expected, z -2.0. Result: no fix tested, none shipped. Follows `claude/isthmian-gap-2026-10-26.md` and `claude/isthmian-gap-2026-11-22.md`.

## What the gap is (located on the live record, never fitted on)

- On `record-graded.json` at 30 Nov: 114 graded rows, 30 Sep to 28 Nov 2026. `ok` 69 (credits draw reads) v 77.3 expected: the planner's gap, not comparable with a win test.
- Strictly (the pick won): 56 of 114 (49.1%) v 58.5 expected (51.3%), z -0.47. Inside noise; the headline -2.0 is the draw-read bookkeeping, as on 26 Oct (-0.49) and 22 Nov (-0.59).
- Results: 52 home, 22 draws, 40 away. Mean model chances 48.7 / 23.4 / 27.9. Observed 45.6 / 19.3 / 35.1. Away under-quoted by about 7 points, draws over-quoted by about 4, home slightly over: the wider-record pattern in `claude/home-away-tilt-2026-10-26.md`. The model picked home 91 times, away 23.
- Board only (`AF_BOARD_ONLY`, `NO_LIST`): no Daily List picks.
- One season of dates, so no early-season or promoted-side split is possible.

## Why no fix was tested

- `history/` and `current/` hold no en.7i season, and this unattended run has no `API_FOOTBALL_KEY`, so no 2024-25 fit or 2025-26 check can be built. Rule 3's 250 check games cannot be met.
- Fitting on the live rows would break Rule 1.
- The one candidate, an away/draw tilt for tier 7, is the rejected global `ha_scale` idea at league level; the weekly gated per-league home advantage refit covers it once the league has history.

## What would settle it

A keyed workflow run that backfills en.7i 2024-25 and 2025-26, then `tools/model_ideas.py --fit-home`. Do not reopen on the live record alone: three reads (45, 101, 114 rows) all give z between -0.5 and -0.6 on the strict test.

Nothing changed in the model, bands, calibration or grading.
