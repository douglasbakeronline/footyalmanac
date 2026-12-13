# The prior fill's break read: League One and League Two 2025-26 (13 Dec 2026)

Build session, 13 Dec 2026, 08:34 London.

## What the first named refusals said

The 08:08 UTC build (run 49085042985), the first after the refusal line named
its disagreements:

- en.3 2025-26: openfootball scored 356 of 552, football-data 552 results,
  256 of 342 scored pairs agree; refused, 86 disagree, 0 reversed. Examples:
  2025-11-06 Reading v Stevenage 2-0 (football-data 1-0); 2025-11-08
  Northampton v Mansfield 1-1 (2-1); Wycombe v Leyton Orient 2-1 (4-1);
  Blackpool v Cardiff 0-2 (3-1).
- en.4 2025-26: 276 of 564 scored, 178 of 274 agree; refused, 96 disagree,
  0 reversed; every example 8 Nov 2025.

## Which source is right

A third source sides with football-data: ESPN's match page (gameId 745322)
has Reading 1-0 Stevenage on 6 Nov 2025, and Betfred's match page the same;
a SportyTrader result title reads "Blackpool 3-1 Cardiff final score - 8
November 2025". openfootball's 2-0 and 0-2 are wrong.

Where it goes wrong, read from openfootball's files themselves (fetched here):
both 2025-26 files change format at round 15 (6-8 Nov 2025). Rounds 1-14 put
the score at column 62, rounds 15-23 at column 60 (en.3 rounds 24-31 vary,
49-58, carry no half-time and were the ones dated a year early,
`claude/en3-year-slip-2026-12-13.md`). The scores from round 15 are not
2024-25's copied over: the same ordered pairs match last season's score about
no more often than the true early rounds do (en.3 rounds 15-31 12 of 94, rounds 1-14 7 of 82).

So League One and League Two clubs are rated today from 2024-25 weighted with
openfootball's 2025-26 rows, from round 15 on mostly wrong scores. Both are
core leagues the Card can take legs from.

## What shipped (on trial)

`sources._prior_break`: on a refusal for disagreeing scores, the date the
disagreements start from is named as a break when the scored pairs before it
are clean (at least `PRIOR_FILL_CHECK_MIN` of them, no more than
`PRIOR_FILL_DISAGREE` differing) and at least `PRIOR_FILL_BREAK_SHARE` (half)
of the pairs from it differ (at least `PRIOR_FILL_CHECK_MIN`). With
`PRIOR_FILL_BREAK` on, openfootball's scored rows before the break stand and
football-data's results are taken from it on, under the same one-way name map
and duplicate guard. `PRIOR_FILL_BREAK` is False: the refusal line gains
"break YYYY-MM-DD: N scored pairs before it clean, K of M from it disagree;
would take football-data from it", and nothing is rated differently.

A single noisy disagreement before the break, or a break the later pairs
mostly agree with, names nothing: the read fails safe.

## What the next session does

Read the next build's "PRIOR FILL en.3" and "en.4" lines. If both name a
break on 6-8 Nov 2025 with every earlier pair clean, set `PRIOR_FILL_BREAK =
True` (a release and a note); the line then reads "filled football-data from
the break" with a total near 552. If no break is named, the earlier rounds
disagree too: read the examples before going further. The Monday refit's fit
season gains these games and gates itself.

## Tests

`tests/test_prior_fill_break.py` (8): the break named and openfootball kept
while off, football-data taken from the break when on (names openfootball's),
noise before the break, a mostly right tail and too few clean pairs each
refusing it, both log lines, off by default. Full suite 2,216 green;
`nametest.py` clear; fast build exit 0 (no ESPN or football-data from the
sandbox, so its PRIOR FILL lines read "not read").
