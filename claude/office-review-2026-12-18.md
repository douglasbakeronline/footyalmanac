# Office review, 18 Dec 2026 (Luke, Chief of Staff)

Covers `RELEASES.md` from 10 to 18 Dec. A report by nature: no code or model change,
nothing fitted on the record (Rule 1). Follows `office-review-2026-12-10.md`.

## What the office shipped
- **Board and data:** League One / Two 2025-26 priors fixed (openfootball's wrong rounds,
  `PRIOR_FILL_BREAK` on), Austria's prior filled, finished seasons filled from football-data,
  Switzerland, Poland and Romania back on the board (comma-separated next-round file), cup
  sides found in their division's table, API-Football matches kept to the game's own league
  (eight wrong "scored another way" entries on 17 Dec), unrated sides named with a reason.
- **Card tooling, no rule change (`CARD_RULE` 14):** `holdpub` row (the Card as first
  published), builder row read against the price, five-season read of every rule 7 variant,
  value-miss wording, withdrawn-group settling from untimed ledger rows, the nightly review
  fitted under GitHub's 65,536-character limit and sped up (tests 314 s to 73 s).
- **Pricing:** Pinnacle miss reads kept to the leg's sport; Est price chip on unpriced rows.
- **Calls:** a context "doubt" is no longer Not for slips (34 of 45 landed v 80%; avoids
  still are). Deploy runs now build on the tip of main (4 of 100 builds had overlaid stale
  archive files).
- **Checks:** grading audit 18 Dec, 283 results vs ESPN, one real difference, none wrong.

## What it learned, including rejected tests
- **Five football-data seasons:** `m7opp5` the only variant ahead on the long run (4 of 5,
  +0.09 units a day, p(worse) 0.041, 606 legs) but short of the gate on the fit season
  (p 0.37) and the pool (84 legs). `ladder` and `pay3` lead only by staking more.
- **Builder row:** chosen legs 40 of 69 v the model's 51.7 (z -3.28) and the price's 49.6
  (z -2.59); the rule's other legs on both. Not a leg-choice feature; a hold variant is the
  next lever.
- **`holdpub`:** held 6 of 25 v 10.27 expected, record 2 of 18 v 7.38 over 26 Nov to 17 Dec;
  p(worse) 0.27 on 14 days. Due at 30 settled held groups.
- **Star at 85%:** ahead on both spans but the stars it drops land as quoted; keep the star.
- **Rejected / no change:** football 50-55% band (fifth read), Card tennis legs (12 of 18 at
  the floor v 14.35, z -1.38), 1.30-1.60 legs, backlog #154 (pool replay) already built.

## Where accuracy stands (read only, 18 Dec)
- Football 19,772 graded: reads landed 68.0% v 66.6% quoted; log loss 1.005.
- Cards (`groupings-record.json`): **rule 14: 21 groups, 3 won v 8.6 expected (z -2.51),
  16.18 units back on 42 staked**; Daily 2x 31 groups, 9 won v 12.7 (z -1.37), 21.12 on 31;
  List card 8 groups, 3 won v 3.9, 6.88 on 8; withdrawn since 26 Nov 8 of 21 v 8.55.
- Card legs by sport: football 50 of 74 v 51.3 (z -0.32), NBA 45 of 66 v 48.4, tennis 24 of 44
  v 31.6 (z -2.57; at the floor 12 of 18, tripwire needs 50), rugby 7 of 11.
- Data quality: API-Football's lapse (Pro back to 2 Jan 2027) is still the main cause of
  unpriced football legs; the Odds API fallback and carried prices cover the core.

Legs land near quote (38 of 63 on rule 14), the groups do not (3 of 21). Every read so far
puts the shortfall in the model's lead over the price, not in the build, and every variant
is under the 100-leg gate. Honest position: small-sample bad luck is not excluded, and no
rule change is justified.

## Three tasks for next week
1. **Kofi (value): pre-register the hold variant the builder row points to.** Chosen legs
   sit under both the model and the price; build one hold-or-skip variant (a leg whose first
   price is under the model's by a stated margin), read it on the pool and five football-data
   seasons with the full gate. Report even if it fails.
2. **Oscar (odds): API-Football renewal case for 2 Jan.** Count core-league Card legs
   unpriced within 24h, Odds API credits spent and `carried` copies since 30 Nov, and give
   Douglas a renew-or-not number before the Pro plan ends.
3. **Susie (auditor): first live read of the prior fills.** Check League One / Two and
   Austrian ratings against ESPN results since 13 Dec (landed v quoted, unrated count) and
   that no "PRIOR ... incomplete" refusal recurs; flag any league whose fill flips.
