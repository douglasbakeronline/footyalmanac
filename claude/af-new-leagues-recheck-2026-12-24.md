# Croatia, Serbia, Ukraine, Hungary, Korea, UAE: fourth re-check (24 Dec 2026)

Nothing missing, nothing added; the planner reissued a task that is done. See `claude/af-new-leagues-coverage-2026-10-30.md` and the 10 and 18 Nov re-checks.

- All six are covered: `sources.AF_NEW` (hrv.1 210, hun.1 271, srb.1 286, ukr.1 333, kr.1 292) and the UAE as `af.301` / `af.303`; `af-leagues.json` also carries Croatia's Second NL, Hungary's NB II and NB III, Serbia's Prva Liga and Srpska Liga, Ukraine's Persha and Druha Liga.
- `predictions/2026-12-23.json`: af.301 10 fixtures, af.303 7; the five top flights have none (winter break in Croatia, Hungary, Serbia, Ukraine; K League off-season), as expected in December.
- Extra API allowance per build: 0 (shared day pool).
- Still off the Daily List (`NEW_BOARD_ONLY`, `LIST_MIN_AFX` 75%). `nametest.py` clear.
- Rule 3 replay still not runnable: `history/` holds no prior seasons for the five top flights. The open step is a CI `backfill` of two prior seasons and a `replay.py` run; until then no hit-rate claim and no list admission.
