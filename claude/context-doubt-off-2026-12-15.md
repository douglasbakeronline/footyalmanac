# The context check's doubt no longer Not for slips (15 Dec 2026)

## What fired

The calls tripwire pre-registered on 6 Dec (`card_review_post.CALLS_REVIEW_AT`
50, `claude/context-calls-2026-12-06.md`): when 50 settled doubts and avoids
together land at or above the model's number, the next session sets
`groupings.CARD_CONTEXT_DOUBT = False` and tells Douglas.

The Card review printed it fired on 13, 14 and 15 Dec; no session acted until
this one. The 15 Dec read (review issue #794, the context check's calls since
6 Dec):

| call | settled | landed | model | bookmakers | z v model |
|---|---|---|---|---|---|
| banker | 76 | 60 (79%) | 82% | 79% | -0.76 |
| doubt | 45 | 34 (76%) | 80% | 76% | -0.83 |
| avoid | 9 | 9 (100%) | 70% | 67% | +2.01 |

Doubts and avoids together: 54 at 80% v the model's 79%. Fired.

## What changed

`CARD_CONTEXT_DOUBT = False`, and the one switch now reaches every place a
doubt was Not for slips. Before, only the Card, the Daily 2x and the List card
read the constant; the page, the email, the Bets slip, Scale's groups and the
briefing treated a doubt as Not for slips whatever it said, although the
tripwire's comment said "the mark and the list's order go with it".

- `context_review.off_slips` (read by `slip.py`, `scale.py` via `off_keys`,
  `notify.py`): an avoid, or a doubt while `CARD_CONTEXT_DOUBT` (`doubt_off`).
- `groupings-data.js` carries `cxDoubt`; the page's `cxOff` (`cxDoubtOff`)
  and the email's `cx_off_call` read it. A file without it reads as before.
- On the page a doubt keeps its "Doubt" chip and its full read in an open row;
  it loses the "Not for slips" line under the row, its place at the foot of
  the day, and it can carry the ⭐ again if it qualifies otherwise.
- An avoid is unchanged everywhere.

## Read it with care

The tripwire was written on doubts and avoids together, and that is what
fired. Split, the doubts alone land under the model (34 of 45, 76% v 80%,
z -0.83, not significant) and the avoids carry the pooled number (9 of 9).
The action the rule names drops the doubt and keeps the avoid, which is
consistent with the split: the doubts are no worse than the model's other
picks by any measure that clears noise (bankers are under the model by the
same margin, z -0.76), and the avoids, the call still acted on, landed every
time. So neither call has yet shown it separates losers from winners.

`CARD_RULE` stays 14 (the context veto is not a replay variant). Graded
forward as before (`cardContext.rule2`); the review now reports the switch as
made. `CARD_CONTEXT_DOUBT = True` restores the doubt as Not for slips
everywhere at once.

## Beside it: the `ladder` "pass" refused

The same review printed "Full gate passed: ladder" (Douglas's 3x / 2.5x / 2x /
1.5x a day): pool +0.34 units a day, p(worse) 0.283, 119 legs at the first
real price; football-data 2025-26 +0.27 (p 0.195) and 2026-27 +0.62 (p 0.168),
Monday's rerun having turned 2025-26 from -0.21. Replayed here on the same
window (`--since 2026-10-29`, the review's own call, numbers reproduced):

- at the last pre-start price: -1.04 a day, p(worse) 0.977, 112 legs; 9 won of
  40 v 17.5 expected
- as the page holds the Card (`card_hold_replay.py --variants ladder`): -0.52
  a day, p(worse) 0.797; 56 groups, 18 won v 23.3, -18.9%
- its own return at the first price is -4.1% on 41 groups; it leads only
  because live lost more

Ahead at one price and behind at the other is not ahead (rule 14's verdict,
comp3's and pay15's rows read it that way). No rule change. The gate line in
the review now needs the variant ahead at the last pre-start price too
(`fd_gate_lines(rep_close=)`), and says a first-price pass is not yet a pass
when no last-price replay ran.
