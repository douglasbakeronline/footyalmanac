# The records quoted are of the picks shown (30 Dec 2026)

Douglas, shown that the headline (1,329 of 1,483, 90%) counted 527 list picks the page had left off, 518 of them won: "Yes always be true."

**Now:** every Daily List and reserve figure on the page counts only what the page showed, by the rule of the day (`daylist.was_left_off`: college basketball under 1.05 or unpriced from 11 Nov, Leave out from 23 Nov). List 811 of 956 (84.8%, quoted 85.6%); under today's bar 468 of 528; reserve 2,188 of 3,147. One source, `daylist.bar_record` (`was`, `now`, `reserve`, `shown`), read by the masthead, the lede, the tier headings, How it went and the Analysis table through `shownRecord`. Recent list results leave them out too (`build.left_off_page`).

**Limits.** From 11 to 27 Nov the page's floor read William Hill's price alone; the ledger's last price stands in. Without a ledger the page falls back to the flagged records.

**Not changed.** Flags, grades, `record.json`, the ledger, the by-sport-and-band table (every graded pick, as it says).

## Do picks land more often when the bookmakers agree?

The ledger, 10 Nov to 29 Dec, picks at 1.05+, no Leave out, the bookmakers' chance as 1 / price / 1.045:

| Rule | Won | A day |
|---|---|---|
| The list at today's bars | 269 of 312 (86.2%) | 6.2 |
| ... the bookmakers 80%+ too | 214 of 240 (89.2%) | 4.8 |
| ... the bookmakers under 80%, or no price | 55 of 72 (76.4%) | 1.4 |
| Model 80%+ and bookmakers 80%+, on the list or not | 381 of 429 (88.8%) | 8.6 |

Model and bookmakers 80%+ v today's bars: +2.6 points, 90% range -0.6 to +5.9, p(worse) 0.08; ahead in both halves. None returns a profit (-1.6% average). `tools/prime_seasons.py` now reads `agree80`, `doubt80`, `agree75` and one slip a day over five football seasons; its result is in the pull request's run. The list takes no bookmaker input by Douglas's standing decision (24 Dec), so nothing about which picks are listed changed here.
