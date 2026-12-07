# The integrity check's sports half never ran (7 Dec 2026)

## What was wrong

Since 1 Dec 2026 (#617) the nightly integrity check (`tools/card_integrity.py`)
was meant to raise `result-disagrees` on a staked leg of the US sports or
rugby whose graded score API-Sports gives another way (`sports_check.py`,
`periods/sports-check.json`). `main()` merged the two sources with

    dis = dict(sports_check.disagreements(), **dis)

Both maps are keyed by `(date, home, away)` tuples. `**` needs string keys, so
the line raises `TypeError` whenever football's map (`periods.disagreements()`)
holds any entry, and the `except` around it printed "sports check unreadable:
TypeError" and carried on with football alone. The 7 Dec review's log has that
line; football's `periods/disagree.json` held 2 to 5 entries on every commit
read since 30 Nov, so the sports half was dropped on every review.

## What it cost

Nothing yet: `periods/sports-check.json` has held no disagreement on any commit
since it was first written (73 games agreeing at 7 Dec, 1 missed). The guard
was dead, not fooled. The football half was never affected.

## The fix

`card_integrity.merge_disagreements(football, sports)`: `{**sports, **football}`,
football's entry kept on a shared key (the sport check in `result_disagrees`
then refuses a sports leg against it, as before). The `except` now prints the
message as well as the type, so a second fault of this kind names itself.
Tests: `tests/test_sports_check.py` `Integrity.test_merged_with_football`,
`test_football_wins_a_shared_key`.

## Not changed

Any Card rule (`CARD_RULE` 14), any record, any grading. The next review's log
should no longer print "sports check unreadable".
