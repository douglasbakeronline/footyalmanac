# Edge over the price, sixth run (1 Dec 2026)

**Result: no edge. No value-leg group rule.** Rejected a sixth time. Gates failed; only this note shipped.

Method as 24 Nov: `tools/odds_edge_test.py` unchanged (football-data.co.uk average prices; fit 2025-26, 12,510 legs; check 2026-27, 4,182 legs, up from 3,861), bootstrap of mean(hit - fair chance), 2,000 resamples, seed 1. Football only. Never `record.json`; no price enters a model. Gap = landed minus the bookmakers' fair chance, points.

| Cell | Fit n | Fit gap | p(<=0) | Check n | Check gap | p(<=0) |
|---|---|---|---|---|---|---|
| Model above fair by 2+ | 4,120 | -1.5 | 0.99 | 1,647 | -1.6 | 0.94 |
| 4+ | 2,555 | -2.1 | 0.99 | 1,087 | -1.5 | 0.90 |
| 6+ | 1,555 | -1.5 | 0.90 | 720 | -0.8 | 0.70 |
| 4+, price under 2.0 | 355 | -2.2 | 0.80 | 61 | +0.4 | 0.47 |
| 4+, price 2.0-4.0 | 1,342 | -2.5 | 0.98 | 441 | -0.6 | 0.60 |
| 4+, price 4.0+ | 858 | -1.2 | 0.84 | 585 | -2.3 | 0.95 |
| 4+, model 65%+ | 157 | +0.1 | 0.47 | 22 | +14.0 | 0.08 |
| 4+, home | 1,255 | -2.9 | 0.99 | 443 | +0.2 | 0.46 |
| 4+, draw | 364 | +1.6 | 0.25 | 310 | -3.1 | 0.94 |
| 4+, away | 936 | -2.3 | 0.96 | 334 | -2.3 | 0.87 |
| Control: model 4+ below fair | 2,353 | +2.3 | 0.01 | 956 | +2.0 | 0.10 |

Reading: legs the model rates above the price land below it on both seasons (6+ nearly level on check, still negative); no cell with 250+ legs is positive on both seasons. The control (model below the price) again lands above fair. The 5-point cap `MAX_ABOVE_BOOK` stays.

Do not repeat before the check season passes ~8,000 legs or a free price history for another sport appears.
