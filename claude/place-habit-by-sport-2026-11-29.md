# "Place once, late" was the NBA alone (29 Nov 2026)

Build session, 29 Nov 03:17 London slot. The Bets tab's first habit is written
from the price-timing read on every build (`price_timing.page_read`,
`placeHabit`, `claude/place-late-faded-2026-11-12.md`). On 28 Nov the pooled read
had turned to "take the price late" (p under 0.10), so the page told every
reader to place every group late. Split by sport, that read is one sport.

## The read, 29 Nov (settled Card-rule legs from 30 Oct, first v last pre-start price)

| sport | settled legs | late minus first, points a single | p(late no better) | read |
|---|---|---|---|---|
| all | 295 | +1.11 | 0.098 | take the price late |
| NBA | 117 | +3.33 | 0.024 | take the price late |
| football | 169 | -0.37 | 0.839 | no clear read |
| tennis | 5 | 0.00 | | too few legs |
| rugby | 4 | -0.25 | | too few legs |

Same day-resampled bootstrap and the same 50-leg and p 0.10 bar as the pooled
read (`read_of`, `MIN_READ`, `READ_P`). The move tables agree: NBA prices drift
+2.55% from first to last on 117 legs, football +0.11% on 185.

## What changed

- `price_timing.page_read` carries `bySport`: each sport with 50+ settled legs,
  its late gain, p and read (`by_sport_read`).
- `placeHabit` (index.html): when two or more sports have a read and the reads
  differ, the habit names each one ("Football picks any time ... NBA picks late
  ...") and says a group with a late pick in it is placed late. When the sports
  agree, or only one has 50 legs, the pooled line stands as before.

Display only. Nothing in the Card's rule, the record or `CARD_BOOK` changes.
What it is worth: an NBA leg taken at its last pre-start price paid about 3
points more a single on this sample; on a 2x with one NBA leg, about 3% of the
return. It is a read, not a fitted rule, and it is re-read on every build: the
10 Nov "late" read had gone by 12 Nov.

Checked at 1280 and 400 wide on a local build (fixtures partial, the sandbox
cannot fetch; nothing from it committed).
