# API-Football's free tier: a reserve for the Card's prices, and one-fixture copies carried (2 Dec 2026)

## What the logs showed

While the Pro plan is lapsed the key has 100 calls a UTC day
(`claude/af-plan-lapse-2026-12-01.md`). The first build of 2 Dec (00:50 UTC
push build) spent them in script order:

| script | calls | what for |
|---|---|---|
| nametest.py | 23 | season pools |
| build.py | 50 | Czech results, untimed kick-offs (La Liga, Serie A, Brazil, the Premier League, the Süper Lig), then the day odds sweeps (12 calls, 90 fixtures across every league) |
| score.py | 20 | grading the API-Football leagues |
| groupings.py | about 7 | one-fixture prices, Card-reachable legs first (`call_order`) |

So the Card's own price calls came last and got least. The 07:05 build then
showed the second gap: `prices: football: matched 42, legs 303, calls 0`,
`noOdds 251`, `football Card unpriced: 10`. A one-fixture price is cached for
`ODDS_TTL` (90 minutes); past that `_odds_for` asked again, the refusal
returned nothing, and the leg went back to `noOdds`. The day sweeps
(`odds.af_odds_day`) keep their last copy in the same case; the one-fixture
route did not, so a Card leg priced in the first build of the day lost its
price for every later build.

## What changed

- `sources.AF_PRICE_RESERVE` (40): when the reply's
  `x-ratelimit-requests-limit` says the day's limit is under `AF_PRO_DAY_MIN`
  (1,000) and 40 or fewer calls are left, a script that has not claimed
  priority stops calling for the run (`_af_reserve_hit`, one line in the log;
  the usage line ends "stood down for the Card's reserve"). No spent marker is
  written, so later scripts still call. Its pools keep their last copy, as for
  a spent allowance; score.py's API-Football grading waits for a later day.
- `groupings.price_football` claims priority (`sources.af_priority`), so its
  one-fixture calls get the last 40 of the day.
- `groupings._odds_for`: when the call gets no answer and the last copy is
  under `ODDS_CARRY_MAX` (36 hours), the copy is used. It keeps its file time,
  so the leg's `pricedAt` is the copy's read time: the page marks it stale
  (`ogRead`) and `tools/price_timing.is_carried` keeps it out of the
  first-v-last read.

On the Pro plan nothing changes: its limit is 7,500, so no reserve, and a
copy is only carried when a call fails outright.

## Expected on the first build of 3 Dec UTC

nametest about 23, build.py stopping near 40 left (the odds sweeps at its end
lose a few calls; kick-offs and Czech results come first in the build),
score.py one call then "kept for the Card's prices", groupings.py up to 40
one-fixture calls at 6.5 s each (about four minutes). Later builds that day:
legs priced at 00:10 keep their price as a carried copy instead of `noOdds`.
If `football Card unpriced` is no lower on 3 Dec than the 10 of 2 Dec, read
which legs got the calls (`call_order`) before raising the reserve.

## The log line for a sweep not asked (2 Dec 2026, afternoon)

The 11:05 build of 2 Dec had the allowance spent before build.py ran, and
each day sweep still logged "nothing returned (1 calls)", though `_af_get`
made no request. `odds.af_odds_day` now says "not asked, the day's allowance
is used up" or "not asked, the last calls are kept for the Card's prices".
On 3 Dec's first build, build.py's sweeps should read "not asked ... kept for
the Card's prices" once it reaches 40 left; "nothing returned (n calls)"
there means API-Football answered empty, which is a different problem.

## Not changed

No Card rule (`CARD_RULE` 14), no model, no record, the call order and caps.
Whether the Card should refuse a leg whose price copy is old is still the open
rule question in `claude/carried-prices-2026-12-01.md`; this carries a copy the
day sweeps already carried.

## Tests

`tests/test_af_allowance.py` (reserve stops a script without priority, no spent
marker; priority uses the reserve; the Pro plan has none) and
`tests/test_groupings_odds_carry.py` (fresh copy no call; old copy carried
with its read time; past 36 hours dropped; a real answer replaces it).

## Roll back

`git revert` the merge, or set `AF_PRICE_RESERVE = -1` and
`ODDS_CARRY_MAX = 0`.
