# At a glance on every sport tab, and one set of confidence filters (24 Dec 2026)

Douglas, 24 Dec 2026: "I really like the at-a-glance visual graphic. I want that
for every sport tab ... in line with what filters are applied ... even when you
swipe back and forth between days", and "the filters are as follows. All, 70%
plus, 80% plus, 90% plus".

## The filters

- `BANDS` holds four choices, All, 70%+, 80%+, 90%+, always all four, on every
  page with a Confidence filter and on Analysis (`tests/test_shell_sync.py`
  keeps the copy equal). The 85-89%, 80-84%, 70-79%, 60-69% and Under 60% slices
  and the Daily List's 60%+ went; the list's All covers what 60%+ did (the
  reserve starts at 62%).
- The Daily List still opens on 70%+, every other page on All.
- A kept choice or an old link (`?band=85`) reads as the band holding it
  (`BAND_WAS`, `bandKey`). `FILT_V` 3 turns a stored All into "no choice" once,
  so nobody's Daily List opens below 70% unasked.
- Counts beside the choices follow the day in view on every tab (Football had
  counted the week ahead on a past day, the Daily List the whole week).

## The clock

- `tabGlance` draws the Daily List's clock (`glanceDay`, `glanceBox`) on
  Football, Tennis and every sport tab, from the games the tab shows after its
  filters. `glanceEl` finds the clock on the open page; there is no id, since
  hidden tabs keep theirs.
- A swipe reads the open page's own ribbon, keeps the filters and holds the clock
  in place on the screen. A day with nothing under the filters keeps an empty
  clock and says so, so the swipe carries on through it.
- Large dots are Daily List picks, small dots every other game. On All the scale
  runs down to 50% (30% for football, three results); with a band chosen it is
  the list's 60-100%.
- Over 60 games the dots shrink and overlap (`many`, `crowd`): a football
  Saturday runs past 500.
- A game with no start time is counted in the day's tally and said to be
  missing from the drawing, never drawn at a made-up hour (tennis with no order
  of play used to be drawn at noon on the Daily List).
- A tapped dot goes to its row, unfolding a long day first; past days' dots too.
- Live redraws are one a frame (`glanceQueue`).

## Not changed

Any pick, rating, grade or default; Scale's own glance; Bets. Horse racing has no
clock: its chances are a field's (a favourite is often 30%), so 70%+ means nothing there.
