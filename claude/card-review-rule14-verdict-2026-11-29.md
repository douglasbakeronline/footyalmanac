# The 30 Nov rule 14 read, given by the review itself (29 Nov 2026)

Build session, 29 Nov 09:17 London slot. One day before the 30 Nov review.

The decisions table's rule 14 row turns **due** on 30 Nov, but until now it
only listed the numbers: the reading rule lived in the agenda
(`card-review-agenda-2026-11-30.md`, section 1: "a variant ahead at one price
and behind at the other is not ahead"). From 30 Nov the row ends with the
verdict that rule gives (`card_review_post.rule14_verdict`):

- a variant (`rule13`, `rule12`) is ahead only when it is ahead of live at the
  first **and** the last pre-start price, p(worse) 0.30 or under at each;
- ahead: "**Verdict: ... ahead at both prices**; put the reversal to Douglas
  with these numbers, rule 14 stays until he answers" (the switch was his);
- otherwise: "Verdict: neither ... is ahead at both prices; rule 14 stays";
- with no last-price replay that night, the row says the verdict cannot be given.

Nothing decides the rule: `CARD_RULE` stays 14 either way.

## The read on 29 Nov's numbers (issue #598, whole archive from 29 Oct)

| variant | first price | last price | ahead at both |
|---|---|---|---|
| `rule13` | -0.03 a day, p(worse) 0.524, 153 legs | -0.37, 0.747, 147 legs | no |
| `rule12` | -0.26, 0.666, 93 legs | +0.18, 0.413, 87 legs | no |

On these numbers the 30 Nov verdict would be "rule 14 stays". The real-price
window from 10 Nov agrees: `rule13` behind at both prices, `rule12` -0.07
(0.533) and +0.65 (0.248), ahead at one price only. Rule 14's own record is
thin (1 of 6 won v 2.41 expected, z -1.18): the read can reject a rule that
is clearly behind, not prove one ahead.

Files: `tools/card_review_post.py`, `tests/test_review_decisions.py`.
