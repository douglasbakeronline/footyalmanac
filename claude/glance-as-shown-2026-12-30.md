# Past days as the Daily List showed them (30 Dec 2026)

Douglas: "There's a mismatch on the at a glance on the daily list ... I need the graph to mirror exactly what was shown on the day."

**Cause.** On its day the list leaves off a college basketball pick priced under 1.05 or with no price (11 Nov, any source since 27 Nov) and one tiered Leave out, list or reserve (23 Nov). Past days read the `list` / `reserve` flags alone, so every pick left off came back the next morning: 29 Dec drew 21 list picks where the page had shown 2.

**Fix.** `daylist.left_off` applies the day's rule at the last price before the start, with the college tier read from the full archived row (`ctier`; a past day's slim copy has no line or venue). `daylist.js` `offList` names the picks, 28 days back and today. The page drops them in one place each: `glancePublished` (At a glance, the rows, the ribbon's counts) and `listReviewDays` (How it went, Days at a glance, its tiles). The Analysis page's strip reads the same list. Past days open **As shown**; Today's bar is still a tap away (`almanacBar2`; reverses 26 Dec's default).

**Checks.** Every day on the ribbon, four confidence bands, both views, 288 in all: the dots and the rows are the same picks in the same tier. The rule gives exactly the 5 list picks live on 30 Dec at 04:34. Of 241 emailed December list picks matched to the archive, 238 stay; the three others were priced or tiered out between the 07:00 email and the start.

**Limits.** A pick shown early in the day and dropped before its start is not drawn: the page keeps no log of each build's list. Without the results ledger there is no `offList` and past days fall back to the flags.

**Not changed.** Flags, grades, `record.json`, `barRecord`. The all-time list record (1,306 of 1,460 on 30 Dec) still counts the picks left off.
