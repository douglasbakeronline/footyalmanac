# Football 50-55% band, third read (2 Dec 2026)

HQ planner flag a third time (549 of 960 v 504.7, z +2.9). Same gap as
`band-50-55-2026-11-17.md` (bend tested, rejected) and
`band-50-55-recheck-2026-11-24.md` (re-read at 100 more calls under the new curve).

## New read (record-graded.json, locating only, nothing fitted; confidence 50-55%, strict win, late rows out)
| Calls | n | landed | expected | z |
|---|---|---|---|---|
| all | 2,182 | 1,192 | 1,143.5 | +2.08 |
| dated before 24 Nov | 1,952 | 1,055 | 1,023.1 | +1.44 |
| dated 24 Nov on (new curve, a 1.085 / b -0.20) | 230 | 137 | 120.4 | +2.19 |

(Counts differ from the planner's, which uses its own quote definition; the direction and size agree.)

The 100-call trigger set on 24 Nov is met (230) and the band is still over quote by
2 SE under the flatter curve, so the gap is not October's alone. But the trigger also
required the fit season to be 2026-27, and Rule 3 fits on the last completed season
(2025-26), which the 17 Nov replay showed on quote in this band (52.4 quoted v 52.3
landed, n 815). A 2026-27 fit cannot be confirmed on anything until the season ends.
Fitting a bend on 2026-27 and checking on the same season would be tuning on the
current season, which the gates exist to prevent. Nothing on the live record may be fitted (Rule 1).

## Verdict
No code or model change; `calibration.json` untouched. The weekly gated refit is the
mechanism and it has already moved toward the check season once. Re-test the band bend
(fit 2026-27, check 2027-28) once 2026-27 is complete; until then do not re-run this
task as a fresh idea. Suggested for the planner: suppress this flag until June 2027.
