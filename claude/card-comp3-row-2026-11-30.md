# `comp3` as a row of the decisions table (30 Nov 2026)

Build session, 30 Nov 21:17 London slot. The 30 Nov review
(`card-review-2026-11-30.md`, section 3) named `comp3` (`COMP_MAX` 3, three
picks from one competition in a Card 2x) "the one to watch": ahead of live at
both prices in the real-price window, changing only NBA-heavy nights. Its
gate lived only in `card-comp3-2026-11-16.md`; the nightly decisions table had
no row for it, so nothing would say when it was due.

## The row

`card_review_post.decisions_section`, row 16, "Three picks a competition
(`comp3`)":

- **Pool**: ahead of live at the first and the last pre-start price, p(worse)
  0.30 or under at each, 100+ legs at each (the 30 Nov agenda's reading:
  ahead at one price and behind at the other is not ahead). No last-price
  replay that night means waiting.
- **Football-data** (`cardM7Paired`, fit and check seasons): no season
  behind, at least one ahead. A season can be **identical**: football-data is
  football only, and a league rarely puts three clear picks into one 2x. An
  identical season neither beats nor refuses.
- **Who acts**: every season ahead, the next session sets `COMP_MAX = 3` with
  a `CARD_RULE` bump, as the 16 Nov note pre-registered. A pass with an
  identical season goes to Douglas, since only the pool (where the NBA is) has
  read the change.

A read of the replays, nothing fitted on the record (Rule 1). No Card rule
changed; `CARD_RULE` stays 14.

## The read tonight (committed archive, `card_replay.py --since 2026-10-29`)

| | v live a day | p(worse) | legs | differs |
|---|---|---|---|---|
| pool, first price | +0.41 | 0.14 | 60 | 3 days, 12 legs |
| pool, last pre-start price | +1.05 | 0.032 | 57 | |
| football-data 2025-26 (fit) | +0.096 | 0.00 | 147 | |
| football-data 2026-27 (check) | identical | | 18 | |

Status **waiting**: 60 legs of 100. At about 1.8 live-rule legs a day the pool
reaches 100 around the third week of December. Three differing days are
thin, however low the p(worse) (`card-replay-differs-2026-11-25.md`).

`pay15` and `m7short`, the review's other two leaders, get no row:
football-data has them behind (fit season `pay15` -0.14 a day, p(worse) 0.70;
`m7short` behind on both), so the gate has already refused them on one side.
