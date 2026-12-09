# The Card replayed as the page holds it (9 Dec 2026)

## Why

`tools/card_replay.py` builds each Card day once, from every leg the pool
holds for that day, as if every first price were known at the same moment.
The page does not: the first build that can make a group publishes it (often
two or three days ahead) and holds it until its first start unless a pick
fails the rule. The nightly review's Fidelity block has said so for weeks: of
the 14 page groups the replay did not rebuild on 8 Dec, 10 had every pick
clear ("the page holds a group from the build that first published it"). So
every variant has been paired against a Card built with hindsight of the
whole day's legs, not the Card the page shows. The lead-time row (an
on-its-day Card) waits for 20 settled groups first shown 48h+ ahead, which
the record will take weeks to give.

## What was built

`tools/card_hold_replay.py` (advisory, writes nothing unless `--json`) reads
the live rule three ways on the same settled pool legs, at their first real
price. A leg is known from the later of its first pool write (`firstAt`) and
its first real price (`pricedAt`); all 3,870 settled legs have both.

- `day`: the replay's own reading, the whole day at once (`card_replay.build`).
- `held`: the page's. The day is rebuilt at each moment a leg becomes known,
  from the legs known then and not started; a group, once made, is held, and
  later moments may add groups up to `CARD_MAX_GROUPS` from legs no group holds.
- `onday`: built once from the legs known by 07:00 UK on its day, and held.

At the first price a held pick never fails the rule, so `held` has no
withdrawals; the page withdrew 7 groups from 26 Nov to 7 Dec when a pick's
later price left the rule. `held` is closer to the page than `day`, not equal.

## First read (sandbox, pool to 8 Dec)

| window | read | days | groups | won | expected | return at the page's stakes | legs |
|---|---|---|---|---|---|---|---|
| 30 Oct to 8 Dec | day | 20 | 27 | 9 | 11.29 | -20.1% | 58/81 |
| | held | 20 | 31 | 11 | 11.97 | -8.3% | 64/93 |
| | onday | 19 | 26 | 9 | 10.75 | -14.0% | 55/78 |
| rule 14 (18 Nov to 8 Dec) | day | 14 | 21 | 6 | 8.90 | -33.0% | 44/63 |
| | held | 14 | 25 | 8 | 9.59 | -15.4% | 50/75 |
| | onday | 14 | 21 | 6 | 8.70 | -29.3% | 43/63 |

Paired by day:

- held v day: +0.28 units a day, p(worse) 0.30, differs on 9 of 20 days (60
  legs); rule 14 window +0.44, p(worse) 0.29, 8 of 14 days.
- onday v held: -0.11 units a day, p(worse) 0.58, 9 of 20 days (42 legs);
  rule 14 window -0.33, p(worse) 0.72.

Held groups by hours from making to first start (whole pool): under 12h 0 of
5 v 1.98 expected; 12-24h 5 of 11 v 4.12 (+21.6%); 24-48h 3 of 7 v 2.58
(+10.9%); 48h+ 3 of 8 v 3.28 (-9.0%).

Fidelity, rule 14's published groups from 19 Nov (28, withdrawn ones
included) found with the same picks: `day` 4, `held` 7, `onday` 4.

## What it says

1. The hindsight replay does not flatter the live rule: on the same legs the
   page's way of building did a little better than the whole-day build, not
   worse. The live Card's own shortfall (rule 14 2 of 18 v 7.42) is not the
   hold.
2. An on-its-day Card is not ahead of the held one on the pool (p(worse)
   0.58, 0.72 on rule 14's days). Nothing here supports pre-registering it
   now; the decisions table's lead-time row stays the forward test.
3. Every bucket is a handful of groups; the under-12h 0 of 5 is noise until
   it is not.
4. `held` rebuilds 7 of the page's 28 groups v 4 for the day read. The rest
   is the price each build read (the page re-prices every build; `held` reads
   the first real price only) and withdrawals.

## Not changed

`CARD_RULE` 14, `card_replay.py`, the nightly review, any record or page.
A natural next step, if the review should pair variants against the held
Card: run every variant through `build_held` beside `build` (cheap: 3 s for
the pool) and add a `held` column to the review's archive table.
