# Tennis ratings read how clearly a match was won (26 Dec 2026)

Douglas: "What other improvements can you make to the rating of sports tabs and also the daily list".

**What.** The Elo update is multiplied by 1 + strength x (winner's share of games - 0.58) / 0.1, between 0.3 and 2.0 (`tune_tennis.dominance`); 1.0 for a retirement or a missing score. Strength 0.5 men, 1.0 women. The number quoted takes the tour's `slope` on its log-odds (0.85, 0.95) in place of the old pull towards a coin flip (`build_tennis.live_number`). `tennis.json` was walked again on its own archive with its own constants (`tune_tennis.py --rerate`).

**Evidence** (`tools/tennis_dominance_eval.py`; chosen on 2023-25, judged on 2026):

| | 2023-25 | 2026 to June | since June | all 2026 | 85%+ in 2026 |
|---|---|---|---|---|---|
| Men, 0.5 | -0.0032 | -0.0011 (0.25) | -0.0019 (0.11) | -0.0015 (0.09) | 122/134 to 171/195 |
| Women, 1.0 | -0.0083 | -0.0037 (0.11) | -0.0040 (0.04) | -0.0039 (0.02) | 245/267 to 393/432 |

Women at 1.5 fitted 0.0002 better on 2023-25 and did less well on 2026; 1.0 was taken as the gentler. That choice was made with 2026 in view, so read its margin lightly. Men at 1.0 and 1.5 fail.

**Bars.** Men 88%: at 85% the best of three landed 87% on 2023-25 and 30 of 39 since June. At 88%+ men land 92%, 69 of 73, 39 of 43. Women stay at 85%: 90%, 91%, 91%.

**College football** is back on the list at 90% on its points rating: 62 of 66 and 90 of 94 replayed, 56 of 60 this season. At 85% this season 119 of 135. Its live 90%+ calls (24 of 27) are the old rating's.

**Football, second round** (`tools/shots_rating_eval.py`, CI): pulls, home advantage, form, rho, blend and an older third season. The best (older season 0.5, blend 8) gains 0.0008 on the check season but 0.00035 pooled over the fit seasons, under the 0.0005 bar. Left out.
