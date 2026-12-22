# Antigua and Barbuda Premier Division (af.1048): no change, not testable on the replay (22 Dec 2026, Mia)

**Verdict: no model change shipped. The league cannot be put through the Rule 2 / Rule 3 gates today. Do not build a league-specific fix on the 30-game scoreboard number.**

Task: af.1048 is the weakest league with 30+ graded games (30% over 30, home rate 33%, 9 drawn out).

What was checked:
- `tune.py` excludes every `AF_EXTRA` league from its fixture set (line 105), and `replay.py` reads the same set. af.1048 is a wider league (tier 2, out of the calibration fit), so there is no walk-forward of it.
- No history is committed for it: nothing in `history/` or `current/` carries `1048`. The fixtures are fetched from API-Football at build time (key `API_FOOTBALL_KEY`, absent in this unattended session), so the fit season (2024-25, with 2023-24 as prior) could not be rebuilt.
- Rule 1: the 30 graded games sit in `record.json` / `record-graded.json`, which may not be used to choose or fit a change.

Why a fix would be wrong anyway: 30 games is one standard error of about 8 points, so 30% is a 2.3 SE miss only against a quote near 50%. League tables this small (about 10 clubs, short seasons, few results to rate from) are noise-dominated. A league-specific home advantage or draw term fitted on two short seasons would fail the 250-fixture check gate on its own (a season is roughly 90 games). Draw shape was already tested on every replayable league and rejected (`draw-shape-all-leagues-2026-12-12.md`); the per-league home advantage is refitted weekly and gated (`home-advantage.json`), which a wider league cannot enter.

What would settle it: a build session with the key that writes af.1048's 2023-24 to 2025-26 results to a snapshot, then a paired bootstrap of home advantage 1.0 against the league's fitted value, fit 2024-25, check 2025-26. It needs 250+ check fixtures; with about 90 a season it cannot pass the gate before 2028. If the league keeps landing under quote, the existing route is the caution mark (`build.unpredictable_leagues`, 1.5 SE on 50+ picks), which needs no model change.

No model, constant or page changed.
