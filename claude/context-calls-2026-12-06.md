# The context check commits to a call (6 Dec 2026)

Douglas, 6 Dec 2026, after Lens 0-1 Le Havre lost him a £100 eight-fold at
7.44 with the other seven legs in: "I don't care about your numbers. Stop
talking to me about %. There should have been more research behind the rating
that would suggest lens might not win?" Shown what the check had found and
the five changes below: "Yes build all".

## What had happened

`groupings-archive/context-2026-12-05.json`, read at 00:53 UTC on the day:

- Lens ninth, five wins, two draws, five defeats; first-choice striker
  Édouard out until the new year, Nawrocki long-term; Bodø/Glimt in the
  Champions League four days later; a new manager on each bench (Lens's,
  Digard, sacked by Le Havre in November).
- Verdict: **caution**. "Rotation is a possible risk and nothing clearly
  lowers the 74%."
- Nine of that day's eleven reads were "caution". The word had stopped
  carrying anything.
- One read only. Baidoo's illness and Hazard left out of the squad were
  reported at 10:18 that morning, nine hours before kick-off.
- On a phone the row showed a small "Caution" chip; the reason was in a
  hover title.
- Of his eight legs only Lens and Sundowns had been read at all: the check
  read the Card's picks, eight a day.

Le Havre were bottom without a win, and every preview found still tipped
Lens. The research would have said "not a banker, keep it off a long slip",
not "Lens lose". The changes are built for that sentence.

## What changed

### 1. A call from named flags (`context_review.RULE` 2)

The prompt lists eight flags (`FLAGS`), each a fact a page must state:
`absence`, `rotation`, `form`, `standing`, `manager`, `motive`, `travel`,
`other`. The reply gives `call` and `flags`; `settle` decides:

| Flags that apply | Call | Stored `verdict` |
|---|---|---|
| none | banker | clear |
| one | doubt | caution |
| two or more, or one the reader calls decisive (sourced) | avoid | against |
| no reliable news found | unread | unread |

A doubt with no flag is a banker; a banker with a flag is a doubt; an avoid
without a source is a doubt (as an unsourced "against" always was). So
"caution" cannot be a hedge: it needs a named fact. The stored verdict keeps
its three old values so the archive, the pool, `cardContext` and every reader
of `verdict` work as before; `call`, `flags` and `rule` are added. A verdict
with no `rule` is from the old rubric: it is read again when due (`due`), is
never a call (`call_of`), and never marks or vetoes anything (`off_slips`).

The reason is asked for as one plain sentence of 25 words or fewer, with
names, no percentages, no source names.

On 5 Dec's read Lens carries `absence`, `rotation` and `manager` at least:
an avoid.

### 2. Not for slips

A doubt or an avoid (`context_review.off_slips`):

- **Daily List** (`dayRows`): sits below every other pick of its day,
  strongest first among themselves. Ordered by time it keeps its place.
- **No ⭐** and never Most nailed on (`likelyWinner`, `mailer.likely_winner`).
- **The Card** (`groupings.card_fault` through `slips_fault`,
  `CARD_CONTEXT_DOUBT` True): a doubt is kept off as an avoid always was; an
  open group holding one is replaced at the next build, as before.
- **Daily 2x and List card** (`daily_group`, `list_group`): left out.
- **The Bets slip and Scale's groups** (`slip.candidates`,
  `scale.build_groups`, both from `context_review.off_keys`, which reads
  `groupings.json`'s `contexts`): left out. Their replays pass no keys.
- **The daily email** (`mailer.list_items`, `list_row`): last on the list,
  with "DOUBT · NOT FOR SLIPS" and the reason on the row.
- **The briefing pushes** (`notify.briefing`): never named as strongest or
  put in the model treble; a "Not for slips:" line names them with the reason.
- **The slip checker**: a doubt is a reason to be wary of a leg.

`CARD_RULE` stays 14. The context veto has never been a replay variant
(`card_replay.RULES` has no rule 9: the news of a past day cannot be read
again), and the pool's archived rows carry no `rule`, so no replay of an
earlier day changes. `CARD_CONTEXT_DOUBT = False` restores the veto to an
avoid alone and takes the mark off the Daily 2x and List card.

### 3. The reason on the row

