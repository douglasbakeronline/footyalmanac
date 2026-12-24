# Row marks: the ones the record backs, and no others (24 Dec 2026)

Douglas, 24 Dec 2026, shown a review of every flag and icon ever put on a
fixture row (24,495 settled picks on the results ledger, 22 Sep to 23 Dec):
"carry out all of those changes, please. Push live."

## What the review found (won-lost since each mark's launch)

| Mark | Record | Read |
|---|---|---|
| ⭐ | 470-32; unstarred list picks 138-28 | works, mostly college basketball |
| College Banker / Solid / Leave out | 367-12 / 52-1 / 83-65 | work |
| Bookies 10+ (60%+ picks) | 259-213 | the best warning |
| Bookies 5 to 10, list and reserve, from 30 Nov | 88-50 | unmarked until now |
| Starred picks in the 5 to 10 gap | 30-8; other priced stars 400-18 | the star should give way |
| Opposition 9.0+ (football, 60%+, from 6 Nov) | 322-65 | works |
| Opposition under 5.0, same picks | 147-115 | works only beside a Bookies gap (below) |
| Context Avoid / Doubt / Banker (list) | 25-6 / 80-23 / 110-11 | no signal |
| College Caution | 203-45 | as rated; met its own removal test |
| Behind .500 / Away (cfb) / Neutral (ncaab, from 29 Nov) | 117-27 / 22-3 / 33-6 | as rated or better |
| League caution mark | 74-72 | as same-rated picks |
| Celtic's Law at 55%+ | 789-411 | as same-rated unflagged picks |
| Tennis Under 80 | 56-27 | repeats the rating |
| Value tag | never set on an archived row | dead |

## What changed

- `BOOK_GAP` 0.10 to 0.05 (`index.html`, `mailer.py`, `GAP_WARN` in
  `tools/market_gap.py`): the Bookies chip and the ⭐ on the page and in the
  email. Upset watch is now a filter for the same line.
- `BOOK_DOUBT` 0.10 (`bookDoubted`, `GAP_DOUBT`) keeps the line under the row
  ("Bookies doubt it"), the day's order, the slip checker and the `nobookies`
  replay where they were.
- `oppMark` (`OPP_MARK`): football picks at 60%+. Green at an average 9.0 or
  longer. Amber under 5.0 only when the pick also carries the Bookies mark:
  over the season those went 174-154, while under 5.0 with no gap went 36-22,
  as rated, so the price alone is not a warning. The long opposition price in
  the h/d/a line turns from red to green.
- Off the row, page and email: Avoid, Doubt and Banker from the context check
  (chip, line under the row, place at the foot of the day, effect on the ⭐),
  college Caution, Behind .500, Away, Neutral, Under 80, the league caution
  mark, the value tag, Celtic's Law's label and amber rail.
- `tools/star_record.py` grades each day's star by the line of its day
  (`gap_on`) and tallies the opposition mark from 24 Dec (`opp_tally`), both in
  the nightly review.

## What did not change

- No model, rating, list or reserve membership, Card rule or record.
- The context check still runs and its read is in the open row. A site-built
  slip still leaves out an Avoid (`off_slips`); that is a slip rule, and its
  own 30-pick read is due (24 of 30 won). Douglas's call.
- Celtic's Law still drops a tier and keeps a pick off the list; its reason is
  in the open row (now on Both to score and How it went too).
- The ⭐ still leaves out college away, neutral and behind .500 picks, college
  Caution and tennis under 80. Its record was made with those checks.
- Hot, tie legs, Edge, Too short and Model NN stay.

## Watch

The 5-point line and the opposition bands were chosen by looking back. Read
the nightly review's opposition line and Bookies row on days from 24 Dec.

## Roll back

`git revert` the merge.
