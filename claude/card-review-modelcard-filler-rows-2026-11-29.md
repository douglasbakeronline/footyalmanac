# The Model card and filler gates in the review's decisions table (29 Nov 2026)

Build session, 29 Nov 15:17 London slot, the day before the 30 Nov review.

The 30 Nov agenda (`card-review-agenda-2026-11-30.md`, section 2) lists eight
gates. The nightly issue's decisions table printed six of them: `modelcard`
and the empty-day fillers had no row, so the session that runs the review
would have had to read them off the variant table and two notes by hand.

## What changed

`card_review_post.decisions_section` has two more rows, triggers copied from
the notes behind them:

- **The Model card's rule** (`card-modelcard-2026-11-10.md`): `modelcard`
  beats live on the pool at 100+ legs, p(worse) 0.30 or under, and
  `cardModel` is not worse than `card` on both football-data seasons
  (`card-legs-history.json`). **due** only when both hold.
- **A filler again (`fillrule5`)** (`card-fillers-2026-11-10.md`): gated on
  its own legs (`gate_legs`, the days live leaves empty), p(worse) 0.30 or
  under, and `cardFillRule5` ahead of `card` on both seasons.

Both name Douglas: either is a Card rule change, and the filler went off at
his call on 11 Nov (`CARD_FILLER` False, `card-filler-off-2026-11-11.md`).
The `fillwide` drop the fillers note pre-registered is now a settled line
under the table: the owner switched the filler off before the gate was
reached, so there is nothing left to drop; `fillwide` keeps replaying.

## Where they stand (29 Nov, issue #598 and `card-legs-history.json`)

| gate | pool | football-data | status |
|---|---|---|---|
| `modelcard` | -0.18 a day, p(worse) 0.652, 57 legs | not worse in 0 of 2 (2025-26 0.956 v 1.108; 2026-27 1.536 v 1.717) | waiting |
| `fillrule5` | +0.34 a day, p(worse) 0.196, 18 filler legs | ahead in 1 of 2 (2025-26 1.169 v 1.108; 2026-27 1.682 v 1.717) | waiting |

Neither is due on 30 Nov. `fillrule5` is ahead on the pool but on 18 of the
100 legs its gate needs; at about one filler leg a day it is months away.

No rule changed. `CARD_RULE` stays 14. Files: `tools/card_review_post.py`,
`tests/test_review_decisions.py`.
