# The 30 Nov Card review: the read (30 Nov 2026)

Build session, 30 Nov 03:17 London slot. The agenda is
`card-review-agenda-2026-11-30.md`. This is the read itself, run before the
day's nightly issue posts (the review is dispatched from the first build at or
after 03:40 UTC): `card_integrity.py`, `card_replay.py --since 2026-10-29` at
the first and last pre-start price, `price_timing.py`, `staking.py`, then
`card_review_post.review_body()`, all on the committed archive (pool files to
2 Dec, the record and ledger to 29 Nov), nothing posted. The day's issue is
the same pipeline on the next build's files; where it differs by a settled
group or two, it supersedes these numbers. The verdicts below are the ones the
decisions table now prints itself (#601, #604).

**Outcome: no Card rule changes. `CARD_RULE` stays 14. Nothing is due to
Douglas, and no gate fired for a session to act on.**

## 1. The rule: rule 14 v rule 13 and rule 12

| | first price: v live a day | p(worse) | legs | last price: v live a day | p(worse) | legs |
|---|---|---|---|---|---|---|
| `rule13` (whole archive) | -0.25 | 0.686 | 162 | -0.57 | 0.839 | 156 |
| `rule12` (whole archive) | -0.26 | 0.674 | 102 | -0.12 | 0.576 | 96 |
| `rule13` (from 10 Nov) | -0.50 | 0.804 | 114 | -0.41 | 0.713 | 111 |
| `rule12` (from 10 Nov) | -0.09 | 0.562 | 75 | +0.18 | 0.433 | 75 |

Neither is ahead at both prices (the agenda's reading: ahead at one and
behind at the other is not ahead). `rule13` is behind at both. Verdict as
printed: **rule 14 stays**, status "reviewed, stays".

Rule 14 itself: the live record 1 of 6 settled won v 2.41 expected (z -1.18,
-58.5% at the page's stakes); the replay of rule 14 from 10 Nov 5 of 12 v
4.99 at the first price (-0.6%), 2 of 8 v 3.45 at the last (-40.6%). Rule 13's
own split: 4 groups, every one holding a pick only rule 13 admits, 1 won v
1.39; those picks 4 of 7 v 4.62. Nothing in it says switch back.

Why the page's rule 14 record (1 of 6) sits under its replay (5 of 12): the
Fidelity block reads 5 of the page's groups the replay did not rebuild. One
had a pick outside the rule at the first price (11-21, the 76ers at 1.14), 3
had every pick clear (the replay grouped the same legs another way; the page
held the group it first published) and 1 holds UPNFM, in the pool with no
result on file. The rule is not reading differently. The gap comes from which
grouping of the same clear legs each side keeps.

## 2. The other gates

| item | trigger | 30 Nov | status |
|---|---|---|---|
| Tennis off the Card | 50+ legs at the floor, z -2 | 15 legs, z -0.57 | waiting |
| The Card's floor line | 50+ settled groups, z -2 | 15 of 50 v 17.45 (z -0.73) | waiting |
| `m7opp5` | both seasons and the pool, 100+ legs | +0.25 a day, p(worse) 0.107, 42 legs; football-data 1 of 2 | waiting |
| `m7opp9` | the same | -0.10, 0.543, 12 legs; 0 of 2 | waiting |
| Context veto off | 30 settled "against" | 0 (paused to 1 Dec) | waiting |
| Daily 2x rule | 50 settled, z -2 | 4 of 12 v 4.65 (z -0.39) | waiting |
| List 2x / List long | 30 settled each | 2 (1 won) and 4 (3 won) | waiting |
| Hold band | 10 settled withdrawn groups | 1 (won v 0.48) | waiting |
| The Bookies mark | marked picks at or above the model | 374 marked: 55.1% v the model's 72.2%, bookmakers' 54.2% (z -7.4) | **reviewed, stays** |
| `modelcard` | pool 100+ legs, p(worse) <= 0.30, not worse on both seasons | -0.18 a day, p(worse) 0.649, 57 legs; 0 of 2 | waiting |
| `fillrule5` | 100+ filler legs, ahead on both seasons | 18 filler legs, +0.34, p(worse) 0.196; 1 of 2 | waiting |

## 3. The re-reads

- **The real-price window from 10 Nov**, ahead of live at both prices:
  `comp3` (+0.61 / +1.19 a day, p(worse) 0.135 / 0.065, but it differs on 3
  days and 12 legs at the first price), `m7short` (2 to 4 days, 3 to 9 legs)
  and `pay15` (the 1.5x payout, +0.60 / +0.90, p(worse) 0.188 / 0.101, 28 and
  32 differing legs). All under the 100-leg gate. `comp3` is the one to
  watch: it changes only NBA-heavy nights, so its legs grow slowly.
- **Flat stake**: moot while the Card builds the 2x alone (every group two units).
- **Price timing**, 350 Card-rule legs from 30 Oct: the pooled singles read is
  late +1.03 points (p 0.100), but by sport it is the NBA (128 legs, mean move
  +2.55%) and not football (212 legs, +0.10%). The page has said so since 29
  Nov (`place-habit-by-sport-2026-11-29.md`). No push-time change.
- **Bookmaker**: Bet365 v William Hill on the same picks +0.42% a pick (n 162,
  p 0.007), about +1.3% a Card 2x. `CARD_BOOK` is Douglas's choice and stays
  his call. The difference has held since 13 Nov.
- **Staking** on the live rule's replay (football-data, 54 groups, landed /
  expected 1.18): a month at the page's stakes risks an 8-unit drawdown (95%
  worst); a 16-unit bank keeps that to half.
- **Tested rate and Celtic's Law on the pool**: settled before the review (the
  agenda, section 3): Celtic's Law needs no cut, tested rate waits for 250
  settled real-priced football legs.

## 4. Publish lead time, a side read

The Fidelity lines named three 28 Nov groups first published 57 to 86 hours
before their first start (on 25 and 26 Nov) and held. All three lost. The
whole archive of settled live Card groups (`first` in `groupings-archive/`
against the first leg's start, results from `groupings-record.json`):

| lead | groups | won v expected | return at stakes |
|---|---|---|---|
| under 12h | 30 | 10 v 10.85 | -21% |
| 12-24h | 20 | 11 v 6.99 | +33% |
| 24-48h | 3 | 0 v 0.96 | -100% |
| 48h+ | 4 | 1 v 1.42 | -51% |

Seven groups published a day or more ahead won 1 against 2.38 expected. That
is too few to read and is not monotone with the short leads either. No change.
The Daily 2x and List card are rebuilt until 07:00 UK on their day for a
reason of their own (stale reserve picks, `daily-2x-on-its-day-2026-11-23.md`).
A Card version would be a rule question. If the 48h+ bucket reaches 20
settled groups under expectation, pre-register an "on its day" variant
(`card_replay` builds each day from the first price, so it cannot read a hold
as it stands). Re-read at the next monthly review.

## What next

- Rule 14 keeps its clock. At about 0.35 groups a day it reaches 30 settled
  around the new year. The read then can show a rule ahead, not only one behind.
- The context check resumes on 1 Dec; its "against" tally starts counting again.
- Nothing here needs Douglas, apart from the standing Bet365 question.
