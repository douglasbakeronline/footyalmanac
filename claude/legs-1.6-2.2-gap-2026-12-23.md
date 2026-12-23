# Legs priced 1.6-2.2 land below their chance (23 Dec 2026)

Kofi (Value Analyst), unattended. Planner, 23 Dec: group legs at 1.60-2.20
since 19 Oct, 14 of 27 landed v 17.9 expected (66% quoted), z -1.6.

Already covered: `card-m7cap160-2026-11-18.md` (cap at 1.60 and `m7short`
behind live on both football-data seasons, pooled p(worse) 0.91),
`card-price-band-reread-2026-12-22.md` (1.60-1.90: 92 legs, 47 v 59.0, z -2.62,
a watch), `card-builder-price-2026-12-18.md`. The cap idea is rejected, so not
re-run.

## Which number is too high (results ledger, settled, 60%+ picks, first real price, 19 Oct on)

Raw implied chance is 1/price, so margin is still in it; the fair chance is
below it, which makes the price's shortfall smaller than shown.

| sport | picks | won | model expects | 1/price sum |
|---|---|---|---|---|
| all | 609 | 308 | 401.2 | 345.0 |
| football | 289 | 155 | 184.1 | 164.8 |
| college basketball | 201 | 95 | 138.8 | 112.5 |
| NBA | 30 | 13 | 19.4 | 17.3 |
| tennis | 27 | 8 | 17.4 | 15.1 |
| college football | 40 | 24 | 26.9 | 22.5 |
| NFL | 19 | 12 | 12.3 | 11.0 |

The model's number is the one that is too high at this price (308 landed v 401),
by far more than the bookmakers' (345 raw, about 330 once the margin is out).
Margin removal is not the fault: the price is closer to the truth than either
the model or the tested rate. Two thirds of the shortfall is college basketball
(95 v 138.8 model, 112.5 price), already under the learning loop's market
rating and the January re-read in `model-reevaluation-2026-11-28.md`. Football
is the model leading the price (155 v 184 model, 165 price), the known pattern
in `card-near-market-2026-12-07.md` and `value-singles-2026-12-07.md`.

## Decision

Findings only, gates not met: no history with prices for the college sports
(none on football-data), football's cap variants already failed, and fitting
on these rows would break Rule 1. No code change. `CARD_ODDS`, `CARD_RULE` 14,
the leg's min(tested, fair) chance and the page are unchanged.
