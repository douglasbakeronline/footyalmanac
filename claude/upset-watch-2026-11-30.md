# Upset watch, 30 Nov 2026

Douglas, 30 Nov 2026: "We want a higher rate of accurate ratings that is
better at predicting winners and also highlights potential upsets."

The model half is `claude/model-improvements-2026-11-30.md`. This is the
page's half: a filter on the Daily List that gathers the favourites most
likely to be beaten.

## The one upset signal the record supports

A pick the model rates above the bookmakers lands at the bookmakers' rate,
not the model's. `python3 tools/market_gap.py` on the results ledger, 3 Oct to
29 Nov 2026, every sport, settled picks at 60%+ with a first real price (the
bookmakers' chance taken as 1 / price / 1.05):

| model above bookmakers | picks | landed | model | bookmakers |
|---|---|---|---|---|
| under | 1,004 | 78.7% | 71.2% | 78.3% |
| 0-5 | 507 | 76.9% | 74.2% | 71.8% |
| 5-10 | 351 | 59.3% | 72.3% | 65.1% |
| 10-15 | 176 | 59.1% | 71.7% | 59.2% |
| 15+ | 198 | 51.5% | 72.7% | 49.7% |

The break is at 5 points, not 10. At the 5-point line:

| picks at | the bookmakers 5+ under the model | the rest |
|---|---|---|
| 60%+ | 725 landed 57.1% (model 72.3%) | 1,511 landed 78.1% (model 72.2%) |
| 70%+ | 381 landed 63.5% (model 79.0%) | 751 landed 85.6% (model 80.1%) |

Half of the 70%+ picks over the line are college basketball, whose November
neutral-court fault (fixed 28 Nov) sits in exactly this band. With college
basketball left out the signal is smaller and still there:

| picks at | the bookmakers 5+ under the model | the rest |
|---|---|---|
| 60%+ | 438 landed 61.0% (model 70.2%) | 1,130 landed 75.8% (model 70.2%) |
| 70%+ | 189 landed 73.0% (model 77.8%) | 474 landed 83.3% (model 78.2%) |

So the fair claim for a strong pick outside college basketball is ten points
less likely than the rest (73% v 83%), about five under the model's own
number, not the fifteen the all-sport line shows. The page quotes both.
Football alone has the same shape (5-10 above: 170 picks, 60.6% v the model's
68.8%). Everything else a hand review looks at was tested and adds nothing:
table position and form, team news, hot form, the mismatch rule
(`claude/bookies-mark-2026-11-20.md`, `claude/mismatch-rule-2026-11-11.md`).
Celtic's Law rows at 60%+ land as the rest do (69.8% v 70.8%), so the blind
flag is not an upset flag either.

## What was built

`index.html`, display only.

- **Upset watch**, an on/off button beside Prime at the end of the Daily
  List's Sport row (`FVIEWS.list.show`, `SHOW_LABEL.upset`, `upsetOk`). It
  keeps the picks, list and reserve, whose bookmakers' chance is `UPSET.gap`
  (5 points) or more under the model's number. The count on the button is the
  week's picks that qualify.
- Under the filter every row carries its **Bookies NN** chip: `bookGapChip`
  reads the 5-point line while the filter is on (`upsetOn`), with that line's
  own record on hover. Off the filter the chip is the Bookies mark as before,
  at `BOOK_GAP` (10).
- **Past days**: a past pick has no bookmakers' chance on file, so it reads
  its ledger price (`px`) at the tool's margin (`upsetFair`, `UPSET.margin`
  1.05; `pastAsPin` marks the pin `past`). The ribbon's tally and At a glance
  follow the filter, so each day behind shows how its Upset watch picks did.
  Saturday 28 Nov: 31 picks, 22 won, 9 lost.
- The **⭐ likely winner** and the Bookies mark stay on the 10-point line
  whatever the filter (`bookMarked`, which `likelyWinner` now reads).
- The explanation under "How the list works" and the filter's note say what
  it is and what its record is.

`tools/market_gap.py` prints the Upset watch line beside the Bookies mark's
(`GAP_UPSET`, `warned(gap=)`); `tests/test_upset_watch.py` holds the page's
line and margin to the tool's.

## What it is not

- Not a tip for the underdog. An Upset watch pick at 70%+ still lands about
  64 times in 100 (73 with college basketball left out); the favourite is
  still the likelier winner.
- Not a model input. No bookmaker number reaches a model, the list is not
  re-ranked and no pick is taken off (Douglas's standing decision). The
  bookmakers' number is shown beside the model's, as the Bookies mark does.
- Not a rule for any card. The Card, the slip and the Multipliers already
  refuse a leg the model rates 5+ above the market.

## Limits

- A pick needs a price or a line on file: the build's own price, football's
  market line, or ESPN's moneyline. A pick with none cannot be on Upset watch,
  which is not the same as being safe.
- Past days read a price with an assumed margin, so a past pick near the line
  can fall either side of it.
- College basketball's record in this band was made under the fault fixed on
  28 Nov and the model changed on 30 Nov. Its Upset watch picks from here on
  may land nearer their quote; the two lines above will show it.

## Checked

Headless Chrome at 1280 and 400 wide on a local build (2 football fixtures,
the committed sports data): no page errors, no sideways scroll; the button
sits after Prime on both, the phone's folded bar opens to it, rows carry the
chip, Clear filters takes it off, `#list?show=upset` opens it. The default
view was compared with the page on `main` on the same data: the same 123
rows, the same two 10-point marks, the same stars.

## Open, Douglas's calls

- Whether the ⭐ should give way at 5 points instead of 10. On the ledger the
  5-10 band lands 59% against the model's 72%. The star's rule is his (23
  Nov), so it was left.
- Whether Upset watch should be tallied forward as its own record line (the
  ribbon shows each day; nothing totals it yet).
- Whether the bookmakers' number should reach the confidence itself
  (`claude/model-improvements-2026-11-30.md`, "The bookmakers' number").

## Roll back

`git revert` the merge. Or take `"upset"` out of `FVIEWS.list.show`: the
button goes and the chip returns to the 10-point mark everywhere.
