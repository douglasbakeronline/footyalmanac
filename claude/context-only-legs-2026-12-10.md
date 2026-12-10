# List and reserve picks with no tested rate reach the context check (10 Dec 2026)

## What was wrong

The 10 Dec builds printed "0 from the desk" on every run after midnight,
though the context desk pushed `desk/2026-12-10.json` at 06:46 UTC. Of its 25
reads, 22 were college basketball games played overnight (read the evening
before and applied by the 22:44 UTC build, stored in
`groupings-archive/context-2026-12-09.json`); the three new ones were
AFC Bournemouth v Viktoria Plzen (Europa League, 79%, reserve, a doubt:
rotation), Bayer Leverkusen v Besiktas (Europa League, 70%, reserve, a doubt)
and a tennis match. Neither Europa League read reached the page, and the API
had not read them either.

The cause: the context check reads only the legs `groupings.legs()` returns,
and `legs()` drops any row whose band has no tested rate (`leg_p` returns
None when `accuracy` is empty or under `MIN_N` 30). Both ties carry
`accuracy: None`, as every European tie and domestic cup row does. The desk
picks from the board's list and reserve, so it read them; the build never
asked for them.

## How often

From 1 Nov to 10 Dec, 10 of 282 football list and reserve picks at 70%+ had
no tested rate: Champions League 3, Europa League 3, Conference League 2,
the Scottish Challenge Cup and the Coppa Italia 1 each. Three were Daily List
picks (Viking v Sabah 89%, Ajax v Thun 87%, Villarreal v Sabah 92%), none of
which ever had a context read, though the rule since 6 Dec is that every list
pick a bookmaker prices at 1.10+ is read.

## The change

`legs(dates, extra=XL)` collects such list and reserve picks (football,
tennis, the other sports) as context-only legs (`context_only`: `cxOnly`,
`multOnly`, no `p`). `main` adds them to the context check's candidates and
to the page's `contexts` map only. They never join `L`, so no card, slip,
group or pool archive can take them. A football one carries the board's
average price for the pick (`market.avg`), so `cx_wanted` can ask the API
for a priced one; otherwise it takes the desk's read alone (`cxNoApi`), as
any other 70%+ pick does. A context-only leg is never a Card leg
(`cxCard` False).

What the page gets: the context chip and note on those rows, and a doubt or
an avoid moves the pick to the foot of its Daily List day and off the
site's slips, as for any other list pick.

## Not changed

Any Card constant (`CARD_RULE` 14), the pool, the model. Tests:
`tests/test_context_only_legs.py`; `tests/test_daily_2x.py`'s source count
now 6.

## What the next build should print

"... picks with a verdict (... N from the desk)": on a day with a European
tie on the list or reserve that the desk has read, N counts it.
