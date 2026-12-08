# Edge over the price, seventh run (8 Dec 2026)

**Result: no edge. No value-leg group rule.** Rejected a seventh time. Only this note shipped.

Method as 1 Dec: `tools/odds_edge_test.py` unchanged (football-data.co.uk average prices; fit 2025-26, 12,510 legs; check 2026-27, 4,476 legs, up from 4,182), bootstrap of mean(hit - fair chance), 2,000 resamples, seed 1, football only, never `record.json`, no price enters a model. Gap = landed minus the bookmakers' fair chance, points.

| Cell | Fit n | Fit gap | p(<=0) | Check n | Check gap | p(<=0) |
|---|---|---|---|---|---|---|
| Model above fair by 2+ | 4,120 | -1.5 | 0.99 | 1,766 | -1.6 | 0.95 |
| 4+ | 2,555 | -2.1 | 0.99 | 1,154 | -1.4 | 0.87 |
| 6+ | 1,555 | -1.5 | 0.90 | 757 | -1.1 | 0.77 |
| 4+, price under 2.0 | 355 | -2.2 | 0.81 | 71 | -0.1 | 0.49 |
| 4+, price 2.0-4.0 | 1,342 | -2.5 | 0.98 | 467 | -1.0 | 0.68 |
| 4+, price 4.0+ | 858 | -1.2 | 0.84 | 616 | -1.8 | 0.91 |
| 4+, home | 1,255 | -2.9 | 0.99 | 469 | -0.1 | 0.53 |
| 4+, draw | 364 | +1.6 | 0.25 | 332 | -2.3 | 0.86 |
| 4+, away | 936 | -2.3 | 0.96 | 353 | -2.2 | 0.86 |
| 4+, model 65%+ | 157 | +0.1 | 0.48 | 25 | +12.9 | 0.08 |
| Control: model 4+ below fair | 2,353 | +2.3 | 0.01 | 1,026 | +1.7 | 0.12 |

Reading: unchanged from 1 Dec. Legs the model rates above the price land below it on both seasons at 2, 4 and 6 points; no cell with 250+ legs is positive on both seasons; the control lands above fair. The only positive check cell (65%+) has 25 legs. Consistent with `claude/value-singles-2026-12-07.md` (bookmakers the better forecaster). The 5-point cap `MAX_ABOVE_BOOK` and the Card's value demand stand. Other sports: no free price history, so not testable.

Do not repeat before the check season passes ~8,000 legs or a free price history for another sport appears.
