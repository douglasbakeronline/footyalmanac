# The weakest of the other sports, read at 16 Dec 2026

Task: find the sport or tour furthest below its quote with enough games, test one improvement. Outcome: no change shipped. The evidence fails the gates, so this is a write-up (a rejected test).

Read: `tools/confidence_review.py` on the live record, plus `sports-graded.json` split at 29 Nov (the day after the college basketball neutral-court fix went live).

## What the record says (strict win test, z against quote)
- Tennis: 1,604 picks, 63.8% v 64.3% (z -0.4). 70%+ 80.6% v 79.1%. On quote, nothing to lift.
- NBA: 383 picks, z -1.0. Home picks z -1.6, away picks above quote. Inside noise.
- NFL: 161 picks, z -1.0; the 60-70% band is 30 of 58 (51.7% v 64.9%, z -2.1), the 70-80% band is above quote (83.9% v 73.6%). The overall shortfall is a short-sample swing between two adjacent bands, not a slope.
- College basketball: 1,979 picks, z -1.0 overall. Its worst cells (neutral 60%+, z -3.8; away 60%+, z -2.1) are mostly the pre-fix games.

## College basketball split at the 28 Nov fix (picks made before / from 29 Nov)
- Neutral: 259 before, 58.7% v 66.3% (z -2.65); 58 since, 70.7% v 67.1% (z +0.59). The fix did its job; 58 is too few to call it settled.
- Home: 936 before 81.4% v 79.7% (z +1.35); 526 since 78.5% v 80.9% (z -1.46).
- Away: 101 before 60.4% v 62.6%; 99 since 61.6% v 62.4%. On quote.
- 60-70% band: 250 before 64.4% v 65.3%; 125 since 57.6% v 65.3% (z -1.8). 70-80%: 113 since 70.8% v 75.0% (z -1.0). Early-season, and 4 weeks old; the 28 Nov note already schedules the re-read for January.

## Why nothing was shipped
- No cell is under quote by 2 SE on 100+ picks after the last fix, so no sport meets the rule for a change or for taking a sport off.
- Any fix aimed at the NFL 60-70% band or college basketball's post-fix 60-70% would be fitted on the live record, which Rule 1 forbids; the paired check-season replay (`tools/elo_extras_eval.py`) is the route, and the NFL has one season of check games with the 28 Nov home-advantage test already pre-registered.
- Tennis, the biggest non-Elo book, is on quote at every band above 70%.

## Next read
January, when college basketball's late-season curve takes over: re-run `tools/confidence_review.py` and the split above (`when >= 2026-11-29`) at 200 neutral and 300 60-70% post-fix picks. Football untouched.
