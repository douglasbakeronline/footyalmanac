# `comp3` due: three picks a competition, for Douglas (19 Dec 2026)

Build session, 19 Dec 08:34 London slot. The nightly Card review of 19 Dec
(issue #834) marks row 16, "Three picks a competition (`comp3`)", **due** for
the first time (waiting on every review to 18 Dec). Its gate, pre-registered
in `card-comp3-2026-11-16.md` and put in the table on 30 Nov
(`card-comp3-row-2026-11-30.md`): the pool ahead of live at the first and the
last pre-start price, p(worse) 0.30 or under and 100+ legs at each, and no
football-data season behind. A pass with a season identical to live goes to
Douglas, since only the pool, where the NBA is, has read the change. That is
this pass. No Card rule changed; `CARD_RULE` stays 14, `COMP_MAX` stays 2.

## The gate, as the review read it

| read | v live a day | p(worse) | legs | differs |
|---|---|---|---|---|
| pool, first price | +0.30 | 0.174 | 117 | 8 days, 36 legs |
| pool, last pre-start price | +0.51 | 0.059 | 103 | 11 days, 43 legs |
| held as the page builds (first price) | +0.15 | 0.302 | | 9 days, 42 legs |
| football-data 2025-26 (fit) | +0.07 | 0.00 | | |
| football-data 2026-27 (check) | identical | | | |
| five football-data seasons (17 Dec) | ahead 1, identical 4 | | 645 | |

The lead is all from its own groups (`lead_split`: +0.30 a day on the archive, +0.34 in
the real-price window, nothing from sitting out), unlike `m7opp5` and `m7near5`, which lead mostly by building
nothing on live's losing days.

## Where the lead comes from (committed archive, this session)

Every day the two Cards differ, rebuilt with `card_replay.build` on the pool.
Each difference is an NBA night: `comp3` swaps a football, tennis or rugby leg
for a third NBA leg, or builds an all-NBA 2x where live had nothing.

First price, net units `comp3` minus live, +8.28 in all:

| day | live | `comp3` | net |
|---|---|---|---|
| 20 Nov | nothing | Cavaliers, Thunder, Suns won 2.64 | +3.28 |
| 27 Nov | Nuggets, Pistons, Werder Bremen lost | Nuggets, Pistons, 76ers won 2.40 | +4.80 |
| 1 Dec | Rockets, Knicks, Reading lost | Cavaliers, Rockets, Knicks lost | 0 |
| 2 Dec | two groups lost | one lost, Hearts, Timberwolves, Suns won 2.83 | +5.66 |
| 10 Dec | nothing | Rockets, Lakers, Timberwolves lost | -2.00 |
| 14 Dec | one won, one lost | the same won, Mavericks, Pistons, Timberwolves lost | 0 |
| 16 Dec | AEK, Celtics, Rockets won 2.29 | one lost, Knicks, Thunder, Spurs won 2.56 | -1.46 |

At the last pre-start price the same pattern on 11 days, +13.24 units: four
all-NBA 2x wins on days live built nothing (9, 15, 20, 23 Nov), three such
losses (16 and 18 Nov, 10 Dec).

## What it means

- `comp3` passes the gate as written. It is not a hindsight lead from days
  sat out: it builds more groups (39 v 35 on the archive) and wins its own.
- The lead rests on a handful of NBA nights: three or four winning all-NBA
  2x groups make it. Held as the page builds, it is +0.15 a day at p(worse)
  0.302, on the line.
- NBA Card legs on the record land 46 of 68 (68%) v 74% quoted (z -1.11),
  not a leak by the sport-off rule but no surplus either. `comp3` makes the
  Card more NBA-heavy: an all-NBA 2x is three bets on one sport's model.
- Football-data cannot test it (a league rarely gives three clear picks to
  one 2x), so the pool is the only evidence, as the row says.

## Douglas's call

Set live: `groupings.COMP_MAX = 3`, `CARD_RULE` 15 with these numbers, the
`comp3` row retired and a `comp2` variant pre-registered as the rollback. Or
keep 2 and let the row keep reading. A session can make the change in one
release on his word.
