# The Daily List needs the bookmakers to agree, and a new Daily 2x (30 Dec 2026)

Douglas: "I don't think the accuracy is good enough ... we must be able to do better with picks or selecting daily card picks", then, shown the numbers below and that the first change reverses his rule that bookmakers' odds do not decide the list: "Yes".

## 1. The list (`agree.py`)

A pick lists when the model rates it 80%+ (`MODEL_MIN`), nothing the list excludes for blindness applies, and the bookmakers' average price less a 4.5% margin gives it 80%+ (`BOOK_MIN`; a price of about 1.196 or shorter). Every other clean pick is the reserve, marked "bookies under 80" or "no price yet". The model's number is untouched: a price decides the list, never a rating.

| | Agree | Do not |
|---|---|---|
| List picks at the 26 Dec bars, 10 Nov to 29 Dec | 214 of 240 (89.2%) | 55 of 72 (76.4%, unpriced included) |
| Football, five football-data seasons, model 80%+ | 176 of 198 (88.9%) | 126 of 164 (76.8%) |

The rule replaces the bars by sport (85/88/90%) with one 80% from each side. On the same ledger days that is 382 of 427 (89.5%, 8.5 a day) against 214 of 240 (89.2%, 4.8 a day) with the bars kept: the 187 picks it adds landed 89.8%. Over the whole record, shown picks that meet the rule: 437 of 491 (89.0%); every list pick shown, 811 of 956 (84.8%). It is not a profit: about -2% at the average price.

**How it runs.** Each pipeline writes `own` (the model's half) and settles its row at the last build's prices (the committed pool). `groupings.py` reads this build's prices and settles its legs; `agree.py` then settles today's archives and the page data before the ledger and the archive commit, and the closing rebuild reads the same prices. A started game keeps the flags it was published with. A failed price feed falls back to the pool's last price. Days further out than the prices reach (three) show reserve only.

**Kept.** College basketball under 1.05, unpriced or Leave out stays off the page (an unpriced 80%+ college pick waits off the reserve too). NO_LIST leagues, cups' own bars, 75% on the model's own number for a ranked international.

**Past days.** "Today's bar" is now "Today's rule" (`daylist.bar_now` `maxOdds`, `nowOn`), and it moves reserve picks up as well as list picks down.

## 2. The Daily 2x, rule 2 (`groupings.daily_group`, `DAILY_RULE`)

Football favourites the model also picks, 1.10 to 1.40, the other side 9.0+, in football-data's 20 divisions, strongest first by the average of the two chances, to 2x in six at most. Five seasons (`tools/prime_seasons.py`, `opp9 to2`): 71 of 143, +11.3% average, +22.6% best, ahead in four of five (worst -11%), about 29 a season. The best of sixteen shapes, so expect less. No slip on a day without one. Rule 1 finished at 17 of 43 settled (-12%), kept as `cardDailyV1`; `cardDaily` starts again. Read at 50 settled slips.

**Watch.** The list under 80% on 100+ picks; the days with no list pick; the 2x's first 50 slips. **Roll back:** `agree.ON = False` restores the bars; `git revert` for the rest.
