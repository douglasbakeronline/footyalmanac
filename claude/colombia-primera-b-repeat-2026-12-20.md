# Colombia Primera B (af.240): second ask, still no testable history (20 Dec 2026)

Task repeated: "34% over 70 games (home rate 31%, drawn out 27)". Mia, unattended.

## Found
- Same blockers as `claude/colombia-primera-b-2026-12-03.md`: no `API_FOOTBALL_KEY` in the sandbox, no `.afcache/`, no `history/` or `current/` file for af.240, and `tune.load` leaves `AF_EXTRA` leagues out of every replay. No fit season or check season can be built, so Rules 2 and 3 cannot be met.
- Rule 1 bars reading the record to fit. 27 of 70 drawn (39%) against about 25% in the big leagues is the whole story the 70 games can tell: strict "pick won" accuracy is capped by the draw share, so 34% is not by itself a model fault. Going by that record is the tuning-on-the-scoreboard Rule 1 forbids.
- Two tasks in three weeks have reached the same dead end; the planner keeps ranking this league because the measure is strict win rate, not calibration.

## Not done
No model number, home advantage or draw term changed. The existing caution mark (`build.unpredictable_leagues`) stays the treatment.

## What would settle it
As the 3 Dec note: fetch af.240 seasons 2025 and 2026 into a snapshot for a one-off `tune.py --snapshot` run, test league home factor / Dixon-Coles rho fit on 2025 and checked on 2026 (250+ check fixtures, p(worse) 0.30 or under, gain 0.0005). The planner should skip `AF_EXTRA` leagues until that history exists.
