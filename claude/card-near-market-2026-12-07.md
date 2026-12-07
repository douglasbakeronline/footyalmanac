# A ceiling on the model's lead over the bookmakers, pre-registered (7 Dec 2026)

Build session, 7 Dec 2026 00:34 London. No Card rule changed: `CARD_RULE`
stays 14 and the new constant is inert live.

## Why

Rule 14's value demand (`CARD_MODEL_EDGE` 0.0) asks the model to sit at or
above the bookmakers' fair chance and sets no top. So a pick the model rates
15 points over the price reaches the Card on the same terms as one it rates
2 points over. The site's own record says those are different picks:

- 60%+ football picks by model minus bookmakers, 11 Sep to 29 Nov
  (claude/model-above-market-2026-11-30.md): 0 to +5 landed 75.0% of 192
  (+3.2% at the best price, the only positive band); +5 to +10 66.5% v the
  model's 70.3% (194, -2.9%); +10 to +15 60.0% v 68.8% (85, -2.9%).
- The Bookies mark (model 10+ above, every sport), 6 Dec review: 495 picks
  landed 54.9% v the model's 73.0% and the bookmakers' 55.2% (z -9.0).
- The live Card under rule 14: 2 of 16 settled groups won v 6.58 expected
  (z -2.34); its legs landed 28 of 48 against about 74% quoted.

A pick the model rates well above the price lands at the price's rate. On a
Card leg that costs twice: the group's stated chance is the model's, and the
leg is no better than the price says.

## What was built

- `groupings.CARD_MODEL_ABOVE_MAX` (None live). When set, `model_fault`
  refuses a leg whose model number is more than that above the bookmakers'
  fair chance ("is more than 5 points above the bookmakers'"). A leg with no
  fair chance is not read.
- Two variants, registered before any group replay was read:
  `m7near5` (0.05, the Edge flag's `MULT_ABOVE_BOOK` line) and `m7near10`
  (0.10, the Bookies mark's line), in `tools/card_replay.VARIANTS` (the pool)
  and `tools/card_legs_history.py` `cardM7` (football-data seasons, run by
  `card-legs-history.yml` on this pull request and by `tune.yml` on Mondays).
- A row each in the nightly review's decisions table
  (`card_review_post.decisions_section`, row 19), with the whole gate as for
  `pay15`: ahead of live on the pool at the first and the last pre-start
  price, 100+ legs and p(worse) 0.30 or under at each, and ahead on both
  football-data seasons. A pass goes to Douglas (rule 14 was his call).

## First read (the sandbox's pool, after registration)

Run locally on the archive as committed at 7 Dec 00:30 UTC; the nightly
review's numbers will differ a little (its live row read 24 groups on 6 Dec,
this run 28).

| | first price | last pre-start price |
|---|---|---|
| live | 28 groups, 12 won v 11.5 expected, +7% | 23 groups, 11 won, +25% |
| `m7near5` | 11 groups, 6 won, +39%; v live +0.20 a day, p(worse) 0.36, 33 legs | 9 groups, 5 won, +31%; v live -0.33 a day, p(worse) 0.69, 27 legs |
| `m7near10` | 25 groups, 13 won, +28%; v live +0.44 a day, p(worse) 0.13, 75 legs | 19 groups, 8 won, +7%; v live -0.50 a day, p(worse) 0.84, 57 legs |

Ahead at the first price, behind at the last: by the agenda's reading that is
not ahead. Both are well under 100 legs. Nothing to act on; the gate decides.
`m7near5` builds about half live's groups, so even a pass costs volume.

Football-data seasons (this pull request's `card-legs-history.yml` run):

| season | live | `m7near5` | `m7near10` |
|---|---|---|---|
| 2025-26 | 49 groups, 23 won v 20.1, +15.6% | 23 groups, 12 won v 8.2, +27.3%; v live -0.06 a day, p(worse) 0.56, 69 legs | 44 groups, 20 won v 18.0, +7.5%; v live -0.20 a day, p(worse) 0.85, 132 legs |
| 2026-27 | 6 groups, 3 won, +23.8% | 3 groups, 0 won; -1.48 a day, 9 legs | 5 groups, 2 won, -5.4%; -0.57 a day, 15 legs |

A higher return per group for `m7near5` on 2025-26, but fewer groups, so
fewer units won: behind live per day on both seasons. The single-leg finding
(picks well above the price land at the price's rate) does not carry into
the group: the live 2x already takes the strongest picks first, and the
extra legs a wider lead admits still win more units than they lose here.

## What would change this

The row turns **due** on the gate above. On the evidence at registration
neither is close: behind on both football-data seasons, and on the pool
behind at the last pre-start price. Expect both to stay waiting.

## Files

`groupings.py`, `tools/card_replay.py`, `tools/card_legs_history.py`,
`tools/card_review_post.py`, `tests/test_card_near_market.py` (new),
`CLAUDE.md`, `RELEASES.md`.

## Roll back

`git revert` the merge. Nothing live reads the constant while it is None.
