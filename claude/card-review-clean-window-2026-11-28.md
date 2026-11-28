# The Card review reads the real-price window itself (28 Nov 2026)

Build session, 28 Nov 21:17 London slot. Two days before the 30 Nov review.

## Why

The review agenda (`card-review-agenda-2026-11-30.md`, section 3) asked the
session running the review to rerun `tools/card_replay.py --since 2026-11-10`
by hand: from 10 Nov every Card leg reached the pool at a real price
(`card-leg-unreplayable` silent), so that replay's live row is the real
Card's legs. The nightly issue's variant table reads from 29 Oct, where most
legs to 9 Nov were archived as estimates, and its rule 14 v rule 13 / rule 12
row is that whole window.

## What changed

- `card_replay.main(argv=None)`: the replay takes its arguments, so it can be
  run in-process on another window. The command line is unchanged.
- `card_review_post.clean_window_reports()` runs it from `CLEAN_FROM`
  (2026-11-10) at the first and the last pre-start price (seed 7 each time, as
  a standalone run), quietly; no workflow change (`.github/` untouched).
- `clean_window_section()` writes "The Card from 2026-11-10, the real-price
  window" into the nightly issue, before "Every Card rule on the same days":
  live, `rule13`, `rule12`, and every variant ahead of live at either price
  (p(worse) at most 0.30 on days it differs), each at both prices with the
  days and legs it differs on. A variant is named ahead only when it is ahead
  at both; rule 6 family variants (one change to rule 6, not candidates under
  rule 14) and variants that built nothing are left out.

## The read at 28 Nov (pool to 28 Nov, 19 days)

| | first price | last price |
|---|---|---|
| live (rule 14 machinery) | 10 groups, 4 won v 4.2, -1.2% | 6 groups, 2 won v 2.69, -20.8% |
| `rule13` | 35, 14 v 13.95, -6.2%; -0.23 a day, p(worse) 0.68 | 34, 13 v 13.67, -12.6%; -0.32, 0.71 |
| `rule12` | 22, 9 v 9.23, +1.8%; +0.06, 0.48 | 22, 9 v 9.18, -5.6%; +0.00, 0.51 |
| `comp3` | 12, 6 v 5.08, +24.3%; +0.61, 0.13 (3 days, 12 legs differ) | 11, 6 v 4.85, +37.2%; +1.19, 0.07 (6, 21) |
| `pay15` | 12, 10 v 7.18, +41.0%; +1.01, 0.07 (10, 24) | 15, 10 v 8.94, +17.8%; +0.71, 0.14 (11, 30) |

Rule 13 is behind live at both prices in the clean window, as on the whole
archive; rule 12 is level. Nothing says switch. Ahead at both prices but far
under the 100-leg gate: `comp3` (three picks from one competition, mostly NBA
nights), `pay15` (the 1.5x payout), and `m7opp9` and `m7short` on 2 to 7 differing
days with 3 to 9 differing legs. `m7opp5` and `m7cap160` are ahead at the
first price only: at the last they differ from live on one day and no legs
(live lost a group they did not build), which the section does not count as
ahead. Watch,
do not act: no Card rule changes before the 30 Nov read, and every one of these
is short of 100 differing legs.

## Tests

`tests/test_card_review_post.py` `CleanWindow`: the rows, ahead at both
prices only, rule 6 family and empty variants left out, nothing when the
replay cannot run. The module stubs `clean_window_reports` for the tests that
feed their own replay files.

## Not changed

Any Card rule (`CARD_RULE` stays 14), the replay's numbers, the workflow, the
page, the record.
