# A queued deploy run builds on the tip of main (16 Dec 2026)

## What was seen

The 15 Dec Card review listed two 13 Dec Card groups withdrawn with no
reason: Heart of Midlothian, Boston Celtics, Houston Rockets, and Club
Brugge, Royale Union Saint-Gilloise, Modena, both "gone" at 01:10:58 UTC.
Every path in `groupings.recheck_card` names a reason, so they had left the
page some other way.

They had not. The 00:50 UTC push run re-checked both and logged why:

- "Houston Rockets: the model (76%) sees no value at the bookmakers' 79%"
- "Club Brugge: the context check reads against it ..." (and Union the same)

and its archive commit (3173469, 00:59) held both reasons in
`groupings-archive/published/2026-12-13.json`. The next commit (b2b297d,
01:11) had them stamped gone at 01:10:58 with no reason, and the group
built in their place (Hearts, Modena, Celtics) first seen at 01:10 rather
than 00:59.

## Why

Two merges landed seven minutes apart (00:50 and 00:57). deploy.yml's
`pages` concurrency group queued the second run until the first finished;
its build job started at 01:02:49. `actions/checkout` checks out the
commit that triggered the run (3a22b80, 00:57), not main as it stands, so
the second run built on a publication log from before the first run's
00:59 commit. Its archive step resets to origin/main and overlays its own
`groupings-archive/` on top, so its stale-based log replaced the first
run's: the reasons went and the replacement group was logged as new.

The same holds for a scheduled or dispatched run queued behind another
(GITHUB_SHA is fixed when the run is created), and for every append-style
file the archive step overlays: the publication log, `briefed.json` (slots
sent), `card-short.json`, the context ledger, a day's Card archive.

## How often

Of the 100 successful deploy runs from 9 to 16 Dec, 4 built on a base
missing an archive commit already on main when their build started:
49025034696 (push, 12 Dec 20:54), 49040003374 (dispatch, 12 Dec 23:25),
49048429177 (push, 13 Dec 00:57), 49114217353 (push, 13 Dec 13:15).

## The fix

A step after the build job's checkout, on main only: fetch main and, when
its tip is not the checked-out commit, build on the tip (the triggering
commit is always in it), printing "queued behind another run: building on
main ...". Nothing else changes; the archive step's retry loop still starts
from origin/main. `tests/test_deploy_latest_main.py` pins the step's place.

## What was not done

- The 13 Dec log entries are bot-written and stay as they are; the 00:59
  commit (3173469) holds the reasons if anyone needs them.
- A run can still race a commit made by another workflow between its start
  and its archive step (tune.yml, a session's merge); the window is the
  build's ten minutes, not a whole queue wait. Not chased.
- No Card rule touched; `CARD_RULE` stays 14.

Roll back: revert the release commit.