`cxNote` in `index.html`: a full-width line inside the row (`grid-column:
1 / -1`, so it sits under the row on the desktop grid and the phone grid
alike) for a doubt or an avoid: the call, "Not for slips", the reason, when
it was checked and whether twice. Never truncated, nothing to hover. The
chip beside the number reads Banker (a list pick; "Clear" off the list),
Doubt or Avoid. An opened row shows the whole read with its sources
(`cxDetail`). A banker shows the chip only: a line under every reviewed row
was too much on a 400px screen.

Checked in Chrome at 400px and 1280px with seven injected verdicts (two
rubrics, three calls, four sports): no script errors, the note wraps to
three lines on the phone and one on the desktop.

### 4. A second read on the day

`due`: every pick is read again once it is within 8 hours of its start if
its last read was made before that (`REFRESH_LIST`); the Card keeps its
3-hour line-up read as well (`REFRESH_CARD`). With the builds at 05:15,
07:40, 12:00 and 17:00 UTC that is the noon build for an evening kick-off.
The refresh prompt carries the earlier findings and flags and asks only for
what is newer. It is a narrower search, so it must not wash a flag out by
not mentioning it: an earlier flag stands unless the refresh names it under
`cleared`, new flags are added, and the call is settled again on the lot
(`merge`). A refresh that finds nothing keeps the earlier call and reason.
An avoid is not read again.

### 5. More picks read, inside the same allowance

`groupings.cx_wanted`: every Daily List pick, and every reserve pick at 70%+,
with a real bookmaker price of 1.10 or better is a candidate, as well as the
Card's picks. A list pick is first read within 14 hours of its start
(`LIST_LEAD_H`), so the day's share goes on the day's picks.

The allowance is unchanged: `DAILY_READS` 8, now counted in units of one
full Card read (`COST`). `LIST_SHARE` 3 of the 8 are for list and reserve
reads; the Card's reads have the other 5.

| Read | Model | Searches | Units |
|---|---|---|---|
| Card, first | `MODEL` (Sonnet) | 5 | 1.0 |
| Card, refresh | `MODEL` | 3 | 0.5 |
| List, first | `CHEAP_MODEL` (Haiku) | 3 | 0.3 |
| List, refresh | `CHEAP_MODEL` | 2 | 0.2 |

So a day reads about ten list picks once, or six twice, in this order
(`priority`): the nearest UK day, list before reserve, football, NBA, tennis,
college basketball, then the strongest. **It does not read every pick.** A
Saturday has thirty-odd list picks. The units are estimates from list prices
and the per-search fee, not measured spend; the Console's monthly limit is
still the hard stop and a refusal still pauses the check
(`claude/context-paused-2026-11-14.md`).

The Card's own reads fall from eight full reads a day to five units (five
first reads, or three with their refreshes).

## Graded forward

Untested, as rule 9's veto was: the news of past days cannot be replayed.
`groupings.context_record` tallies every settled pool leg with a RULE 2
verdict apart (`cardContext.rule2`), and the nightly Card review prints it
(`card_review_post.calls_section`). Pre-registered: at 50 settled doubts and
avoids together (`CALLS_REVIEW_AT`), if they landed at or above the model's
number, the next session sets `CARD_CONTEXT_DOUBT = False` and tells Douglas.
The old tripwire on "against" picks (30 settled) stands beside it.

## What to watch

- **How often it says doubt.** The flags are broad enough that a careless
  reader could flag most games (`manager` and `standing` especially). If the
  first week's reads are mostly doubts, tighten those two definitions; do
  not loosen `settle`.
- **The Card's volume.** A doubt is now a veto, and the Card was already
  building fewer groups. The build log's context line counts bankers, doubts
  and avoids per build.
- **Haiku on the list.** The cheaper model makes the list calls. If its
  doubts land no worse than its bankers at the review, the model is the
  first thing to change, before the rubric.

## Reading every pick

On this key and this limit the API reads about ten list picks a day. The
same afternoon Douglas asked for every list pick at 70%+, and that is the
context desk: a scheduled Claude task on his plan reads them with web search
and the build takes its reads, with the API as the backup
(`claude/context-desk-2026-12-06.md`).

## Files

`context_review.py`, `groupings.py`, `slip.py`, `scale.py`, `mailer.py`,
`notify.py`, `index.html`, `tools/card_review_post.py`,
`tests/test_context_calls.py` (new), `tests/test_context_review.py`,
`tests/test_mailer.py`.

## Roll back

`git revert` the merge. Verdicts already stored with `rule: 2` read as plain
clear / caution / against to the old code, so nothing needs deleting.
