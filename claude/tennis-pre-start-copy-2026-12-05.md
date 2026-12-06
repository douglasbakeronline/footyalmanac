# Tennis: the pre-start copy kept, and staked legs settled from the result (5 Dec 2026)

## What the Card review found

The nightly Card review of 5 Dec had one integrity finding: `pending-24h`, a
List 2x leg, Darja Semenistaja v Diletta Cherubini (Quito Open quarter-final,
4 Dec). The result was on file in `history-tennis/wta.json` (id 186915,
Semenistaja 6-3 6-2), yet the leg was still pending at the 19:40 UTC build.

## Root cause

- The match was listed 15:00 UTC; ESPN recorded its start as 15:05.
- A build at 15:38 UTC still saw it as "pre" and priced it again.
- `build_tennis.archive` merges by match id and keeps only the latest copy, so
  the 15:38 copy replaced the copies published since 01:25 (`firstPublished`
  was kept, the price was not).
- `score_tennis.load_predictions` grades only a copy published before the
  recorded start (the publish-before-start rule), so the one copy left was
  refused as late. With no grade in `tennis-record.json`, `groupings.settle`
  had nothing to read and the leg sat pending.

This is the 7 Nov case (Andreescu v Giovannini) the other way round: then the
recorded start was later than the listed one; here a build ran after the real
start while ESPN still said "pre".

## Size

Tennis rows archived since 1 Nov whose kept copy is late but whose
`firstPublished` beat the start: **63 of 74 late rows** (9 Daily List, 19
reserve, 35 other). Each is a prediction published in time and missing from
the tennis record. Only one archived Card or List group leg was affected
(this one).

## The fix

1. `build_tennis.archive` keeps `preStart`: when a build's copy is published
   at or after the listed start, the last copy published before it is kept on
   the row (and carried through later copies). A copy before the listed start
   needs none.
2. `score_tennis.load_predictions` grades the `preStart` copy when the latest
   copy is late and `preStart` beat the start ESPN recorded. The rule is
   unchanged: only a price published before the match began is graded.
3. `groupings.results_index` adds `history-tennis/` results by match id for
   any match with no grade (`tennis_history_results`). A bet settles on the
   result, so a staked leg of a group published hours before the start
   settles even when the model's own copy was refused. A grade, when there is
   one, still decides (voids included); a walkover is void; an id whose two
   players are not the leg's pair (ESPN reuses ids) stays pending.

Tests: `tests/test_tennis_pre_start_copy.py` (9). On the archive the fallback
settles exactly one archived group leg: Semenistaja, won.

## Not done

The 63 rows lost before this fix are not regraded: their earlier copies exist
only in git history, and recovering them means rewriting bot-written grades
from old commits. A one-off tool that reads `predictions-tennis/` from the
commit before each re-stamp would do it; that is a regrade of the published
record and is Douglas's call.
