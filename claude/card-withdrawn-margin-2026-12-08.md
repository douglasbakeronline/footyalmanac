# How far a withdrawn Card group missed the rule, and the hold band named (8 Dec 2026)

Build session, 8 Dec 09:17 London slot.

## Why

Rule 14 re-reads the value demand at every build's price and withdraws a
published Card group the moment one pick fails it, by any margin. The 8 Dec
review lists 7 withdrawn groups in 14 days (8 from 26 Nov), shown for between
1 and 64 builds before they went: 3 of 7 settled won v 2.95 expected. Three
of them went on a pick the build had held for days (Trabzonspor, 64 builds;
Mamelodi Sundowns, 20; TSV Hartberg's group, 12). A reader who backed one at
a briefing still holds it.

`claude/card-hold-band-row-2026-11-28.md` left the hold band open with one
condition: "a variant needs to name the band (for example, a value-demand miss
under one point) before it is read". Nothing kept the margin. The re-check log
in `groupings.json` holds the fault in words with whole-percent numbers
("the model (64%) sees no value at the bookmakers' 65%"), it is not archived,
and the publication log kept only the time a group went. So no withdrawal
could ever be put in or out of a named band.

## What changed

- `groupings.miss_of` and `recheck_card(g, L, detail)`: each failing leg is
  kept as `{pick, fault, model, fair, odds, cond, gap}`; `gap` is the value
  demand's margin in points (model less fair less `CARD_MODEL_EDGE`, negative
  on a fail). A leg off the board is `cond` "board"; the group's combined
  price or chance failing is "price" or "chance". The day's re-check log entry
  carries it as `miss`. The old two-argument call is unchanged.
- `publog.withdrawals` and `merge(reasons=)`: when a build withdraws a group,
  the publication log keeps that build's reasons on the item, `goneWhy` and
  `goneMiss` (matched on name and picks, this build's stamp only).
- `tools/card_review_post.py`: a withdrawn group with a kept margin is named
  with it ("Birmingham City missed the value demand by 0.4 point(s) (model
  64.6% v the bookmakers' 65.0%)"); `hold_band` puts it in "sub1" (every
  failure a value miss under `HOLD1_POINTS`, 1.0) or "other";
  `withdrawn_tally` adds `margined` and a `sub1` tally; the decisions table
  gains row 10b, **Hold band `hold1`**: due at `HOLD_REVIEW_AT` (10) settled
  sub-point withdrawals landing at or above the model's number, then
  Douglas's call (the pool replay reads one price a leg, so it cannot test a
  hold; these groups are the only evidence).

## Pre-registered

`hold1`: a published Card group whose only failure at a re-check is the value
demand missed by under 1 point holds as published. Read only on withdrawals
from `MARGIN_FROM` (8 Dec), the first day a margin is kept. The existing
row 10 (every withdrawal, any reason) stays beside it.

## What it cannot say

The 8 withdrawals before 8 Dec have no margin and stay out of `hold1`'s
count. A hold also keeps groups that later fail by more; `other` counts those
withdrawals so the two sit side by side. Withdrawals come at about one every
two days, so the row will take weeks.

## Files

`groupings.py`, `publog.py`, `tools/card_review_post.py`,
`tests/test_withdrawn_margin.py` (new), this note, `CLAUDE.md`, `RELEASES.md`.
`CARD_RULE` stays 14; nothing enters the record (Rule 1); nothing on the page
changes.
