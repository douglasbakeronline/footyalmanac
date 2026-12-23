# When to take the Card's prices, re-read (23 Dec 2026)

Oscar, HQ planner task "When to take the Card's prices". Note only: no change to
`notify.py`, `SLOTS`, the build times or the page. Earlier reads:
`price-by-first-hour-2026-11-10.md`, `price-timing-hour-sport-2026-11-18.md`,
`place-late-faded-2026-11-12.md`, `place-habit-by-sport-2026-11-29.md`.
`tools/price_timing.py` on the pool today; the live record only located the gap,
nothing was fitted (Rule 1). No model or rule changes, so Rule 3's log-loss gate
does not apply; the test is the pre-registered price-timing read (50+ legs,
day-resampled p <= 0.10).

## Numbers (pool, 693 Card-rule or wider-rule legs with a first and last real price)

- All legs: mean move first to last +0.7% (p(no drift) 0.011); 275 drifted, 312 shortened, 77 unchanged.
- Settled, all sports: 656 legs, 452 won, -6.08% at the first price, -5.50% at the last; late gain +0.57 points, p 0.102, "no clear read".
- By sport (settled): **NBA 223 legs, late gain +2.34 points, p 0.003, take the price late**; **football 382 legs, -0.35 points, p 0.90**, so football gains nothing from waiting.
- NBA mean move by first-priced hour (UTC): 00 +3.54% (89 legs), 04 +2.41% (29), 01 +1.65% (11); 22 and 23 -2.3% and -2.1% (25 legs); evening-priced legs do not drift. Football: 00 +0.09% (180), 01 +0.89% (93), 19 +0.14% (40).
- By lead of first price on the start: 48-72h +2.24% (86), 6-24h +0.99% (126), 24-48h +0.15% (131), 72h+ +0.29% (330), under 6h +0.36% (20).

## Read

The 18 Nov read (NBA 43 legs, under the bar) has matured: NBA legs first priced
overnight lengthen by 2.4 to 3.5% before the start and the settled late gain is
now over the read bar on its own (223 legs, p 0.003). Football does not drift
in any large bucket and its settled late gain is slightly negative. So the
signal is one sport, which is what `placeHabit` already says by sport
(`bySport`, 29 Nov); the page needs no change.

A push or build-time move would not capture it: the NBA drift is from the
00:10 / 05:15 builds' first price to a last price some hours before the start,
and the Card group is built and frozen from those same overnight prices; a
later push shows the same group, and the group can only change if a pick
fails the rule or the price moves 10% (`CARD_DRIFT`). Publishing earlier would
make NBA legs worse, and later would move only the reader's place time, which
the habit text already covers. Football, the bulk of legs, would not change.
Moving `SLOTS` on a one-sport read from a pool whose NBA legs are mostly one
00 UTC bucket (multiple-look cut, hour x sport) is not supported.

## Not changed

`notify.py`, `SLOTS`, build times, `placeHabit`. Revisit if football's settled
late gain reaches p <= 0.10 either way on 500+ legs, or if the NBA late gain
fades as it did on 12 Nov.
