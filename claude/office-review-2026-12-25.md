# Office review, 25 Dec 2026 (Luke, Chief of Staff)

Covers `RELEASES.md` from 11 to 25 Dec. A report by nature: no code or model change,
nothing fitted on the record (Rule 1). Follows `office-review-2026-12-18.md`.

## What the office shipped
- **Douglas's calls (24 Dec):** the Card stopped and the slip retired (`CARD_ON` False,
  `slip.RETIRED`; records kept in a Stopped section); the Daily List back in two tiers;
  one set of confidence filters (All / 70%+ / 80%+ / 90%+) and At a glance on every sport
  tab; the NBA rated at a blend of model and bookmakers' line ahead of the 250-game gate
  (`learn.EARLY`); row marks cut to the ones the record backs (Bookies and ⭐ at 5 points).
- **Emails:** the weekly record counts the picks actually sent, the morning email says how
  many picks the news check read, overnight starts carry their day.
- **Model, gated:** domestic cup ties now carry the gap between divisions
  (`DOMESTIC_STRETCH` 1.7; 255 unseen ties, -0.0349 log loss, p(worse) 0.007) and cup sides
  that changed division are rated on this season (log loss 1.0419 to 1.0200, p 0.04).
- **Data:** the desk-staleness warning, Poland / Switzerland / Romania results filled from
  API-Football while football-data lags, `match_af` refuses another league's fixture.
- **Checks (no change):** grading audit 25 Dec (football 53 of 53, US and college 48 of 49,
  tennis 93 of 93 consistent), weakest other sport, Card tennis legs, leg properties (ninth
  look), tennis surface (eighth look), Odds API tennis keys, own-band admission, pool replay
  (backlog #154, done three times).

## What it learned, including rejected tests
- **Card ended on the evidence:** rule 14 5 of 27 groups v 11.29 expected (z -2.47), 25.6
  units back on 54 staked. Daily 2x 14 of 39 v 16.49 (z -0.83); List card 3 of 9 v 4.47.
  Card legs land near quote (football 55 of 80 v 55.6; NBA 49 of 71 v 52.3), the groups do not.
- **Tennis on the Card:** 24 of 44 v 31.56 (z -2.57); at the 75% floor 12 of 18 (z -1.38),
  tripwire at 50 legs never reached.
- **Weakest sport:** tennis on quote at 60%+ (-0.4 pts). The college basketball neutral and
  NFL home shortfalls were all before the 28-29 Nov fixes (since: 55 of 73 v 53.0, 20 of 28
  v 19.9). Only NBA home remains (44 of 72 v 52.3, z -2.25), one day after the blend.
- **Rejected / unchanged:** tennis surface (no source; tournament map rejected 13 Oct),
  leg-property rules (under the 250 gate), 1.00-1.30 legs (`m7floor130`, p(worse) 0.258).

## Where accuracy stands (record files, read only)
- Football 20,838 graded: reads landed 68.1% v 66.6% quoted; log loss 1.0043.
- Daily List (300 graded in the top record block): 82.3% v 82.4% quoted. Reserve 1,005:
  67.9% v 68.3%. Both on quote.
- Data quality: API-Football Pro ends 2 Jan 2027 (renewal is Douglas's call, case in
  `claude/af-renewal-case-2026-12-18.md`); the Odds API fallback covers the core leagues.

## Three tasks for next week
1. **Susie (auditor): the NBA blend's first week.** Read every NBA game rated after 24 Dec:
   landed v the blend's number v the model's own, home picks separately (the one live gap,
   z -2.25). Report whether `learn.EARLY` should stay on; do not change it.
2. **Oscar (odds): the 2 Jan API-Football lapse.** Before the plan ends, list which price
   chips and Daily List "at Hill" lines depend on it, and the Odds API credits needed to
   keep core-league list picks priced; give Douglas a number for the renewal call.
3. **Theo (sports): Daily List tiers by sport since the 24 Dec split.** Check the list and
   reserve each land at their quote per sport on the first full week (z, n), and flag any
   sport 2 SE under on 50+ picks against the standing removal rule.
