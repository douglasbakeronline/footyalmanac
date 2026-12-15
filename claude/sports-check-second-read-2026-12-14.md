# The sports cross-check reads a disagreement twice (14 Dec 2026)

**Finding.** `periods/sports-check.json` held its first three disagreements
on 14 Dec, all rugby, all API-Sports short of the graded (ESPN) score by a
conversion or a converted try, none changing the winner:

| game | graded (ESPN) | API-Sports | third source |
|---|---|---|---|
| Racing 92 v Gloucester, 13 Dec | 52-24 | 52-22 | 52-24, full time, rugby365 |
| Benetton v Lyon, 12 Dec | 43-19 | 36-19 | 43-19, full time, RugbyPass |
| Cheetahs v Dragons, 13 Dec | 26-29 | 19-29 | not read |

Where a third source was read, ESPN was right both times. The check reads
API-Sports' `/games?date=` list from a cache up to two hours old, and a list
read soon after full time can carry a score that has not caught up. Left as
it was, a score API-Sports later corrects stays a disagreement for good, and
on a staked leg the integrity check would raise `result-disagrees` on a
correct grade. A Scale margin bet (rugby by 8+) is where a 7-point gap would
matter: Dragons won by 3 on ESPN and by 10 on API-Sports.

**What shipped.** `sports_check.CONFIRM_READS` (2): a score given another
way is kept as a doubt (`reads` 1, `readAt`) and read again only from a list
fetched on a later run, never the same cache. It agrees then: dropped and
counted agreed ("now agree" in the log). It differs again: a disagreement,
as before. `disagreements()` (the integrity check's reader) skips doubts.
The log names doubts ("sports check to read again:"). Entries written
before this (no `reads`, the three above) stand as they were. Tests in
`tests/test_sports_check.py`.

**Not changed.** Nothing regraded; the graded scores are ESPN's and stand.
No Card rule touched; `CARD_RULE` stays 14. Roll back with `CONFIRM_READS = 1`.

**Watch.** If confirmed disagreements keep showing ESPN right, the
cross-check is telling us about API-Sports, not the grades; worth a third
source before any score is ever changed.
