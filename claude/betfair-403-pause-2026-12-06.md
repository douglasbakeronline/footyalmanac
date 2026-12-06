# Betfair's login refused on every build: a 403 now pauses it (6 Dec 2026)

Build session, 6 Dec 2026 (run 04:30 UTC).

## What the logs showed

Six deploy builds sampled from 4 Dec 16:22 UTC to 6 Dec 03:12 UTC all printed

    betfair: matched 0, legs 125-287, calls 0, error HTTP 403 Forbidden: <!DOCTYPE html> ...

the location block on GitHub's runners first seen on 11 Nov
(`claude/free-prices-2026-11-11.md`). So every build, seven a day or more,
sent one login with the account's username and password to an endpoint that
refuses it, and the "prices:" line reported `calls 0` though a call was made.
Betfair matched nothing in that time; no Card leg depended on it.

Separately, while SportsGameOdds was paused (#679, 5 Dec) the "sgo miss:"
line still printed its diagnostic `sample` on every build: a stale cached
NBA event, though no call had been made.

## What changed

- `free_prices.price_betfair`: a login refused with `HTTP 403` sets
  `pausedUntil` in `betfair-ledger.json` (the Actions cache, beside
  `sgo-ledger.json`) to now plus `BF_PAUSE_H` (24h); while paused no login is
  sent and the "prices:" line ends "betfair: ..., paused until <UTC>". A
  successful login clears the pause. Any other refusal (a wrong password,
  `status` FAIL) is reported as before and does not pause. A failed login now
  counts as a call.
- `free_prices.price_sgo`: no `sample` while the source is paused.
- Tests: `tests/test_free_prices.py` `BetfairBlocked` (a 403 pauses and
  prints; no login while paused, a login and a match after; a refused
  password does not pause) and one line in `SgoRateLimit`.

## What to watch

The first build after the merge: one 403, then "betfair: matched 0, legs N,
calls 1, error HTTP 403 ..., paused until <24h later>"; later builds
"calls 0, paused until ...", no error, and no "sgo miss:" line while SGO's
own pause holds. If Betfair is ever wanted, it needs a runner outside the
blocked locations (Douglas's call); the pause re-tries once a day meanwhile.

Nothing on the Card, the list, any price or any model number changes.
CARD_RULE stays 14.
