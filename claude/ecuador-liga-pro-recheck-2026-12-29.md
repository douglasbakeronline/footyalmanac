# Ecuador Liga Pro (ec.1): the 20 Dec rejection re-checked, still blocked (29 Dec 2026, Mia)

**Verdict: rejected again, no model change, no new test run.**

The same task came back (ec.1 36% over 80 graded games, home 39%). The 20 Dec note
(`ecuador-liga-pro-2026-12-20.md`) named its reopen condition: a 2024 ec.1 season on
file, so fit and check seasons both replay (Rule 3), or ec.1 passing the weekly
`--fit-home` gate itself. Checked on 29 Dec:

- `history/` holds `ec.1-2025.json` only; `current/` holds `ec.1-2026.json`. No 2024 file.
  `engine.py` still lists `prev: ["2025", "2024"]`, but no 2024 file exists to read.
- `home-advantage.json` still carries ec.1 at 0.9791 from the 29 Oct fit; no change since.
- Rule 1 held: nothing here reads `record.json`.

Re-running the four candidates (home factor 1.00 / 1.02, league RHO -0.03 / -0.12) would
repeat check-season-only numbers picked from four tries, which Rule 3 does not accept.
The 20 Dec table stands (best: RHO -0.03, -0.0010 log loss, p(worse) 0.13, and the
draw-shape idea was rejected across every league on 12 Dec).

Not changed: engine, home-advantage.json, calibration, any page.
Reopen when: a 2024 ec.1 season is backfilled (a human or an API-Football backfill
commit to `history/`; sessions may not edit `history/`), or ec.1 passes `--fit-home`.
