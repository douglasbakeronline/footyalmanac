# Edge on the Daily List's filter row (19 Dec 2026)

Douglas, 19 Dec 2026, after a seven-fold lost on Spurs 107-110 Bulls and a
read of the day's strong picks at a price: "Is there an edge filter?", then
"Yes add edge filter".

## What it is

A fourth on/off button in the Daily List's Sport row, after Prime, Upset
watch and Lopsided (`FVIEWS.list.show` "edge", `edgeOk`, `edgeOn` in
`renderList`). It reads the build's Edge flag (`groupings.edge_flag`, `g.edge`),
the same flag the Football tab's Show "Edge only" has filtered on since
10 Nov: the bookmakers' favourite at 1.15 to 1.90, the opposition 5.0+, the
bookmakers 60%+, the model no more than 5 points above them.

Edge is a price rule, so:

- it is shown whatever the Confidence filter says, as Lopsided is;
- it reaches past the list and reserve. A flagged football game on neither
  (most Edge games: the model often rates them 55 to 70%) comes from the live
  board (`listCollect` `edgeDay`) and is marked **Board** on its row. The day
  head counts them ("· 3 from the board"); the ribbon's count and the glance
  follow the filter;
- the college basketball "left off" line is hidden while it is on.

The note under the bar quotes the flag's own record (`edgeRecordText`,
`score.edge_record`): at 19 Dec, 200 of 261 since 11 Sep, +4.7% at the
average price, +7.5% at the best, as singles.

## What it does not do

Display only. No card, slip, list, model or record reads it; the Edge record
is unchanged. A started board game leaves the list (the live board carries
only games to come and the day list pins list and reserve picks alone); past
days show list and reserve Edge picks only.

## Checked

Offline build with three board games given an Edge flag (outputs not
committed), 1280 and 400 wide: the button counts 3, the filter shows the
three rows marked Board under "0 clear the bar · 3 from the board", the note
reads the record, no page errors. `tests/test_edge_filter.py`;
`tests/test_lopsided.py` now allows the extra Show option.

## Roll back

`git revert` the merge.
