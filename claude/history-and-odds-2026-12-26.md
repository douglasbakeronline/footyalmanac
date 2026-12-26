# Past days under today's bar, and the odds that were recorded (26 Dec 2026)

Douglas: "With the recent change, can you update all historic data visualisation graphs"; then "I need to see the odds that were recorded for all fixtures that have completed".

**The bar.** `daylist.bar_now` writes today's bars from the board files as `barNow`; `bar_record` tallies every graded list pick both ways as `barRecord` (1,274 of 1,429 as published, 928 of 997 that clear today's bar). `index.html` `underBar` moves a past list pick whose published number would not clear today's bar to the reserve, marked "List then", in `glancePast` and `listReviewDays`; every past-day chart, ribbon count and tile reads those two. It only ever takes picks off the list: nothing is promoted, regraded or given a new number. The switch is `HIST_BAR` (localStorage `almanacBar`); both totals always show. Days from 26 Dec are drawn as they stand.

By sport and band, and Where to trust the model, hold no bar and are unchanged. The per-sport boards and the emails stay as published.

**The odds.** `od` on past, played and back rows: William Hill's and the average at the last read before the start, the best and its book, the first average. How it went reads `days/odds.js` (18 days, fetched with the record files). 9,509 of 11,411 finished games since 10 Nov have a price; before then far fewer. A game without one says "No odds recorded"; never an estimate. 1.00 is a real reading: a bookmaker offering no return on a college mismatch.

**Analysis.** The Daily List by sport (live, from `barRecord`) and the shots chart (fixed figures from `tools/shots_rating_eval.py`; change them only with a new run).
