# The Fidelity block: a pick the pool holds is not "not in the pool" (29 Nov 2026)

Build session, 29 Nov 21:17 London slot. One day before the 30 Nov review,
whose first item weighs the Fidelity block (the replay's live row against the
page's published Card, `claude/card-replay-fidelity-why-2026-11-24.md`).

## What was wrong

The 29 Nov review (issue #598) read the page's 28 Nov Card 2x (Dorking
Wanderers, Oxford City, UPNFM) as "at first prices not in the pool: UPNFM",
and counted it in "1 a pick not in the pool". UPNFM is in the pool:
`pool-2026-11-29.json.gz` (UPNFM v Juticalpa, Liga Nacional, kicked off
01:00 UTC on 29 Nov, inside 28 Nov's Card day), first real price 1.40 at
Bet365 on 26 Nov, fair chance 64.5%. The replay left it out because it has no
result on file yet (`pool_legs` skips it as `pending`), and `_why_group` read
any pick absent from the replay's leg faults as missing from the pool.

The integrity check (`card-leg-unreplayable`) found it, correctly: it reads
the pool files from the day before to the day after. The record agrees with
the pool: UPNFM pending, the group already lost on Oxford City.

So the review was telling the 30 Nov read that a live Card leg never reached
the pool, which is the one thing `card-leg-unreplayable` exists to rule out.

## The change

`card_review_post._pool_held(day)` reads the pool with
`card_integrity.pool_index` (day before to day after). A pick the replay left
out but the pool holds is now `held`: "in the pool, no result on file yet" (a
real price on file) or "in the pool at the model's estimate only". The summary
line counts them apart ("n a pick in the pool the replay could not settle or
price"), shown only when there are any. A pick in no pool file still reads
"not in the pool". Test: `tests/test_review_fidelity_why.py`
`TestUnsettledInPool`.

On the committed archive: `_why_group` on 28 Nov's group now reads
"in the pool, no result on file yet: UPNFM".

## Not changed

Any Card rule (`CARD_RULE` 14), the replay (`card_replay.py`), the integrity
check, the record, the page, the workflow. A group with a pending leg still
cannot be rebuilt by the replay until the leg settles; that is the replay's
rule (settled legs only), not a fault.
