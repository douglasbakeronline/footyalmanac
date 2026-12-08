# A push when a Card group is withdrawn (8 Dec 2026)

## What was missing

`notify.py` pushes each Card group a build creates ("new" or
"replacement"). A group the page showed and then withdrew before its first
start sent nothing unless the same build happened to build a replacement in
its place.

The case: the 8 Dec Card 2x Birmingham City, Boreham Wood, Southend was
built on 5 Dec 00:53 UTC, pushed, and held over 13 builds
(`groupings-archive/card-short.json`). On 7 Dec 20:38 UTC Birmingham City
(model 63%) no longer cleared the value demand and the group was withdrawn.
The day already held a second group (Ebbsfleet United, Hereford, South
Shields, built 7 Dec 11:08), so nothing was rebuilt and no push went. A
reader who backed the first group from its push holds a bet the record does
not grade, and only the Bets tab's withdrawn box (`cardWithdrawnHtml`, 28 Nov)
says so.

The 7 Dec review counts 7 withdrawn Card groups from 26 Nov (3 won v 2.95
expected); they are the "hold band" row of the decisions table.

## What changed

`notify.withdrawn_now(day)` reads the day's log in `groupings.json`: Card
entries stamped with the day's `checked` time (this build) whose `first` is
set (the page had shown them). Each gets one push, tag `no_entry`:

    WITHDRAWN: Card 2x, Tue 08 Dec, 2.21
    Birmingham City, Boreham Wood, Southend
    Taken off before its first start (shown from Sat 00:53): <the re-check's reason>.
    A bet already placed stands as placed; a withdrawn group is not graded in the record.

A withdrawal beside a replacement sends both pushes. An earlier build's
entry, a group never shown and the Model or List cards send nothing.

## Not changed

`CARD_RULE` 14, how groups are re-checked or held, the record, the page.
