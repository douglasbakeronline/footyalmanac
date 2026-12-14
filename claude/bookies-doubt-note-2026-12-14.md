# Bookies doubt it: the Bookies mark said in words, and the pick moved down (14 Dec 2026)

Douglas, 14 Dec 2026, after the review of the Daily List's heavy losses at a
high rating (`claude/heavy-losses-review-2026-12-14.md`): "Ok can you mark that
somehow".

## What the review found

Of the 24 list picks at 80%+ that lost by a wide margin from 28 Sep to 13 Dec,
8 were picks the bookmakers priced well longer than their rating (Canisius
1.56, Penn 1.59, Southern Miss 1.77 and 1.28, Michigan 1.40, Utah Valley 1.40,
Columbia 1.46, Missouri State 1.27). List picks at 80%+ that the bookmakers
rated 5+ points under the model lost about one in three; where they agreed,
about one in sixteen.

## What was already there

The Bookies mark (`bookGapChip`, `BOOK_GAP` 10, `claude/bookies-mark-2026-11-20.md`)
had flagged most of those picks since 20 Nov, as a small "Bookies 64" chip in
the confidence column. The pick kept its place at the top of the day and
looked like any other strong leg. The ⭐ already left marked picks out.

## What changed (display only)

- **`bookNote`**: a list or reserve pick carrying the Bookies mark
  (`bookMarked`, the same 10-point line the ⭐ reads) gets a line under the
  row in the context check's note style: "Bookies doubt it · weak slip leg.
  The bookies price X at 1.33; a pick rated this high would be about 1.17.
  Picks the bookies doubted this much have won about as often as the bookies
  said, not as often as the rating says." Prices, not percentages (Douglas, 6 Dec).
- **`dayRows`**: such a pick sits below the day's unmarked picks and above
  the context check's doubts and avoids, strongest first among themselves.
- **The slip checker** (`legs()`): a marked leg carries the warning "the
  bookies doubt it", so it reads Wary, not Strong.

## What did not change, and why

- **No veto.** No card, slip, Daily 2x, List card, Scale group, email or model
  reads this. The 28 Nov replay (`claude/list-card-nobookies-2026-11-28.md`)
  found marked non-college picks win about as often as their price says
  (ledger, 60%+, 10+ points above: 70 of 129 won v 63.3 the bookmakers
  expected, +4.6% at the price), so leaving them out of the Daily 2x cost more
  than it saved. The note says "weak slip leg", not "Not for slips".
- **Thresholds**: the existing `BOOK_GAP` (10). Nothing fitted on this read.
- **College basketball** rated from the bookmakers' line since 10 Dec
  (`learn.py`) has no gap left, so no note. Colorado State (8 points) and
  Tatjana Maria (5) would not have been marked at 10.

## Checked

Built offline (no network to ESPN or the price feeds; outputs not committed),
viewed at 1280 and 400 wide: on the 14 Dec board, San Antonio Spurs (85,
Hill 1.33) and Lisa Pigato (83) moved to the foot of their day with the note;
Denver Broncos and Pittsburgh Steelers on 20 Dec likewise. No page errors.
`nametest.py` and the 2,234 regression tests pass.

## Roll back

`git revert` the merge. The Bookies chip itself is untouched.
