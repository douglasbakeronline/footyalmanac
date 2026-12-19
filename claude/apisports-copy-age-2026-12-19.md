# API-Sports misses say how old their copy is (19 Dec 2026)

Build session, 19 Dec 2026, 00:34 London. Log only; no price, rule or page change.

## What the log showed

The 18 Dec builds from 20:28 UTC to 22:57 UTC all printed
`apiSports: matched 9, legs 15, calls 0, skipped 12, carried 12`: the day's
`AS_DAY` (85 calls a product a UK day) was spent, so every API-Sports call was
skipped and served the last copy on disk. The same builds' "apiSports noGame:"
line named four Card-reachable rugby games 16 to 19 hours out, Northampton
Saints v Exeter Chiefs (89%), La Rochelle v Castres Olympique (88%), Racing 92 v
Vannes (84%), Bayonne v Perpignan (78%), as "game listed, no price yet (no
bookmaker lists it yet)". That reading came from copies read hours earlier, and
nothing on the line said so: it looked like a fresh answer.

The day's calls, build by build (UTC): 00:26 17, 01:28 4, 04:41 17, 07:05 4,
11:05 21, 12:51 3, 14:20 3, 16:05 21, 20:28 5, then none. Matched legs: 0 of 18
until 07:05, 11 of 18 from 11:05. The first build of 19 Dec (00:22 UTC, fresh
allowance, 24 calls) read the same four games again and API-Sports still listed
no bookmaker for them 15 to 17 hours out, so on this day the spent allowance
cost nothing: the answer was the same. ESPN priced 0 of 24 NBA legs on that
build too; both feeds list prices close to the start.

## What changed

- `groupings._as_copy_age`: a noOdds miss whose odds copy this build did not
  fetch (served from the cache inside its TTL, or kept because the allowance
  was spent) carries `readAt` (the copy's write time) and `spent`. The line
  reads "(no bookmaker lists it yet), copy read 18 16:05 UTC, allowance
  spent". A copy fetched this build adds nothing, so the line is unchanged
  when the answer is fresh.
- `price_source_line` prints API-Sports' calls today per product against
  `AS_DAY` ("used basketball 40/rugby 85 of 85"), so `skipped` says which
  allowance ran out.

## Considered and not built

Rationing the allowance (holding the last calls for games inside `AS_FAR_H`):
on 18 Dec every leg left unread after 20:28 was 16h+ out and read on the next
day's fresh allowance, so no leg would have been priced sooner. Rule 10: not
built without a day it would have changed. If the new "used" figure shows a
product spent while a game inside 12h is unpriced, that is the case for it.

Files: `groupings.py`, `tests/test_apisports_miss.py` (`CopyAge`).
