# The gated variants as the page holds the Card (9 Dec 2026, evening)

## Why

`claude/card-hold-replay-2026-12-09.md` built the live rule the way the page
builds it (`held`: at each moment a leg's first real price lands, from the
legs known then, each group held once made) and found it a little ahead of
the replay's whole-day build (`day`): +0.28 units a day, p(worse) 0.30. Every
variant on the nightly decisions table is paired against the `day` live. If
the `day` live is the unlucky one, every variant looks ahead of it partly by
hindsight of the day's legs, which the page never has. The note's next step:
read the variants held.

## What was built

- `tools/card_hold_replay.py`: `build_held` and `build_onday` take a variant
  and build through `card_replay.build` itself at each moment (the room left
  beside held groups, `_cap`), so payout, leg-rule and builder variants are
  held exactly as the replay builds them. The live read is unchanged (31
  groups, 11 won v 11.95, as this morning). `holdable` leaves out two-day
  variants (`rule12`, `rule13`, `span2`) and fillers; `variants_held` pairs
  each gated variant (`GATED`) held against live held, beside the same
  pairing on the day read. `--variants [a,b]` prints it.
- `tools/card_review_post.py`: `held_reports` runs it in-process (the
  workflow is unchanged) and `held_section` prints a table under the
  real-price window, naming variants ahead both ways and those ahead on the
  day read only. Advisory; the decisions table's gate is unchanged.

Held reads the first price only: a leg's last price is not known when the
page builds with it, so the gate's last-price half stays on the day read.

## First read (sandbox, pool 30 Oct to 8 Dec, first price)

| variant | held groups | won / exp | return | held v live held / day | p(worse) | day read v live / day | p(worse) |
|---|---|---|---|---|---|---|---|
| comp3 | 33 | 13 / 12.70 | +3.9% | +0.37 | 0.093 | +0.56 | 0.051 |
| pay15 | 40 | 23 / 22.79 | +2.8% | +0.32 | 0.318 | +0.77 | 0.021 |
| m7near5 | 13 | 7 / 4.73 | +38.5% | +0.76 | 0.067 | +1.00 | 0.013 |
| m7near10 | 29 | 11 / 10.89 | -4.4% | +0.13 | 0.343 | +0.69 | 0.0 |
| m7opp5 | 27 | 10 / 10.39 | -5.7% | +0.10 | 0.302 | +0.36 | 0.014 |
| m7opp9 | 8 | 4 / 3.42 | +24.1% | +0.45 | 0.289 | +0.30 | 0.281 |
| m7pickfair | 30 | 12 / 11.39 | +0.9% | +0.28 | 0.113 | +0.63 | 0.048 |
| m7pickhalf | 29 | 12 / 11.20 | +5.6% | +0.42 | 0.117 | +0.28 | 0.356 |
| modelcard | 38 | 10 / 12.89 | -15.6% | -0.17 | 0.639 | +0.10 | 0.390 |
| m7short | 18 | 7 / 7.22 | -4.6% | +0.17 | 0.355 | +0.62 | 0.029 |
| m7edge3 | 11 | 3 / 4.64 | -31.0% | -0.08 | 0.514 | +0.83 | 0.107 |
| m7cap160 | 27 | 9 / 10.51 | -14.4% | -0.13 | 0.610 | +0.40 | 0.0 |

From 10 Nov (the real-price window) the order is the same: `comp3` +0.46
(p 0.10), `m7near5` +0.69 (0.13), `m7pickfair` +0.36 (0.08), `m7pickhalf`
+0.53 (0.09) held; `pay15`, `m7near10`, `m7short`, `m7edge3`, `m7cap160`
fall away.

## What it says

1. The day read flatters most variants: ten of twelve leads shrink once
   both sides are held, most by half or more, (`m7pickhalf` and `m7opp9` grow),
   largely because the day-read live (-20.1%) is
   worse than the held live (-8.3%) on the same legs.
2. `m7cap160`'s p(worse) 0.0 and `m7near10`'s 0.0 on the day read are
   hindsight: held, both are level or behind. `pay15`, `m7opp5` and
   `m7short` drop to about p(worse) 0.30 to 0.36.
3. Still ahead both ways, and the ones to watch: `comp3`, `m7near5`, the
   builder pair (`m7pickfair`, `m7pickhalf`) and `m7opp9` (8 groups). All
   are under the 100-leg gate on the legs they differ on (18 to 48).
4. `modelcard` is behind held (-0.17 a day); its decisions-table row reads
   +0.10 on the day read.

## Not changed

`CARD_RULE` 14, every Card constant, `card_replay.py`'s variants, the
decisions table's gate and verdicts, any record or page. No rule moves on a
held read alone; a gate pass still needs the pool at both prices and both
football-data seasons.
