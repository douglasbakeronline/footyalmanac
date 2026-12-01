# Lopsided: a filter for the Card's best-tested football rule (1 Dec 2026)

Douglas, 1 Dec 2026, asked which rule beats everything else in returns and
shown the answer (the Card 2x from football picks whose opponent is priced
5.0 or longer): "Is it possible to add a filter tab for this somewhere on
site so I can see what daily fixtures are included in this rule?"

## What it is

**Lopsided**, a third on/off button at the end of the Daily List's Sport row,
after Prime and Upset watch, and a Show option on the Football tab after Edge.
It keeps the football picks the Card's own leg rule takes with the opposition
at 5.0 or longer:

- a core league (no wider league, cup or international);
- the model's pick priced 1.15 to 1.90 by a bookmaker (`CARD_ODDS`; an
  estimate is not a price);
- the model at 60%+ (`CARD_FAIR_MIN`) and at or above the bookmakers' fair
  chance (the value demand, `CARD_MODEL_EDGE` 0.0);
- the other side priced 5.0 or longer;
- nothing the Daily List leaves out as a blind spot (`CLEAN_WHY`).

That is the replay variant `m7opp5`, which was `CARD_RULE` 12 for a day
(16 Nov). The name is the one `card_legs_history.lopsided` already gives the
opposition-price read: a favourite in a lopsided market.

## Why this rule

`card-m7opp-2026-11-15.md`: on five football-data seasons the Card 2x under
this rule won 73 of 150 groups (62.8 expected), +17.5% at the average price,
against 73 of 162 and +9.6% for the same Card without the opposition test;
ahead in all five seasons, p(worse) 0.014 on 450 legs. By season +36.2%,
-32.3%, +6.8%, +29.8%. It is the highest tested return on file. The
30 Nov review still has it waiting on the pool (42 legs of the 100 its gate
asks for, `card-review-2026-11-30.md`), so it is not the live rule, and
this filter does not make it one.

## How it is built

- `groupings.lopsided(l)`: `model_fault` under `LOPSIDED_PATCH`
  (`CARD_MODEL_EDGE` 0.0, `CARD_CORE_ONLY` True, `CARD_MODEL_OPP_MIN`
  football 5.0), through `fault_under`, so the three constants that define
  the rule are pinned whatever the live Card runs. Football only. A leg
  missing anything the rule reads is not known to pass.
- `board_prices` marks a passing game's price entry `lop: 1`
  (`groupings-data.js` `prices`). `past_prices` does the same for a game
  started today or yesterday, reading the pool row at its first real price
  (`_pool_priced`).
- `index.html`: `LOPSIDED`, `lopsidedOk(it)` (reads the mark and the picked
  side, hoisted functions only), `lopsidedWhat()` for the wording. The page
  never rebuilds the rule.
- Daily List (`FVIEWS.list.show`, `keepIt`): with the filter on, a list or
  reserve pick shows when it carries the mark **whatever the Confidence
  filter says**: most qualifying picks sit at 60 to 75%, under the default
  70%+. The button's count is the week's picks that qualify; the note under
  the bar says what the rule is and what its replay returned.
- Football tab (`FVIEWS.fixtures.show`, `fbShowOk`, `showN`): every fixture
  with the mark, which also reaches a pick at 60 to 62% that is under the
  reserve's bar. Started games are left out under it, as under Edge only.
- The paragraph under "How the list works".

## What it is not

- Not a card and not a rule change. `CARD_RULE` stays 14; no group is built
  from it; nothing is graded from it. The Card with this rule is still the
  `m7opp5` replay in the nightly review.
- Not a singles tip. The evidence is for groups of three paying about 2x,
  with one losing season in four. The page says so.
- Not on days before yesterday: the mark is written for games this build
  prices and for yesterday's and today's started games.

## Limits

- A pick needs a real bookmaker price and an opposition price to qualify.
  While API-Football's plan is lapsed (`af-plan-lapse-2026-12-01.md`) few
  football games are priced, so the filter will show little until it is back.
- The Daily List shows list and reserve picks only; a qualifying pick under
  the reserve's bar is on the Football tab.

## Checked

`tests/test_lopsided.py` (the rule's edges, pinned against the live
constants, the replayed variant's floor, the page's numbers held to the
build's, both pages offering it). Headless Chrome at 1280 and 400 wide on a
local build with six marked fixtures: no page errors, no sideways scroll;
the button sits after Upset watch, a 66% and a 69% reserve pick show under
the default 70%+ band, Clear filters takes it off, `#list?show=lopsided` and
`#fixtures?show=lopsided` open it.

## Roll back

`git revert` the merge. Or take `"lopsided"` out of `FVIEWS.list.show` and
`FVIEWS.fixtures.show`: the buttons go and the mark is ignored.
