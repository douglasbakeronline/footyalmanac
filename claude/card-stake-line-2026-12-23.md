# The Bets page stake line: still not built (23 Dec 2026)

Kofi (Value Analyst), HQ task `hq-card-stake`, set again by the planner on 23 Dec.
Follows `card-stake-line-2026-11-10.md` and `card-stake-line-2026-11-18.md`, whose
build condition was: the pool replay (`tools/card_replay.py`, real prices, every
sport) holds 100+ groups of the current rule. Re-checked by running
`tools/card_replay.py --json` and `tools/staking.py` on the committed archive
(nothing written).

## Numbers today

- Pool replay, live rule (rule 14, 19 Nov to 22 Dec): **44 groups**, 17 won v 18.9
  expected (0.90), 0.43 groups a day. Gate: 100. At that rate about 130 more days.
- At the page's stakes (2 units a 2x), from those 44 groups: a season at the
  pool's rate (156 groups) has a 95%-worst drawdown of 77 units (bankroll 154);
  a month (13 groups) 17.7 units (bankroll 36); median season profit -17 units.
- Football-data replay (`card-legs-history.json`, superseded football-only
  shape): 81 groups, 35 won v 33.0; season of 40 groups 28 units drawdown
  (bankroll 57). Not the Card the page builds (tennis, NBA, rugby legs).
- Live record (read only, Rule 1, only to locate the gap): 71 groups, 19 won v
  26.3 expected; its 304-group season drawdown reads 255 units. Not used.

## Decision

No page line, no code change (Rule 10). Replay and pool disagree by a factor of
two to three on the season's bankroll (57 v 154 units) and the pool has 44 groups;
a "unit = bankroll / N" line would state precision the evidence does not carry,
and it is meant to protect people's money. `tools/staking.py` already prints the
month and season bankroll in the nightly Card review. Build the line when the
pool replay holds 100+ groups of the live rule: `units = ceil(2 x p95 season
drawdown)`, the stated bankroll divided by it. Do not reassign before then.

Not changed: `CARD_STAKE`, `CARD_RULE`, `tools/staking.py`, any record, the page.
