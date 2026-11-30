# The publish lead time, read every night (30 Nov 2026)

The 30 Nov review (`claude/card-review-2026-11-30.md`, section 4) read the
settled Card groups by how long before their first start the page first
showed them, and pre-registered: if groups first shown 48h+ ahead reach 20
settled under the model's number, pre-register an "on its day" Card variant
(rebuilt until 07:00 UK on its day, as the Daily 2x and List card already
are). That trigger sat in a note, to be re-read by hand at the next monthly
review. It is now a row of the nightly Card review's decisions table.

## What was built

- `card_review_post.lead_time_tally(record, archive)`: every Card group in
  `groupings-record.json` (the wider-rule filler left out), its lead the first
  leg's start less the archive's `first` stamp, bucketed under 12h, 12-24h,
  24-48h, 48h+, each in the record's tally shape (groups, settled, won,
  expected, units staked and returned at the page's stakes). Archive copies
  are matched on name, `seq` and the set of picks: before rule 8 a day held
  one Card 2x a window, every one `seq` None, so name and `seq` alone gave
  three groups one window's `first`.
- The decisions table's row **An on-its-day Card (publish lead time)**:
  waiting under 20 settled 48h+ groups; at 20, **due** when they won fewer
  than expected (the next session pre-registers the variant; the rule is
  Douglas's), "reviewed, no change" otherwise.
- `tests/test_review_lead_time.py`.

A tally of the scoreboard, never a fit (Rule 1). The pool replay builds each
day from the first price, so it cannot read a hold; this row is the evidence
until a variant exists.

## The read at 30 Nov (record to 29 Nov, 60 settled Card groups, all matched)

| lead | settled | won v expected | return at stakes |
|---|---|---|---|
| under 12h | 30 | 11 v 10.83 | -17.5% |
| 12-24h | 22 | 7 v 7.53 | -15.9% |
| 24-48h | 3 | 0 v 0.96 | -100% |
| 48h+ | 5 | 2 v 1.85 | -5.7% |

The review note's own table does not reproduce: its 12-24h row (11 of 20 v
6.99, +33%) has more wins than the record holds for that bucket, and its
under-12h row one fewer. The cause was not traced; the row's method, tested,
is the one of record. With it no bucket stands out: every one lands within
a group of its expectation, and the 48h+ bucket (now including 29 Nov's 84h
group, won) is 2 of 5 against 1.85. Nothing to act on; the row watches it.

## Not changed

Any Card rule (`CARD_RULE` 14), how groups are held or re-checked, the
replay, the record, the page.
