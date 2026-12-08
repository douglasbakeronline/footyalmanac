# The Card's builder chosen on the bookmakers' chance, pre-registered (8 Dec 2026)

The morning's read (`claude/card-builder-choice-2026-12-08.md`) found the
legs the Card put in a group landing 33 of 56 against the model's 41.9 (z
-2.78) while the 168 the rule admitted and left out landed on the model
(118 v 116.9). It named the builder as the suspect, not shown (a random
same-day draw as bad 12% of the time).

## Why the builder would do this

`groupings.best_card` searches the admitted legs for the group in the 2x band
with the highest product of the model's own chance. Of two legs at one price
it takes the one the model rates higher, which is the one where the model sits
furthest above the price. On the site's record those are the legs that land
at the price's rate rather than the model's (`claude/model-above-market-2026-11-30.md`;
the Bookies mark, z -9.3). So the search chooses, by construction, the legs
where the model's error is largest: a winner's curse. The chosen legs were a
little shorter (1.40 v 1.50) with more model lead (+6.4 v +5.2 points).

## What was built

`groupings.CARD_CHOOSE_BY` (live `"model"`, unchanged) and `choose_p`: the
chance the builder ranks and scores admitted legs by. The leg rule, the
group's quoted chance, its floor (`MIN_CHANCE`) and every leg's `p` stay the
model's; only which admitted group is chosen moves. Two variants,
pre-registered before any group replay of them:

- `m7pickfair`: the group chosen on the bookmakers' fair chance.
- `m7pickhalf`: halfway between the model and the bookmakers.

Both run on the pool (`tools/card_replay.py`), on the football-data seasons
(`tools/card_legs_history.py` `cardM7`, run by `card-legs-history.yml` on this
pull request and by `tune.yml` on Mondays) and as rows of the nightly
decisions table under the whole gate (the pool at the first and last
pre-start price, 100+ legs, p(worse) 0.30 or under at each, ahead on both
football-data seasons). A pass goes to Douglas: the model as the Card's
source of truth was his call (rule 7, 11 Nov), and choosing on the price is
the bookmakers' number deciding among the model's picks, though never
admitting one the model refuses.

## First read, the pool (sandbox, 8 Dec 2026)

| window | variant | groups | won | expected rate | return | v live a day | p(worse) | legs |
|---|---|---|---|---|---|---|---|---|
| from 11 Sep (football-data rows to 29 Oct, the pool after), first price | live | 30 | 13 | 42% | +8% | | | 90 |
| | m7pickfair | 28 | 15 | 41% | +31% | +0.54 | 0.05 | 84 |
| | m7pickhalf | 29 | 14 | 41% | +18% | +0.24 | 0.34 | 87 |
| last pre-start price | live | 24 | 11 | 42% | +19% | | | 72 |
| | m7pickfair | 22 | 9 | 42% | +4% | -0.42 | 0.91 | 66 |
| | m7pickhalf | 24 | 10 | 42% | +6% | -0.37 | 0.82 | 72 |
| from 10 Nov, first price | live | 22 | 7 | 43% | -26% | | | 66 |
| | m7pickfair | 20 | 9 | 42% | +5% | +0.89 | 0.03 | 60 |
| | m7pickhalf | 21 | 8 | 43% | -12% | +0.42 | 0.24 | 63 |

Ahead at the first price, behind at the last, under 100 legs: the same
split that kept `rule13` and the `m7near` pair waiting. Nothing to act on.
The football-data read lands with the CI run on this pull request.

## Not changed

`CARD_RULE` 14, the leg rule, the live builder, any record or page.
