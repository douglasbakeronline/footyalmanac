# Tennis surface, sixth issue: ATP is landing above quote, so surface is not the gap (3 December 2026)

HQ planner task of 3 Dec: ATP last 28 days 50 of 65 landed (77%) v 42.9 expected, z +1.9. Read first:
`tennis-surface-fifth-check-2026-11-24.md` and the four checks before it (map rejected on both tours:
ATP +0.0031 log loss worse, p(worse) 0.95, n=1,523).

- The sign is the other way from the task's framing: the model is *under*-confident on ATP, landing above
  quote. A wrong surface would not be expected to help picks that already over-deliver, and the planner's
  z is a live-record read, not a fit target (Rule 1).
- Every event since mid-October is hard court, the default, so any tournament-to-surface map changes no
  rating or price in the 28-day window.
- Probed 3 Dec from the CI sandbox: Sackmann `atp_matches_2026.csv` 404, tennis-data.co.uk
  `2026/2026.xlsx` 403. ESPN carries no surface field. No free automatable source; a hand-kept map is the
  idea already rejected.
- A z of +1.9 on 65 picks is under the two-standard-error line and the sample is one window; a
  recalibration would need the history test (fit on the last completed season, confirm on the current one)
  and `tennis-wta-shrink-2026-11-24.md`'s approach, not the surface.

No code or model change; gates n/a. Planner: retire this task (six times); a possible different idea is
ATP confidence shrink by band on history, only if the live over-delivery persists past 100 picks.
