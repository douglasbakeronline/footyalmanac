# Card legs with the opposition under 6: second read (4 Dec 2026)

Task (HQ planner, 4 Dec): live Card legs with the opposition priced under 6
since 6 Nov, 36 of 55 landed (65%) v 40.2 expected (73% quoted), z -1.3. Do
`opp7` / `opp12` and the seasons agree? Live record used only to locate the
gap (Rule 1). First read: `claude/card-opp-under6-live-2026-11-17.md` (then 18
of 21, z +1.3; the gap has since flipped sign).

## Read (`card-legs-history.json` at 30 Nov: football, model 60%+, 1.15-1.90; day-resampled p(landed <= model), 2,000 draws)

| band | season | legs | landed | model | ROI avg price | p |
|---|---|---|---|---|---|---|
| opp < 6 | fit 2025-26 | 81 | 63.0% | 64.9% | -6.4% | 0.65 |
| opp < 6 | check 2026-27 | 29 | 72.4% | 64.3% | +7.5% | 0.18 |
| opp < 6 | pooled | 110 | 65.5% | 64.7% | -2.8% | 0.44 |
| opp 6-9 | pooled | 323 | 73.1% | 67.5% | +0.4% | 0.01 |
| opp 9+ | pooled | 286 | 83.2% | 72.7% | +1.7% | 0.00 |
| opp 5-7 | pooled | 229 | 66.4% | 65.6% | -3.4% | 0.41 |

Core and all leagues read the same (the replay's legs are core).

## Verdict

The live shortfall agrees with last season's history, not with this one so
far: under-6 legs land exactly on the model's number (65.5% v 64.7%, no
surplus) and lose 2.8% at price, while every band from 6 up lands 5 to 10
points above the model. The weakness of the under-6 band is a missing
surplus, not a deficit: the model's own number is right there (z -1.3 on live
is mostly the non-football legs, whose quotes run higher). So the live legs
agree with the fit season; the check season's 29 legs (+7.5%) do not.

No rule change. The Card's live rule (14) is rule 8's constants; the value
demand already keeps most under-6 legs off. The pre-registered `m7opp5`
(floor 5.0) pooled v live is not ahead (49 groups +13.1% v 55 groups +16.5%,
`cardM7Pooled`), and a floor at 7 or 9 builds too few groups (`m7opp9` 1 in a
season, `claude/card-m7opp-2026-11-15.md`). No `opp12` variant exists and one
would build fewer than `m7opp9`. Nothing under the 100-leg gate on the pool
differs from live. Gate status: not met, nothing shipped.

Revisit when under-6 football legs on the pool reach 100.
