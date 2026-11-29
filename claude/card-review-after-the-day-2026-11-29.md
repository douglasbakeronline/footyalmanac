# The decisions table after the 30 Nov review day (29 Nov 2026)

Build session, 29 Nov 21:17 London slot. The night before the 30 Nov review.

## The finding

The nightly Card review's decisions table (`card_review_post.decisions_section`)
turned the rule 14 row **due** from 30 Nov and kept it **due** on every night
after, whatever the verdict said. On 29 Nov's numbers the verdict reads "rule 14
stays", so from 1 Dec the issue would have opened its table with "1 decision(s)
due or fired: the next build session acts on each" every night, with nothing to
act on. Three lines also kept saying a read was still to come: the opposition
floor rows and the Model card row ("no Card rule change before the 30 Nov read")
and the real-price window's footer ("no Card rule changes before the 30 Nov read").

## What changed

- The rule 14 row's status follows its verdict from the review day: "reviewed,
  stays" when neither `rule13` nor `rule12` is ahead at both prices; **due**
  (to Douglas) when one is, on 30 Nov or any later night; **due** on a night
  with no last-price replay, as the verdict cannot be given and the row needs
  reading by hand. The verdict itself (`rule14_verdict`) is unchanged.
- From 1 Dec the opposition floor and Model card rows name Douglas as "a Card
  rule change", and the real-price window's footer says the 30 Nov read is held
  and a change goes to Douglas with the numbers. On 30 Nov itself the wording is
  as before.
- The table's head reads "the 2026-11-30 review was held" from 1 Dec (it read
  "is due" for ever).

## What it means for tomorrow

On 29 Nov's replay (issue #598, real-price window from 10 Nov): `rule13` -0.39 a
day at the first price (p(worse) 0.77) and -0.15 at the last (0.587); `rule12`
-0.30 (0.657) and +0.69 (0.219). Ahead at one price, behind at the other, so the
row would read "Verdict: neither ... rule 14 stays" and "reviewed, stays". The
30 Nov issue's own numbers decide; this note does not.

## Not changed

Any Card rule (`CARD_RULE` 14), the verdict's reading rule, the triggers, the
replay, the record, the page, the workflow. Tests:
`tests/test_review_decisions.py` (`test_rule14_status_follows_the_verdict`,
`test_owner_wording_after_the_day`), `tests/test_card_review_post.py`
(`test_footer_after_the_review_day`).
