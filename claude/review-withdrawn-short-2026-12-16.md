# The review's withdrawn-group line shortened (16 Dec 2026)

Build session, 16 Dec 2026, 16:34 London. The follow-up named in
`claude/review-body-limit-2026-12-16.md`.

## What was seen

The 16 Dec Card review (#807) was posted at 62,861 characters only by
cutting its last two sections (Football markets, Briefing pushes): the full
body ran to 65,569. The longest single line was "Withdrawn after
publication" in The live Card: 4,768 characters, 16 groups over 14 days,
each with its shown and withdrawn times, builds, price and the reason the
page gave (the context check's reasons run to a sentence or two each).

## What changed

`card_review_post.withdrawn_lines` names in full only groups from the
span's last `WITHDRAWN_FULL_DAYS` (3) days. Earlier groups follow as
"earlier, in short: MM-DD (pick result, ...): group result". Every group is
still counted in the line's total, the won / lost / not settled tally and
the return at the page's stakes; the decisions table's hold-band row
(`withdrawn_tally`) is untouched.

Read on #807's line: the group list falls from 4,341 to about 1,760
characters (4 groups in full, 10 in short), about 2,600 saved, which puts
the 16 Dec body near 62,970, under `BODY_MAX` (64,000) with both cut
sections back. `fit_body` still guards the limit as the review grows.

Test: `tests/test_review_live_days.py` `test_older_groups_in_short`.

## What it is not

No number changed and nothing about the Card or its rule (`CARD_RULE` 14).
A withdrawn group's full reason for an older day is still in the
publication log (`publog.py --day`) and the page's re-check log.
