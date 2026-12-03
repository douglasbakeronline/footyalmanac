# Colombia Primera B (af.240): no change, no testable history (3 Dec 2026)

Task: "Lift accuracy in Colombia Primera B" (32% over 68 graded games, home rate 29%, 27 drawn). Mia, unattended.

## What was found

- af.240 is a wider API-Football league (`af-leagues.json`: id 240, season 2026, prev 2025 and 2024; `engine.AF_EXTRA`). Its results arrive only from the API at build time (`.afcache/`, never committed, no `history/` file, no `current/` file). `tune.load` leaves `AF_EXTRA` leagues out of every replay on purpose (calibration fit, `home-advantage.json`, backtest). The sandbox has no `API_FOOTBALL_KEY`, so no fit season and no check season could be built.
- Rule 1 forbids reading `record.json` / `record-graded.json` to fit, so the 68 games cannot be the evidence either.
- Without history there is no paired, bootstrapped fit-on-last-season, confirm-on-current test (Rules 2 and 3), so no model number may change.

## Why a change would be unsound anyway

- 68 games is far too few: the standard error of a landed rate at n 68 is about 5.7 points, and a league-specific home advantage or draw term is fitted on one season of results in a league that is mostly drawn (27 of 68 drawn, 40%, against about 25% in the big leagues). Strict "pick won" accuracy for a pick-the-winner model is capped by that draw share: a league where 40% of games are drawn cannot show a 50%+ win rate for the favourite.
- A one-league patch chosen after seeing its record is a fit on the scoreboard.

## What would settle it

1. Fetch af.240 seasons 2024, 2025 and 2026 (about 3 calls, once the Pro plan or free quota allows) into a snapshot for `tune.py --snapshot`; the replay would need af.240 added to its code list for this one-off test (not committed as a standing change).
2. Test a league draw rate through the Dixon-Coles rho or a league home factor, fit on 2025, check on 2026, paired and bootstrapped, gates: 250+ check fixtures (Primera B plays about 300 a season, so the check fits only late in 2026), p(worse) 0.30 or under, gain 0.0005.
3. Treat the existing ⚠️ caution mark (`build.unpredictable_leagues`, 1.5 SE on 50+ picks) as the honest treatment meanwhile: this league is flagged, not hidden.

Nothing in the model, record or page changed.
