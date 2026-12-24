# What the emails claim, against what they carried (24 Dec 2026)

Douglas, 24 Dec 2026: "make sure that the mailer, the almanac mailer that
arrives every morning in my inbox is up to date, and you are making sure that
that is becoming as accurate as possible."

## The read

Every kept email (`mail-archive/`, 26 Nov to 23 Dec, 28 mornings), graded from
the results ledger by `mail_page.build`:

| Line | Landed | Quoted / return |
|---|---|---|
| Daily List picks | 245 of 292 (84%) | 87% quoted; 0.96 back per unit on 249 priced |
| Daily 2x | 9 of 28 | -8.93 units |
| The Card | 3 of 22 | -28.48 units |
| Edge | 64 of 91 | -1.52 units at the best price |

Location only (Rule 1): nothing here is fitted or tuned on.

## What was wrong

1. **The Weekly Record's headline was not the emails' record.** `week_list`
   counted every list-flagged pick on the ledger. For 12 to 18 Dec that is 157
   picks, 86 of them college basketball the emails leave off (no price at 1.05
   or better, or tiered Leave out). It said 151 of 156 (97%); the emails'
   own picks landed 70 of 77 (91%). For 5 to 11 Dec: 105 of 123 (85%) against
   43 of 57 (75%).
2. **The email implied a news check that had not run.** The star's note says
   "no doubt or avoid from the news check". The context desk pushed nothing
   from 19 Dec 06:57 UTC until 20 Dec 17:23, and nothing after that to 24 Dec.
3. **Overnight games had no day.** The email runs 07:00 to 07:00, so "00:30" is
   tomorrow, printed as if it had been played.

## What changed

- `week_sent`: the weekly headline, the sports table, the wins and the misses
  are the picks in the week's kept emails. The whole list is one line below.
  A week with no kept email falls back to the ledger, as before.
- `news_line`: how many of the day's picks the news check had called when the
  email was built. The kept copy holds `read` and `cx` per pick, so the check
  can be graded on what was sent.
- `when_on`: the weekday beside a start on another UK date.

## Not changed

Which picks are sent, any model, bar, price, stake or send time. The desk's
06:40 run lands before the 07:00 build on the mornings it runs (last push 06:46
to 06:58 UTC, 9 to 19 Dec), so no time needed moving.

Football's bookmakers' weight passes its gates in `learning.json` and stays
unhooked: Douglas's product decision (`claude/learning-loop-2026-12-09.md`).

## Tests

`tests/test_mailer.py` (`WhatTheEmailSays`).
