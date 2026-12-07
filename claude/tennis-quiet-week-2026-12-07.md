# The tennis board in a quiet week (7 Dec 2026)

Build session, 7 Dec 2026 09:17 London. No Card rule changed: `CARD_RULE`
stays 14.

## What the build log showed

Every build since 6 Dec 16:06 UTC printed, on the 07:53 UTC run of 7 Dec:

- `atp/atp: 0 matches`, `wta/wta: 67 matches`, then `atp: 0 fetched`,
  `wta: 0 fetched`: ESPN answered every day without an error and listed no
  match still to start. The tours' season is over (the next events start
  in the last days of December).
- `today's tennis fetch returned 0 matches — keeping yesterday's 1 instead`:
  deploy.yml's guard restored the board from 6 Dec 16:06 (one match, already
  played).
- `::warning::coverage gap: tennis: board last rebuilt 06 Dec 16:06 UTC`
  from `daylist.coverage`, on every build, because the published file was
  the kept one.

The guard was written for a day ESPN blocks the request (an empty board
must not replace a working one). It could not tell that from a clean answer
with nothing ahead, so through the off-season it would have published a
stale board and a false gap warning on every build until late December.

## What changed

- `build_tennis.py` writes `fetchOk` in `tennis-data.js`: true when every
  tour's window was fetched with no error line (the same test `fetch_ok`
  already uses before marking history days walked).
- `build_tennis.keep_previous(new, old)` keeps the last board only when this
  build priced nothing, the last board had matches, and `fetchOk` is not
  true. A file written before `fetchOk` existed counts as not clean.
  `read_board(path)` reads a tennis-data.js file.
- deploy.yml's guard calls them, and prints "today's tennis feed answered
  with no matches ahead (a quiet week): publishing the empty board" when it
  publishes an empty board on purpose.

The page's Tennis tab already has an empty state ("No upcoming tennis
fixtures found for ..."), checked at 1280 and 400 wide on a fast build with
an empty board. The Daily List, Scale, the Card and the groupings read an
empty match list as no tennis.

## What to watch

The next scheduled build should print the quiet-week line, and the
`coverage gap: tennis` warning should stop. A build whose tennis fetch
errors still keeps the last board, as before.

## Files

`build_tennis.py`, `.github/workflows/deploy.yml`,
`tests/test_tennis_quiet_week.py` (new, 10 tests), `CLAUDE.md`,
`RELEASES.md`.

## Roll back

`git revert` the merge.
