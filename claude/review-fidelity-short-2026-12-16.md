# The review's Fidelity block names the last week only (16 Dec 2026)

Build session, 16 Dec 2026, 20:34 London. A second follow-up to
`claude/review-body-limit-2026-12-16.md`.

## What was seen

The 16 Dec 19:30 UTC Card review (#807) posted whole at 63,832 characters,
168 under `BODY_MAX` (64,000), after the withdrawn line was shortened that
afternoon. The next long part is the Fidelity block under the archive
table: "Why the replay did not rebuild ..." names every group the page and
the replay's live row disagree on from rule 14's first day (19 Nov). On #807
that was 42 lines, 10,559 characters, and it grows by about two lines (about
500 characters) a settled day. Without a change the review would have
started dropping its last sections (Briefing pushes, Football markets) from
17 Dec.

## What changed

`card_review_post.fidelity_why` names in full only the groups of the last
`FIDELITY_FULL_DAYS` (7) settled days of the span. Earlier groups are still
read and counted in the opening tally (refused at the price, every pick
clear, held, moved, not in the pool), and a closing line gives their count:
"- earlier, MM-DD to MM-DD: n page group(s) and m replay-only group(s)
differ, counted above, not named". The Fidelity line above it (groups on
each side, days on one side only) is untouched.

Read on #807: 33 of the 42 lines fall before 9 Dec, 8,197 characters,
so the 16 Dec body would stand near 55,800, about 8,000 under the limit.
`fit_body` still guards the limit.

Tests: `tests/test_review_fidelity_why.py` `TestOlderDaysCounted`.

## What it is not

No number changed and nothing about the Card or its rule (`CARD_RULE` 14).
An older group's reading is one run of `card_review_post.fidelity_why` with
`full_days` raised, on the same `card-replay.json`.
