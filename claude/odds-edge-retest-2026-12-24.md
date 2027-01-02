# Edge over the price, ninth run (24 Dec 2026)

**Result: no edge. No value-leg group rule.** Rejected a ninth time. Only this note shipped.

Method: `tools/odds_edge_test.py` unchanged (football-data.co.uk average prices, football only, never `record.json`, no price enters a model), then a bootstrap of mean(hit - fair chance), 2,000 resamples, seed 1. 19,662 fit legs, 5,067 check legs. Gap = landed minus the bookmakers' fair chance, points.

| Cell | Fit n | Fit gap | p(<=0) | Check n | Check gap | p(<=0) |
|---|---|---|---|---|---|---|
| Model above fair by 2+ | 6,393 | -0.8 | 0.93 | 1,971 | -1.1 | 0.88 |
| 4+ | 3,902 | -1.2 | 0.95 | 1,237 | -2.0 | 0.96 |
| 6+ | 2,429 | -1.9 | 0.99 | 799 | -1.8 | 0.89 |
| 4+, price under 2.0 | 588 | +2.4 | 0.11 | 87 | -1.1 | 0.59 |
| 4+, price 2.0-4.0 | 2,152 | -1.9 | 0.97 | 515 | -2.4 | 0.88 |
| 4+, price 4.0+ | 1,162 | -1.6 | 0.93 | 635 | -1.9 | 0.92 |
| 4+, home | 1,967 | -1.0 | 0.84 | 527 | -1.1 | 0.72 |
| 4+, draw | 492 | +1.8 | 0.17 | 329 | -3.2 | 0.93 |
| 4+, away | 1,443 | -2.3 | 0.98 | 381 | -2.3 | 0.89 |
| 4+, model 65%+ | 242 | +3.1 | 0.15 | 25 | +14.8 | 0.04 |
| Control: model 4+ below fair | 3,707 | +2.4 | 0.00 | 1,129 | +1.7 | 0.12 |

Reading: unchanged from the eight earlier runs. Every general cell is negative on both seasons. The only cell positive on both is "model 65%+" with 25 check legs, far under the 250-leg floor. The control lands above fair. Consistent with `claude/value-singles-2026-12-07.md`. `MAX_ABOVE_BOOK` and the Card's value demand stand (the Card is stopped anyway, 24 Dec 2026). Other sports: no free price history.

The 16 Dec note said not to repeat before the check season passes about 8,000 legs (it is at 5,067); this run was the assigned task and added nothing. Do not repeat until that, or until a free price history for another sport appears.
