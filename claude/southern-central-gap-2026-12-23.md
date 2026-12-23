# Southern League Premier Central (en.7sc) v its quotes, 23 Dec 2026

HQ planner (23 Dec): 94 of 156 landed against 108.0 expected (69% quoted), z -2.5. Result: no fix tested, none shipped. Second look after `claude/southern-central-gap-2026-11-09.md`; nothing has changed about what can be tested.

## Where the gap sits (record used only to locate it, Rule 1)

- The planner's `ok` credits draw reads and measures against a win-or-draw `expected`. Strictly (the pick won): 71 of 156 (45.5%) against 79.7 expected (mean pick confidence 51.1%), about z -1.3. The headline z of -2.5 is mostly the win-or-draw yardstick.
- Results: 66 home, 35 draws, 55 away (42.3% / 22.4% / 35.3%). Mean model chances: home 47.7%, draw 24.3%, away 28.0%. Draws on quote; away wins about 7 points over their quote, home about 5 under. Same direction as the wider record (`claude/home-away-tilt-2026-10-26.md`).
- Picks: 126 home, 30 away, none draws. Home picks 56 won v 65.9 expected; away picks 15 v 13.8. So the shortfall is the home picks, consistent with a home advantage that is too high for step 7.
- Celtic's Law rows (65): 29 won v 32.8 expected. Others (91): 42 v 46.8. Both halves fall short alike, so promoted sides are not the cause. No row is unrated.
- By month: Oct 29 v 32.6, Nov 27 v 26.3, Dec 15 v 20.8. No early-season pattern.
- en.7sc is board only (`sources.AF_BOARD_ONLY`, `build.NO_LIST`): none of these are Daily List picks.

## Why no fix was tested

- `history/` holds no en.7sc season and the data comes only from API-Football. This unattended run has no `API_FOOTBALL_KEY`, so a fit season (2024-25) and check season (2025-26) cannot be fetched. Nothing can pass Rule 3's gates (250+ check games, p(worse) <= 0.30, gain >= 0.0005).
- Fitting on the 156 live rows would break Rule 1.
- A per-league home-advantage refit already exists (`tools/model_ideas.py --fit-home`, `home-advantage.json`), but en.7sc has no history in it.

## What would settle it

A keyed workflow run replaying en.7sc on 2024-25 (fit) and 2025-26 (check) and testing the one idea the live gap points at: a lower home advantage for tier 7 (an away lift), through the same gates.

Nothing changed in the model, bands, calibration or grading.
