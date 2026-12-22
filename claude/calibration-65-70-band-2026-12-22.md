# Football 65-70% band lands over its quote, third read (22 Dec 2026, Andrew)

Planner flag: 3892 of 5614 landed (69%) v 3793.5 expected, z +2.8 (pick-or-draw
`ok` measure, the whole record). Report by nature; gates n/a. No code,
`calibration.json` or record file moved (Rules 1 and 5).

Not a new fault. Already read on 13 Dec (`claude/calibration-65-70-band-2026-12-13.md`)
and re-measured on 21 Dec (`claude/calibration-rerun-2026-12-21.md`, walk-forward
replay on the live curve a 1.085, b -0.20, unchanged since 23 Nov):

- Check 2026-27: 65-70% +7.1 [+0.5,+13.6] (n 121); span 60-70% +5.3 [+0.8,+9.6].
- Fit 2025-26: span 60-70% +0.1; the surplus is absent there. Pooled 65-70% +3.7.
- 60-65% on quote in both seasons, so it is a bump in one band of one season, not a
  slope a straight line in confidence can bend to follow. Lifting the line would
  push 60-65% over-quoted.
- The planner's z grows with n (+2.6 to +2.8 as 410 calls were added) while the
  strict gap stays about +3 to +5 points: the same effect, more calls.

Direction is under-confident, the safe side. Rule 3 needs both seasons to agree:
they do not, so no refit passes. A per-family (core v wider) curve was not built:
the core-league gap is one season old and would be fitted on the check season.
The weekly `tune.py --fit` stays the only route to `calibration.json`.

Re-run only when the fit season shows the same gap or the check season's 65-70%
band passes 250 calls with the fit season agreeing. Do not re-test a refit of the
line on this band before then.
