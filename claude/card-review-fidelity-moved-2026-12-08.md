# The review's Fidelity block names a moved game (8 Dec 2026)

## What the review said

The 8 Dec Card review's Fidelity block read the page's 2 Dec group
(Atlanta Hawks, Minnesota Timberwolves, Tatjana Maria) as "in the pool, no
result on file yet: Tatjana Maria", and had said so on every review since
3 Dec. The result has been on file all along: `tennis-record.json` grades
match 186914 (Laura Pigossi bt Tatjana Maria 6-4 6-2), dated 2 Dec, started
3 Dec.

## Why

Pigossi v Maria moved from 2 Dec to 3 Dec. The pool holds a row in each
file, and `groupings.pool_rows` keeps one row a fixture, its latest
placement (13 Nov 2026), with the earlier copy's price carried
(`_carry_price`, 6 Dec 2026). So the replay reads the leg on 3 Dec, not on
the Card day the page grouped it. `_pool_held` (29 Nov 2026) only knew two
reasons for a pool pick missing from a day's replay, no result or an
estimate only, so a moved game was called the first.

## The change

`card_review_post._pool_held` now asks `_moved_to`: when a pool row's own
Card day is the day being read (`groupings.uk_slot`) and the same fixture's
kept placement (`pool_rows`, `_same_fixture`) is on another Card day, the
pick reads "in the pool, moved to 12-03 (replayed there): Tatjana Maria".
A group whose only missing picks moved is counted as its own kind in the
summary line ("a pick whose game moved to another day (the replay reads it
there)"), not as a pick the replay could not settle or price. A row from the
day before or after, read in its own file, is never called moved.

On the archive at 8 Dec: 5 of 272 pool picks held around 2 Dec read as moved
(Tatjana Maria, Semenistaja, Cherubini, two Cameroonian games), 15 of 689
around 28 Nov, 13 of 632 around 5 Dec (mostly African and Balkan football).

## What it means for the Card

Nothing in the rule or the record. It makes the Fidelity block honest: of
the 14 page groups the replay did not rebuild on 8 Dec, the one "could not
settle" case was a moved game, not a settling gap, so the replay's settle
path has no open hole on rule 14's days.

## Tests

`tests/test_review_fidelity_why.py` `TestMovedInPool`: a moved tennis pick
names its day; an unmoved late game keeps "no result on file yet". Full
suite green, `nametest.py` clear.

## Not changed

`CARD_RULE` 14, `pool_rows`, the replay, any record.
