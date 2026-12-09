# Where a Card variant's lead over live comes from (9 Dec 2026, night)

## The question

The nightly review reads each replay variant against live as profit a day
(`card_replay.pair_days`, `vsLivePerDay`, p(worse) by resampling days). Live
has lost on the pool (-20.1% from 29 Oct, -29.3% from 10 Nov at the first
price). So on any day live built a group and a variant built none, the variant
scores live's loss back as a lead. That says live lost that day, not that the
variant picks better. The review already named variants that built nothing at
all ("ahead of live only by live's losses"), but not one that sits out some
days and builds on others, which is most of the gating variants.

## The change

`card_replay.lead_split(base, variant)` splits the lead into two parts that
add up to it, over the same days as `pair_days`:

- `leadAbstain`: the days live built and the variant built nothing (`abstainDays`);
- `leadBuilt`: every other day, i.e. the variant's own groups against live's.

Every variant paired with live carries the three keys in `card-replay.json`
and `card-replay-closing.json`. The nightly review prints one line under the
archive table's watch lists and one under the real-price window's "ahead of
live at both prices" (`card_review_post.lead_split_line`). No gate, verdict or
rule reads them: they are context for a reader of the decisions table.

## The read (sandbox, the pool to 9 Dec, the review's own windows)

A unit a day, lead = from days it sat out + from its own groups.

| variant | from 29 Oct, first price | from 10 Nov, first | from 10 Nov, last |
|---|---|---|---|
| `m7near5` | +1.00 = +0.90 (10 days) + 0.11 | +1.02 = +0.87 (8) + 0.15 | +1.29 = +0.55 (3) + 0.74 |
| `m7opp5` | +0.36 = +0.30 (3) + 0.06 | +0.50 = +0.38 (3) + 0.12 | behind |
| `m7opp9` | +0.30 = +0.46 (13) - 0.16 | +0.54 = +0.74 (9) - 0.20 | +0.10 = +0.96 (5) - 0.87 |
| `m7short` | +0.62 = +0.56 (7) + 0.06 | +0.74 = +0.62 (4) + 0.12 | behind |
| `m7cap160` | +0.40 = +0.30 (3) + 0.10 | +0.38 = +0.25 (2) + 0.12 | behind |
| `m7edge3` | +0.83 = -0.10 (11) + 0.93 | +1.33 = +0.17 (8) + 1.16 | +1.34 = +0.60 (5) + 0.74 |
| `comp3` | +0.56, all own groups | +0.69, all own | +0.75, all own |
| `pay15` | +0.77, all own | +0.79, all own | +0.24, all own |
| `m7pickfair` | +0.63, all own | +0.84, all own | behind |
| `m7near10` | +0.69, all own | +0.86, all own | behind |

## What it says

1. The opposition floors are leads from sitting out. `m7opp5` (p(worse)
   0.015 on the decisions table) earns +0.06 a day from its own groups and
   +0.30 from three days it built nothing; `m7opp9`'s own groups are behind
   live at every window. `m7short` and `m7cap160` are the same shape.
2. `m7near5`'s +1.00 at the first price is nine-tenths sitting out. Only at
   the last price from 10 Nov does its own-groups part reach +0.74, on 27
   legs.
3. The leads that come from choosing better legs, not from fewer groups:
   `comp3`, `pay15` (a payout, so the same days), the builder pair and
   `m7near10` at the first price, and `m7edge3`. `m7edge3` already failed
   five football-data seasons (pooled p(worse) 0.91,
   `claude/card-m7under5-seasons-2026-11-12.md`) and is behind held
   (`claude/card-hold-variants-2026-12-09.md`), so it is not a candidate.
4. None of this moves a gate. The decisions table's gate already needs the
   football-data seasons, where days are built on a full season's legs, and
   100+ legs on the days a variant differs. But a reader weighing `m7opp5`'s
   p 0.015 or `m7near5`'s +1.00 should know they say "live lost on days these
   sat out": the same thing the live record says, and no evidence for the
   condition itself.

## Not changed

`CARD_RULE` 14, every Card constant, every variant, `pair_days`,
`vsLivePerDay` and `pWorse`, the decisions table's gates and verdicts, any
record or page.
