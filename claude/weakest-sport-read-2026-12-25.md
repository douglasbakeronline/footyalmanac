# Weakest of the other sports, read 25 Dec 2026 (Theo)

Task: find the sport or tour furthest below its quote and test one improvement.
Outcome: no change shipped. Every real shortfall already has a fix or tripwire
live, and the post-fix record shows no gap left to fit.

`tools/confidence_review.py` on the live record, 60%+ picks:
tennis -0.4 pts (z -0.3, ATP +0.6, WTA -0.8), rugby +1.4, cfb -1.2 (z -0.6),
nfl -1.7, nba -2.9 (z -1.2), ncaab -1.3 (z -1.5). Tennis is on quote.
Segments past 2 SE: ncaab neutral 60%+ (z -3.1, listed first -3.5), ncaab
away 60%+ (-2.0), nba home 60%+ (-2.1), nfl home all (-2.0).

Split at the 29 Nov fixes (`sports-graded.json`, 60%+, strict, z on sum p(1-p)):

| segment | all | from 29 Nov |
|---|---|---|
| ncaab neutral | 156 of 246 v 177.3, z -3.09 | 55 of 73 v 53.0, z +0.54 |
| ncaab away | 85 of 137 v 95.6, z -1.99 | 52 of 81 v 56.3, z -1.06 |
| nfl home | 55 of 83 v 59.9, z -1.22 | 20 of 28 v 19.9, z +0.06 |
| nba home | 126 of 192 v 138.6, z -2.06 | 44 of 72 v 52.3, z -2.25 |

- ncaab neutral: the shortfall is all before `neutral0` / `NEUTRAL_EARLY_B`
  (28 Nov, `claude/model-reevaluation-2026-11-28.md`). Since, on quote.
- ncaab away: already marked (`sideWary`) and tripwired; improving, not fitted.
- nfl home: pre-registered; since 29 Nov on quote (28 picks).
- nba home: the only live gap. The NBA was moved to a blend with the
  bookmakers' line on 24 Dec (`claude/nba-blend-early-2026-12-24.md`), a day
  ago; no post-blend games to judge. A home-advantage cut would be a second
  fit on top of that, on 72 picks, with no gate evidence (Rule 4).

Nothing tested because no candidate would have a fair check season. Re-read
the NBA home split once 100+ games have been rated under the blend, and the
college basketball 60-80% band in January as already planned.
