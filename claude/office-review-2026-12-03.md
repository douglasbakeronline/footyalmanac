# Office review, 3 Dec 2026 (Luke, Chief of Staff)

Covers `RELEASES.md` from 26 Nov to 3 Dec. A report by nature: no code or model
change, nothing fitted on the record (Rule 1). Follows `office-review-2026-11-26.md`.

## What the office shipped
- **Card:** the 30 Nov review ran (`claude/card-review-2026-11-30.md`): rule 14 stays;
  decisions-table rows for `comp3`, `pay15`, price band, lead time, Bookies mark.
- **Football pricing through the API-Football lapse (30 Nov):** plan named in the build
  (`af_status`), free-tier pacing, a reserve of calls for Card-first legs, carried
  price copies marked, The Odds API as fallback (untimed legs, country keys), and
  "not asked" log lines.
- **Board correctness:** best-of-three series dropped once decided (MLS); games moved by
  TV picks confirmed by two sources (`confirm_moves`); games brought forward from a later
  round (Real Sociedad v Real Madrid) reach the board.
- **Site:** Upset watch, Lopsided and Prime filters on the Daily List; 28 days of past
  days on every sport tab; Edge opponent fixed in the emails and on the Mailer tab.
- **Checks:** US sports and rugby results cross-checked against API-Sports; a grading
  audit (3 Dec) and a test for unplayed games.
- **Model:** college sports' summer pull, early K, rugby club home advantage (30 Nov).

## What it learned, including rejected tests
- **Prime** over five football-data seasons: 270 of 326, -2.5% at the average price,
  -0.4% at best: does not hold as a card, chip only. The opposition at 9+ alone did
  better (+3.7% at best, ahead in all five), advisory.
- **Edge over the price (6th run), leg properties (6th), football 50-55% band (3rd),
  weakest other sport (re-read):** no change. NFL home picks (z -1.9) wait for the
  Super Bowl, college basketball neutral court already refitted.
- **Colombia Primera B and Serie D Girone C:** cannot be tested without history or an
  API key in the unattended run; no change.
- **Odds API country keys (first read):** every unmapped key is a cup or UEFA
  competition, so it prices nothing; API-Football's renewal is the lever.
- **Grading audit:** 16,933 football, 2,579 sports, 1,556 tennis rows, no wrong result,
  duplicate or tied game graded; API-Sports cross-check 27 agree, 0 disagree.

## Where accuracy stands (read only, 3 Dec)
- Football 16,933 graded: reads landed 67.9% v 66.7% quoted; log loss 1.0066.
- Daily List 247 picks, 81.0% won v 82.0% quoted; reserve 782, 67.8% v 68.3%.
- Cards (`groupings-record.json`): live rule 14 12 groups, 2 won (z -1.7), 10.06 units
  back on 24 staked; Daily 2x 16 groups, 5 won v 6.05 expected, 12.9 on 16; List card
  4 groups, 2 won, 4.52 on 4.
- Card legs by sport: football 43 of 62 (z +0.04), NBA 41 of 58 (z -0.38), tennis 23 of
  42 (z -2.38; at the 75% floor 11 of 16, z -1.04, tripwire needs 50).
- Data quality: the live risk is the API-Football free tier (100 calls a day), which
  leaves football legs unpriced and kick-offs nominal in openfootball leagues.

## Three tasks for next week
1. **Oscar (odds): price coverage while API-Football is lapsed.** Read the first CI
   builds' "oddsApiFootball", "carried" and "Card unpriced" lines for 3 to 10 Dec;
   report how many core-league Card legs went unpriced within 24h and the credits
   spent. If coverage is still short, bring the renewal decision to Douglas with numbers.
2. **Kofi (value): rule 14's first full read.** 12 groups is far under the gate; run the
   nightly pool replay at first and last price against `rule13` / `rule12`, and the
   decisions-table rows (`comp3`, `pay15`, price band) as they come due. No rule change
   without p(worse) 0.30 or under on 100+ legs.
3. **Susie (auditor): the board's date fixes.** After `confirm_moves` and
   `broughtForward`: read the "confirmed", "moved" and `unboarded` lines, check no game
   is on the board twice or graded twice, and that day files in `days/` match the graded
   record for the 28 days behind.
