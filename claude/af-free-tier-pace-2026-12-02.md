# API-Football's free tier paced, not given up on (2 Dec 2026)

## What happened

With the Pro plan lapsed (30 Nov 2026, `claude/af-plan-lapse-2026-12-01.md`)
the key runs on the free tier: 100 calls a UTC day and 10 a minute. The first
build of 2 Dec UTC (the 00:50 push build) spent them like this:

| script | calls | note |
|---|---|---|
| nametest.py | 23 | 82 left |
| build.py | 50 | day odds sweeps, timings, Czech results |
| score.py | 20 | |
| groupings.py | 128 counted | 25 one-fixture price calls "gave up after retries", 00:54:52 to 01:07:03 UTC, then "allowance used up" |

`groupings.py` asks one fixture at a time for the legs the day sweeps missed,
Card-reachable legs first (`call_order`). Paced at 0.25 s (the Pro plan's five
a second) it met the minute limit, and each refusal was retried after 2, 4, 6,
8 and 10 seconds: 42 seconds of retries, still inside the same minute's
refusals, then given up. Twelve minutes of build for 25 Card-first legs, none
priced, and the refusals counted against the day as well.

## What changed

- `sources.af_minute_pace(limit)`: one call every 60/limit + `AF_SLOW_MARGIN`
  (0.5) seconds for a minute limit under `AF_SLOW_MINUTE` (60); 0 for the Pro
  plan's limit or none.
- `_af_get_once` reads the reply's `x-ratelimit-limit` (the minute limit) and
  slows the rest of the run from the first answer (`_AF_SLOW`), with one line
  in the log: `API-Football allows 10 calls a minute: one call every 6.5s for
  the rest of this run`.
- A rate-limit refusal is retried after 2 s once (a Pro burst clears at once);
  a second in a row is the minute limit: the run slows to `AF_FREE_MINUTE` (10)
  a minute and waits `AF_MINUTE_WAIT` (61 s) before the retry, in case no
  header said so.
- Header values are read only when they are strings of digits.

On the Pro plan nothing changes: its minute limit is above 60, and its pacing
never meets two refusals in a row.

## What it costs and buys

At 6.5 s a call, the 70 or so calls left when `groupings.py` starts take about
eight minutes, against twelve minutes spent for nothing on 2 Dec. They go to
Card-reachable football legs first. It does not restore the Pro plan's 7,500:
renewal at dashboard.api-football.com is still the lever for the 70 core
leagues The Odds API does not carry.

## What the first CI build should print

On the first build of a UTC day while the plan is lapsed: the pace line once a
script, no "gave up on /odds?fixture=" lines from `groupings.py`, and a
higher "N of 527 legs priced" than the 128 of 2 Dec 00:50 if the calls land.
If "gave up" lines still appear, the refusals count across the minute in a
way this does not model; read the error text the log now shows nowhere, and
add it.

## Tests

`tests/test_af_allowance.py`: the minute limit waits the minute out once and
slows the run; a single burst keeps the Pro pace; the header sets the pace
before any refusal; `af_minute_pace` on Pro, none and 10.
