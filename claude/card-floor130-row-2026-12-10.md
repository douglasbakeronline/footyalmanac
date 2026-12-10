# The 1.30 floor as a decisions-table row, and its first football-data read (10 Dec 2026)

Build session, 10 Dec 03:17 London, unattended.

## What changed

`m7floor130` (`CARD_ODDS` 1.30-1.90, no Card leg under 1.30) was
pre-registered on 9 Dec by the office agent (#727,
`claude/card-floor130-2026-12-09.md`) but had no row in the nightly review's
decisions table, so nothing would have said when it came due. It now reads
by the same whole gate as `m7near5`, `m7near10`, `m7pickfair` and
`m7pickhalf` (`card_review_post.decisions_section`): ahead of live on the
pool at the first and the last pre-start price, 100+ legs and p(worse) 0.30
or under at each, ahead on both football-data seasons. A pass goes to
Douglas (a Card rule change; rule 14 was his call). Nothing live changed.

#727 was conflicting on `RELEASES.md` only; main was merged into its branch
(no force push), its checks passed and it was merged.

## The first football-data read, from #727's CI run

The 9 Dec note said the football-data seasons were not run (no network in
the sandbox). The pull request's own `card-legs-history.yml` run did run
them (job log of 9 Dec 21:39 UTC; the artifact cannot be fetched from the
sandbox, the log can). The committed `card-legs-history.json` will carry
the same at the Monday tune run, so the decisions table reads "no
football-data read on file" for `m7floor130`, `m7pickfair` and `m7pickhalf`
until 14 Dec.

| variant | fit season v live | check season v live | pooled |
|---|---|---|---|
| `m7floor130` | +0.29 units a day, p(worse) 0.164, 63 legs | +0.08, p(worse) 0.413, 6 legs | 23 groups, 15 won v 8.42 expected, 69 legs, return 1.736; +0.26 a day, p(worse) 0.169, ahead in 2 of 2 |
| `m7pickfair` | -0.32, p(worse) 0.891, 138 legs | identical | 53 groups, 24 won v 21.59, -0.28 a day, p(worse) 0.897 |
| `m7pickhalf` | -0.06, p(worse) 0.598, 138 legs | identical | 53 groups, 26 won v 21.68, -0.05 a day, p(worse) 0.605 |
| live (fit season) | 49 groups, 23 won v 20.1, return 1.156 | | |

Read:

- `m7floor130` is ahead in both seasons by sign, but only the fit season
  clears the gate's p(worse) 0.30; the check season differs on 6 legs. By
  the table's test (`fd_beats`) it is ahead in 1 of 2. It also builds on 19
  days against live's 43, so much of the lead may be sitting out (the
  pool's `lead_split` will say). 69 legs, under 100. Waiting.
- `m7pickfair` (choose the group on the bookmakers' fair chance) is behind
  live on the fit season and identical on the check season, so it cannot
  pass however the pool reads; `m7pickhalf` is level. The builder's
  shortfall (chosen legs z -3.03 from 29 Oct, `builder_tally`) is not
  mended by choosing on the price, on this evidence.

## What was not changed

No Card constant, no `CARD_RULE`. The pool read of `m7floor130` (39 legs,
+5% v live +4%) stands as in the 9 Dec note.
