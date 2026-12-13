# The prior fill's break read to its last disagreement (13 Dec 2026)

Build session, 13 Dec 2026, 12:34 London. Follows
`claude/prior-fill-break-2026-12-13.md`.

## What the first CI read said

The 11:05 UTC build (run 49101739381), the first with the break read:

- en.4 2025-26: break 2025-11-08, 168 scored pairs before it clean, 96 of
  106 from it disagree; would take football-data from it. As the morning's
  note expected.
- en.3 2025-26: refused on 86 of 342 disagreeing, no break named. The first
  disagreement in file order is 6 Nov 2025 (Reading v Stevenage), so the
  pairs before were clean: the read failed on the share.

## Why en.3 named nothing

openfootball's League One file (fetched here) scores 163 fixtures in rounds
1-14, 108 in rounds 15-23 and 85 in rounds 24-31 (the year-slipped rounds,
whose score column moves again, 49-58). The 86 disagreements fit inside
rounds 15-23 (108 scored); rounds 24-31 agree. Read to the season's end,
86 of about 184 paired pairs from 6 Nov is 47%, under the half
`PRIOR_FILL_BREAK_SHARE` asks. The wrong block is one stretch, not a
tail: League Two's file has no third format, so its share read cleanly.

## What changed

`sources._prior_break` reads the share from the break to its last
disagreement (`to`), not to the season's end. The pairs after the last
disagreement agree by construction and are counted as `tail`. Everything
else holds: at least `PRIOR_FILL_CHECK_MIN` clean pairs before the break,
at least that many in the window, half or more of them wrong. A short wrong
run inside a long right season still names nothing. With
`PRIOR_FILL_BREAK` on, football-data is taken from the break on as before;
on the tail it gives the same scores openfootball has.

The refusal line now reads "break F: B scored pairs before it clean, K of M
from it to L disagree, T after that agree; would take football-data from
it". `PRIOR_FILL_BREAK` stays False.

## What the next session does

Read the next build's PRIOR FILL en.3 and en.4 lines. If en.3 names a break
on 6 Nov 2025 ending in February 2026 or earlier with a clean tail, and en.4
still names 8 Nov, set `PRIOR_FILL_BREAK = True`.

## Tests

`tests/test_prior_fill_break.py`: three more (a wrong block then a right
tail names the break and fills when on; a short wrong block in a right tail
does not), one expectation changed (`after` counts the window).
