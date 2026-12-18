# The Card's chosen legs against the price as well as the model (18 Dec 2026)

Build session, 18 Dec 00:34 London. The nightly review's row 20, "The builder's
choice" (`card_review_post.builder_tally`, `claude/card-builder-choice-2026-12-08.md`),
set the Card's chosen legs against a same-day random draw from the other legs
the live rule admitted, measured against the model only. A leg the model
over-rates lands under the model whoever chooses it, so that read could not
tell a model fault from a choosing fault. Each side now also carries the first
price's implied chance (`price`, `zPrice`: the sum of 1/odds, the bookmaker's
margin left in, so it flatters the price slightly), and the row prints it.

## The read, results ledger from 29 Oct (the window that set the line)

| | legs | landed | model | price's chance | z v model | z v price |
|---|---|---|---|---|---|---|
| chosen by the Card | 69 | 40 | 51.7 | 49.6 | -3.28 | -2.59 |
| the rule's other admitted legs | 212 | 147 | 148.2 | 143.1 | -0.18 | +0.58 |

From 8 Dec (the forward line): chosen 13, 7 landed v 9.8 model and 9.3 price;
others 44, 29 v 31.3 and 29.6. Same-day random draws as bad: 0.08 on the
window, 0.18 forward (the line is due at 100 chosen legs, p 0.10).

## What the chosen legs are not

Split by every field the ledger holds, chosen legs fall short of the model
inside every cut while the rule's other legs land on it:

- by sport: football 16 of 29 v 20.9 (others 88 of 125 v 85.7); NBA 20 of 33 v 25.0 (others 51 of 76 v 54.2)
- by price: under 1.30 10 of 16 v 13.1 (others 34 of 39 v 31.5); 1.30-1.60 30 of 49 v 35.8 (others 68 of 94 v 66.2)
- by the model's number: 70-80% 24 of 39 v 29.2 (others 48 of 63 v 47.3); 80%+ 9 of 13 v 11.0 (others 24 of 27 v 22.5)
- the model's lead over the implied price: mean 3.0 points chosen v 2.4 others, and the chosen fall short in every lead band, so it is not the winner's curse on the value demand
- price move from first to last: chosen drift 0.2 points, others shorten 0.4; at the last price chosen land 13.7 points under it, others 1.5 over
- first priced a median 73h before the start v 58h

So no builder variant built on sport, price band, confidence or the model's
lead would remove it: the legs the Card picks look like the legs it leaves.
Either it is chance (a same-day draw does as badly 8% of the time on the
window; the line was set on that window, so it cannot confirm itself) or it
sits in something the ledger does not hold, most likely the moment of choosing
(the page builds a group from the first build that clears it and holds it, the
replay groups the same legs another way 14 times out of 18 in the Fidelity
block). `card_hold_replay.py` is the tool for that: held v day +0.28 units a
day, p(worse) 0.30 (9 Dec).

## What changed and what did not

- `tools/card_review_post.py`: `builder_tally`'s tallies carry `price` and `zPrice`; the row says "and the price's N (z ...)" on each side. The trigger is unchanged (under the model, 100 chosen legs, p 0.10).
- Tests: `tests/test_review_builder.py` (the price sum, its z, the row's words, a read without a price unchanged).
- No Card rule, no constant, no model change. `CARD_RULE` stays 14.

Next: when row 20 comes due, read `zPrice` first. Under the price as well as
the model, pre-register a hold variant (rebuild the group at each build until a
fixed hour) rather than a leg-choice variant; under the model only, the
shortfall is the model's and belongs to the learning loop.
