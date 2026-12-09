# A withdrawn Card group named beside a standing one (9 Dec 2026)

**What was wrong.** Since 28 Nov the Bets tab names a Card group the page showed
and then withdrew before its first start (`cardWithdrawnHtml`, from the day's
re-check log entries that carry `first`). It was drawn only in the empty Card
box. On a day where one group was withdrawn and another still stood, the page
said nothing about the withdrawn one, though a reader may have placed it.

**How often.** The 9 Dec Card review lists 9 withdrawn groups from 26 Nov to
8 Dec (3 won v 3.63 expected, -21.2% at the page's stakes and last shown
price). Two days had a group withdrawn beside another that stood or was built
in its place: 5 Dec (three withdrawn) and 8 Dec (Boreham Wood, Southend,
Birmingham City, shown from 5 Dec 00:58 UTC and withdrawn 7 Dec 20:39 UTC; the
same case that sent no push until #709).

**Change.** `cardGridHtml(day, gs)` draws the group grid and the withdrawn
note under it; the empty box keeps its own call. The same picks withdrawn
twice (a group rebuilt and withdrawn again) are named once, the latest.
Display only: nothing is graded from it (Rule 1), and no Card rule changed
(`CARD_RULE` 14).

**Checked.** `tests/test_card_withdrawn_beside.py` (node, the page's own
functions): named beside a standing group, nothing added without `first`,
repeat picks named once, both branches draw it. Rendered at 1280 and 400 wide
with a stub `groupings-data.js` built from the archived 8 Dec Card group: the
note sits under the group at the section's edge, no page errors.

**Also read this session, nothing to fix.** API-Sports priced no rugby or NBA
leg on the 07:05 UTC build because its free plan serves only to tomorrow
(`AS_AHEAD` 1) and the ten Champions Cup legs start 61-82h out; they price in
their window. The college sports stay out of `sports_check.py`: `groupings.same`
accepts substrings ("kansas" inside "arkansas"), so a match cannot be trusted
without a stricter college matcher tested on API-Sports' real names, which the
sandbox cannot reach.
