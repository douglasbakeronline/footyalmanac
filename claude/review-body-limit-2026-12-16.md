# The nightly Card review outgrew GitHub's issue limit (16 Dec 2026)

Build session, 16 Dec 2026, 12:34 London.

## What was seen

No "Card review 2026-12-16" issue existed at 12:34 London, though
card-review.yml had run green six times that day (09:05 to 11:48 UTC). Each
run printed the review in its "Post the review" step and posted nothing.

GitHub refuses an issue body over 65,536 characters (HTTP 422). The run
49789459970 body was 65,568 characters. The 15 Dec issue (#794) had been
65,516 when last refreshed at 23:51 UTC, 20 characters under the line, so
the review had been growing into the limit for days (the withdrawn-group
list in "The live Card" and the variant tables are the long parts).

`tools/card_review_post.gh` returned None on any refused call and printed
nothing, so the job stayed green while the issue Douglas and the sessions
read every morning was missing, and #794 stayed open as if it were today's.

## What changed

- `fit_body` cuts a body over `BODY_MAX` (64,000, room for the refreshed
  line) by dropping whole sections from the end, then adds "Cut to fit the
  issue": the full length, the sections left out and a link to the run's log,
  where the step prints the whole review (`print(full)`, as before).
  Today that drops the tail (the briefing pushes, then football markets) only
  as far as needed.
- A refused write (`gh api -X ...`) prints a `::warning::` with GitHub's
  answer, and a review POST that fails ends the step with `::error::` and
  exit 1, so a missing review shows as a red run.
- Five tests in `tests/test_card_review_post.py` (`FitBody`).

## What it is not

No section was shortened and no number changed. Nothing about the Card, its
rule (`CARD_RULE` 14) or the replays. The next review run after the merge
posts the day's issue and closes #794.

## Worth doing next

The live Card section's withdrawn list (16 groups, every pick and reason) is
the fastest-growing part; folding it into a count with the last few named
would keep the tail sections in the issue.
