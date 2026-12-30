# Card 2x gap read (30 Dec 2026, Jade, HQ planner task)

Task: "Card 2x groups 16/64 against 25.4 expected (z -2.4): check leg
correlation and whether the rules pick the riskiest leg that fits the price."

## Outcome: no code change

The Card is stopped (Douglas, 24 Dec 2026, `claude/card-stopped-2026-12-24.md`):
no session changes a Card constant or acts on a Card tripwire without asking
him. A rule fix would also have nothing to ship into, as `build_card` no longer
runs. So this is a note, not a change.

## What the record says (`groupings-record.json`, read only to locate the gap)

- Card groups 63 settled, 15 won v 24.0 expected, z -2.36 (the planner's 16 of
  64 is the same, one day later).
- Legs 189, 121 landed. By sport (landed v expected, z): football 50 v 53.9
  (-0.97), NBA 47 v 50.1 (-0.87), rugby 12 v 13.9 (-1.08), tennis 12 v 19.5
  (-3.45; at the 75% floor 10 v 12.7, -1.69).
- Every sport is under quote, none by two standard errors except tennis, which
  rule 10 / 14 already narrowed. The group shortfall (-9 wins) is the small
  per-leg shortfall (about -16 legs in 189) compounded over 2-3 leg groups, not
  one correlated cluster: no single sport or kind carries it.

## Why nothing here can be a gated fix

The pre-registered replays (`claude/card-builder-choice-2026-12-08.md`: chosen
legs 33 of 56 v 41.9 against the rule's other legs at the model's number;
`claude/card-builder-price-2026-12-18.md`: shortfall inside every cut of sport,
price, confidence and the model's lead; `claude/card-m7cap160-2026-11-18.md`,
`claude/card-comp3-*`, `claude/card-m7pickfair`/`maximin` notes) already tested
"riskiest leg that fits the price" (price caps, maximin, bookmaker-fair
choice) and the two-per-competition cap. None passed both football-data
seasons and the pool at p(worse) <= 0.30. Same-kick-off correlation has no
mechanism here: legs are different fixtures, and the competition cap `COMP_MAX`
already limits same-competition legs. No new idea was testable without the
Card running, so none was invented.

## For Douglas

The record's gap is leg-level calibration (the model's 60%+ Card legs land
about 4 to 5 points under quote), not group construction. That is the same
finding as the Daily List agreement work (`claude/list-agreement-2026-12-30.md`):
demand the bookmakers' agreement. Turning the Card back on with that condition
is his call.
