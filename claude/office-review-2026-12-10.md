# Office review, 10 Dec 2026 (Luke, Chief of Staff)

Covers `RELEASES.md` from 3 to 10 Dec. A report by nature: no code or model change,
nothing fitted on the record (Rule 1). Follows `office-review-2026-12-03.md`.

## What the office shipped
- **Learning loop (9 Dec, Douglas):** `learn.py` and the Elo sports' weekly refit; college
  basketball now rated from the bookmakers' line, football and tennis learnt and reported only.
- **Card tooling:** the Card replayed as the page holds it (`card_hold_replay`), variants read
  held, lead split into sat-out days and own groups, publish drift, withdrawn-group margin and
  push, `m7pickfair` / `m7pickhalf` / `m7floor130` / `m7near5` / `m7near10` pre-registered with
  decisions-table rows. No Card constant changed (`CARD_RULE` 14).
- **Slips:** no leg under 1.10 in any slip (6 Dec, Douglas).
- **Context check:** commits to banker, doubt or avoid; the desk reads 70%+ list picks on the
  plan; unreadable replies fixed; context-only legs (no tested rate) now read (10 Dec).
- **Board and pricing:** postponed-played-late fill, brought-forward games confirmed by two
  sources, Odds API guessed keys read from the free event list first, Pinnacle misses named,
  Ham-Kam spelling, ESPN-beside text on refused moves.
- **Data:** tennis name matching (14 players, unmatched results 51 to 11 ATP, 166 to 79 WTA),
  football's unrated sides named in the build log, tennis off-season published as empty.
- **Checks:** grading audit 10 Dec (265 football, 137 US/college results vs ESPN, 0 disagree).

## What it learned, including rejected tests
- **Value singles (Tony Bloom's rule):** 5,409 football bets, 1,349 won v 1,796 expected,
  -12.1% a bet; bookmakers beat the model on log loss (0.9756 v 1.0005). Rejected.
- **Odds edge, 7th run; leg properties, 7th look; football 50-55% band, 4th flag; weakest
  sport (college basketball neutral/away):** no change.
- **1.30 floor (`m7floor130`):** ahead on both football-data seasons by sign, 1 of 2 at the
  gate, 69 legs. Not adopted. `m7pickfair` behind on the fit season.
- **Card publish drift:** 51 of 86 published legs landed v the model's 62.9 (z -2.94); the
  shortfall is the model's lead over the price, not catching legs late.
- **Opposition 6 to 9:** landed above the model on the seasons (73.3% v 67.5%, 322 legs);
  gate not met for a rule change.
- **Card tennis:** 11 of 17 at the 75% floor v 13.5 (z -1.51); the ledger's tennis 75%+
  picks are on quote (95 of 111 v 92.3). Small-sample selection; tripwire stands.

## Where accuracy stands (read only, 10 Dec)
- Football 18,413 graded: reads landed 67.9% v 66.6% quoted; log loss 1.0067.
- Daily List 265 picks, 80.8% won v 82.2% quoted (z about -0.6); reserve 856, 67.4% v 68.3%.
- Cards (`groupings-record.json`): **live rule 14: 18 groups, 2 won v 7.4 expected
  (z -2.61), 10.06 units back on 36 staked**; Daily 2x 23 groups, 7 won v 9.3 (z -0.98),
  17.29 on 23; List card 7 groups, 3 won v 3.4, 6.88 on 7.
- Card legs by sport: football 47 of 71 v 49.3 (z -0.59), NBA 42 of 61 v 44.6, tennis 23 of
  43 v 30.7 (z -2.64; at the floor 11 of 17, tripwire needs 50 legs), rugby 7 of 11.
- Data quality: API-Football's lapse still the main source of unpriced football legs and
  nominal kick-offs; coverage fixes are in, the renewal remains Douglas's call.

Rule 14 is the figure to watch: legs land close to quote (31 of 54), but 2 of 18 groups is
the worst z yet. It is far under the gate (100+ legs for any rule change) and the pool
replay says the shortfall sits in the model's lead over the price, not the build.

## Three tasks for next week
1. **Kofi (value): rule 14 at its worst z.** Read 2 of 18 groups against the held replay
   and `rule13` / `rule12` at first and last price; say plainly whether anything beyond
   small-sample luck shows. No rule change without p(worse) 0.30 or under on 100+ legs;
   otherwise put the numbers to Douglas.
2. **Oscar (odds): API-Football renewal case.** Count core-league Card legs unpriced within
   24h and Odds API credits spent since 30 Nov (`oddsApiFootball`, `carried`, "Card
   unpriced" lines), and bring a renew-or-not number to Douglas.
3. **Ben (ratings): the learning loop's first live week.** Check `learning.json` against
   college basketball's rated-from-line picks (landed v quoted, `model` beside `rated`) and
   that football's report-only passes do not drift; flag any family whose gate flips.
