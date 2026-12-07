# The context desk: every list pick at 70%+, read on the plan (6 Dec 2026)

Douglas, 6 Dec 2026, told the context check would read about ten list picks
a day inside the API key's limit (`claude/context-calls-2026-12-06.md`):
"Can I have it for all list picks above 70%?"

## Why not on the key

That afternoon the board held 34 list and reserve picks at 70%+ still to
start in the next 16 hours; a Saturday has more. Read twice each, that is
several times the month's limit on the key, which also pays for the office
sprints. He does not want to pay more.

## The route

The reading moves to a scheduled Claude session on his plan, as the Card
build sessions are. It has web search and costs no API money. Three pieces:

1. **`tools/context_desk.py`** (on `main`, standard library, fetches nothing):
   - `brief` prints the rubric: the same flags and call rule the API reader
     gets (`context_review.FLAGS`), and the JSON a read is written in.
   - `due --desk DIR` lists the picks to read now: every Daily List and
     reserve pick at 70%+ (`context_review.DESK_MIN`) of today's and
     tomorrow's UK days that starts within 16 hours, as the page pins them
     (`daylist.pinned`), with its ledger price. A pick is owed a first read
     when the desk has none, and a refresh once it is inside its 8-hour
     window if the last read was before it (`context_review.due`). Order:
     refreshes, then list before reserve, a price worth a slip (1.10+)
     before a short or missing one, football, NBA, tennis, college
     basketball, the rest, strongest first. 40 a run (`LIMIT`); the rest wait.
   - `record READS.json --desk DIR` takes the reads back. Each is checked
     against the board (its key must be a pick there, the pick it names must
     be the pick, the game must not have started), cleaned and settled by the
     API reader's own code (`read_of`, `settle`), laid on top of the earlier
     read (`merge`: a flag stands unless named cleared; nothing found keeps
     the call) and written to `DIR/desk/<UK day>.json`. Files over ten days
     old are dropped.
2. **The `context-desk` branch**: data only, `desk/<UK day>.json`, one object
   a pick keyed as the page keys it (`sport|home|away`, lower case). No pull
   request, no merge, nothing on `main` touched; every commit `[skip ci]`
   (Tests run on every push to a branch other than `main`).
3. **The build** (`context_review.desk_load`, `desk_for`, `desk_read`, called
   from `groupings.py`): fetches the day's file from the branch's raw
   address, and for every candidate leg takes a desk read that is newer than
   the stored verdict. The file is public and unsigned, so nothing in it is
   trusted as written: each read goes through `read_of` and `settle` again,
   its fields are capped, its sources must be http(s), the pick it names
   must be the leg's, its start must be within 36 hours of the leg's, and a
   read stamped in the future is ignored. A fetch that fails is an empty
   desk: the build never waits on it or fails for it.

Every list and reserve leg at 70%+ is now a candidate (`groupings.cx_desk`),
priced or not; one the API would not have read is marked `cxNoApi` and never
spends a call. A pick the desk has read is not due, so the API's reads
(`cx_wanted`, the Card's picks) become the backup for the days the desk does
not run.

A desk read is a verdict like any other: the page shows it, a doubt or an
avoid is Not for slips, the Card and every slip leave it out, and it is
graded forward in `cardContext.rule2`. Its `model` is "desk" and it carries
`by: "desk"`.

## The day's two calendars

The desk files a game under the UK day it starts (daylist's day). The build's
day for a leg runs 07:00 to 07:00 (`groupings.uk_slot`), so Minnesota v the
Clippers at 00:00 on Monday is Sunday's leg there. `desk_for` looks in the
build's day, the day after and the day before.

## The scheduled task

**Switched on 6 Dec 2026 at 22:44 UTC**, on Douglas's "Schedule it" (the
session that built the desk was not allowed to create a scheduled task
without his word in the conversation). Its prompt is kept word for word in
`claude/context-desk-prompt.md`. Completion pushes are off: three a day would
be noise.

**The first run, 7 Dec 06:40.** One pick was owed (a Monday: 59 football
fixtures, three list picks in all, two of them NBA games already played):
CSKA Sofia II, read as a banker with four sources and pushed at 06:47. The
07:05 UTC build's context line counted it ("1 from the desk") and the stored
verdict carries `by: "desk"`. Nothing was refused and nothing touched `main`.
A busy day's run, 40 picks, is still to be seen: watch the plan's usage then.

"Almanac context desk", a claude.ai scheduled task, 06:40, 12:40 and 20:40
London: before the 07:40, 17:00 and 22:15 UTC builds that put the reads on
the page, the email and the briefings, which is before Douglas's morning,
early evening and bedtime bets. Each run clones `main`, checks out
`context-desk` beside it, runs `brief` and `due`, reads the picks in order
with two or three searches each, records them in batches, and pushes the
branch. It never commits to `main`, opens no pull request and asks nothing.
Managed from the Claude app's scheduled tasks, not from this repo.

The reads go live at the next scheduled build, not at the push: a push to
`context-desk` deploys nothing.

## The first run, by hand

Three NBA picks read in the session that built this, to prove the route end
to end (push, raw address, `desk_for`): the Knicks, the Timberwolves and the
Nuggets, all bankers. The Timberwolves read changed the rubric. They were
without Edwards, Ball, DiVincenzo and Clark, which the first wording of
`absence` flags, yet they were 17-6 with Edwards out since the fourth game.
An absence a side has already been winning without is in its results, and so
in the model's number. `FLAGS["absence"]` now counts only an absence the
side has not yet shown it can win without, and never a player listed only as
doubtful or questionable.

## What to watch

- **The plan's usage.** Three runs a day of up to 40 picks each is a lot of
  searching. If it crowds out his other scheduled tasks, lower `LIMIT` or
  drop the 12:40 run before anything else.
- **Reads that never go live.** A run that finishes after its build waits
  for the next one. The build log's context line counts desk reads
  ("N from the desk").
- **The same watch as the API reader's**: how often it says doubt, and
  whether doubts land under the model's number at the 50-pick review.

## Files

`tools/context_desk.py` (new), `context_review.py` (`read_of`, `desk_load`,
`desk_read`, `desk_for`, `sides_of`, `DESK_*`, `review(desk=)`,
`FLAGS["absence"]`), `groupings.py` (`cx_desk`, the candidates, `by` on the
page's contexts), `tests/test_context_desk.py` (new).

## Roll back

Delete or pause the scheduled task and the reads stop; the last ones age out
with their games. `git revert` the merge removes the build's side. The
`context-desk` branch can stay or go: nothing reads it then.
