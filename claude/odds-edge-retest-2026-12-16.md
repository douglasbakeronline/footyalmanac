# Edge over the price, eighth run (16 Dec 2026)

**Result: no edge. No value-leg group rule.** Rejected an eighth time. Only this note shipped.

Method: `tools/odds_edge_test.py` unchanged (football-data.co.uk average prices, football only, never `record.json`, no price enters a model), then a bootstrap of mean(hit - fair chance), 2,000 resamples, seed 1. This run's pull had 19,662 fit legs and 4,785 check legs (the 8 Dec note read 12,510 and 4,476: the fit season's file set is larger today, so fit n differs from earlier notes; check is the current season). Gap = landed minus the bookmakers' fair chance, points.

| Cell | Fit n | Fit gap | p(<=0) | Check n | Check gap | p(<=0) |
|---|---|---|---|---|---|---|
| Model above fair by 2+ | 6,393 | -0.8 | 0.93 | 1,864 | -1.0 | 0.84 |
| 4+ | 3,902 | -1.2 | 0.95 | 1,180 | -1.6 | 0.91 |
| 6+ | 2,429 | -1.9 | 0.99 | 765 | -1.4 | 0.83 |
| 4+, price under 2.0 | 588 | +2.4 | 0.11 | 79 | +0.5 | 0.48 |
| 4+, price 2.0-4.0 | 2,152 | -1.9 | 0.97 | 487 | -2.0 | 0.84 |
| 4+, price 4.0+ | 1,162 | -1.6 | 0.93 | 614 | -1.6 | 0.86 |
| 4+, home | 1,967 | -1.0 | 0.84 | 501 | -0.4 | 0.59 |
| 4+, draw | 492 | +1.8 | 0.17 | 317 | -3.2 | 0.95 |
| 4+, away | 1,443 | -2.3 | 0.98 | 362 | -2.0 | 0.83 |
| 4+, model 65%+ | 242 | +3.1 | 0.15 | 23 | +13.5 | 0.07 |
| Control: model 4+ below fair | 3,707 | +2.4 | 0.00 | 1,069 | +1.3 | 0.18 |

Reading: the same as the seven earlier runs. Legs the model rates above the price land below it at 2, 4 and 6 points on both seasons. The only cells positive on both seasons are "4+ under 2.0" (79 check legs, +0.5, p 0.48) and "model 65%+" (23 check legs), both far under the 250-leg floor and neither near the p <= 0.30 gate. The control (model below the price) lands above fair. Consistent with `claude/value-singles-2026-12-07.md`. `MAX_ABOVE_BOOK` and the Card's value demand stand. Other sports: no free price history.

Do not repeat before the check season passes about 8,000 legs or a free price history for another sport appears.
