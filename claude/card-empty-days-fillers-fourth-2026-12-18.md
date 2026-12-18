# Empty Card days, fillers asked a fourth time (18 Dec 2026)

Planner task (17 Dec): 19 of 46 days since 29 Oct had no full-rule group (the
named ones: 7, 9, 10, 11, 12, 15, 16, 17 Dec); test opp7, short and a
Championship-tier filler.

## Why nothing ships

Same answer as `card-fillers-2026-11-10.md`, `card-fillers-closed-2026-11-17.md`,
`card-empty-days-fillers-again-2026-11-20.md` and `-third-2026-11-27.md`, with
the page's own log read for the December days (`groupings-archive/card-short.json`):

- The reason is `few` on almost every empty day: 0 to 2 picks clear of the rule
  (10 Dec none or Rockets and Knicks; 12 Dec Hertha 1.33 and Heerenveen 1.68, one
  `long`; 14 Dec Benfica and Besiktas; 15 Dec none or Spurs and Trail Blazers;
  17 Dec Al Ittihad alone at 1.47 / 63%; 21 Dec so far none or Craiova alone). A
  2x needs three picks. A filler would have to admit picks the rule refuses, not
  loosen a price or opposition line on picks that are already clear.
- `opp7` and `short` are not fillers: both are stricter than live, so they can
  only remove groups. `m7opp7` is registered and read (`card-m7opp7-2026-12-12.md`,
  `card-five-seasons-variants-2026-12-17.md`: behind on the pool, 4 of 5
  football-data seasons ahead only by sitting out). `m7short` and `m7cap160` are
  behind live on both football-data seasons.
- The Championship tier is already inside the Card's pool; rule 14 is core
  leagues only by the owner's call (19 Nov). `m7wide` (more groups, lower return)
  and `m7legs2` (two-pick groups, -18% on football-data) are the replayed ways to
  fill days and both lose return.
- The empty-day filler is off by the owner's call (11 Nov: "the groups must win at
  all costs"; `CARD_FILLER` False). The wider-rule filler the page had ran 2 of 12
  against 4.14 expected.

No new variant was built, so no gate was run. Nothing is fitted on record.json.

## Decision

Documentation only, no code change, gates n/a. Empty days are what rule 14 was
chosen to do; if Douglas wants more groups the levers are his (`m7wide`, `m7legs2`,
the filler back on), each with the return it costs in the notes above.
