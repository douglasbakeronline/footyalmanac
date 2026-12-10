# Card legs with the opposition priced 6 to 9: live v the seasons (10 Dec 2026)

Task (HQ planner, 9 Dec): live Card legs with the opposition priced 6 to 9
since 6 Nov, 10 of 17 landed (59%) v 12.2 expected (72% quoted), z -1.2. Do
`opp7` / `opp12` and the seasons agree? Live record used only to locate the gap
(Rule 1). Earlier reads of the neighbouring band: `card-opp-under6-live-2026-11-17.md`,
`card-opp-under6-reread-2026-12-04.md`.

## Read (`card-legs-history.json` legs of 7 Dec, football, model 60%+, 1.15-1.90; day-resampled p(landed <= model), 2,000 draws)

| band | season | legs | landed | model | ROI avg price | p |
|---|---|---|---|---|---|---|
| opp 6-9 | fit 2025-26 | 269 | 72.9% | 67.7% | +0.5% | 0.025 |
| opp 6-9 | check 2026-27 | 53 | 75.5% | 66.6% | +1.5% | 0.059 |
| opp 6-9 | pooled | 322 | 73.3% | 67.5% | +0.7% | 0.007 |
| opp 7-9 | pooled | 201 | 77.1% | 68.3% | +3.7% | 0.002 |
| opp 6-7 | fit / check | 103 / 18 | 68.9% / 55.6% | 66.6% / 64.5% | -1.2% / -22.7% | 0.27 / 0.85 |
| opp 9+ | pooled | 288 | 83.3% | 72.6% | +1.8% | 0.000 |
| opp 5-7 | pooled | 230 | 66.5% | 65.5% | -3.2% | 0.39 |

## Verdict

The live shortfall (17 legs) does not agree with either season: 6-9 legs land
5 to 9 points above the model in both, and 7-9 does best. Only the thin 6-7
slice (18 check legs) matches the live run. 17 live legs is far under any gate,
and a quarter of those legs are non-football with higher quotes.

No rule change. The Card reads no opposition floor in the model's rule beyond
the value demand, `m7opp5`/`m7opp9` are the registered variants (opp9 builds
almost nothing, `card-m7opp-2026-11-15.md`), and no ceiling or floor at 6-7
passes: lifting the floor to 7 would drop legs that landed above the model in
both seasons. Gate not met, nothing shipped.

Revisit when 6-9 football legs on the pool reach 100.
