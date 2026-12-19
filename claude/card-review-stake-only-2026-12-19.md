# The review's candidate lines leave out stake-only variants (19 Dec 2026)

Build session, 19 Dec 2026, 12:34 London.

## What was wrong

The nightly Card review (#834, 19 Dec) named `flatstake` among the
"Candidates beating live on the archive (p(worse) <= 0.30 on 100+ legs)"
beside `comp3`, and again under "Ahead of live at both prices" in the
real-price window. `flatstake` is not a leg rule: its patch in
`tools/card_replay.py` touches `CARD_STAKE` alone, so it builds live's own
groups at one unit each. Since the Card builds the 2x alone (rule 8, kept
under rule 14) every live group is staked two units, so `flatstake` is
live at half the stake. Live loses, so half the stake loses half as much:

| read | `flatstake` v live | p(worse) | legs | return a unit |
|---|---|---|---|---|
| archive, 29 Oct to 18 Dec | +0.24 a day | 0.172 | 105 | -17.7%, the same as live |
| real-price window, first price | +0.34 a day | 0.099 | 93 | -24.2% |
| real-price window, last price | +0.39 a day | 0.107 | 72 | -27.7% |

The return a unit staked is live's to the decimal, which is the whole
read. The 30 Nov agenda had already called it moot under the 2x-only Card;
the lines kept listing it, and `lead_split` read its lead as "all from its
own groups", which a reader would take as better picks.

## What changed

`card_review_post.stake_only(v)` is true for a variant whose patch in
`card_replay.VARIANTS` touches nothing but `CARD_STAKE` (read from the
replay, so a later stake variant is caught; `flatstake` alone today). Such
a variant is left out of `candidates`, the under-the-gate watch list, the
"where each lead comes from" split and the real-price window's "ahead at
both prices", and named on one line of its own: ahead only by staking less
on live's own groups, with live's return a unit, and a stake change is
Douglas's. The archive table still prints its row.

## What this is not

No Card rule, stake or model number moves (`CARD_RULE` 14, `CARD_STAKE`
unchanged). Staking less on a losing rule is not a return; whether to stake
the Card at one unit while it sits under its floor line is Douglas's call.
