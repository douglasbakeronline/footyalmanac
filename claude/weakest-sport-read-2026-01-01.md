# Weakest of the other sports, read of 1 Jan 2027 (Theo)

Task: find the sport or tour furthest below its quote and test one improvement. Result: none qualifies, so no change (findings only, gates n/a).

`tools/confidence_review.py` on the live record, all picks, landed v quoted: tennis 64.1 v 64.3 (z -0.2, 1,632), college basketball 76.4 v 76.6 (-0.3, 2,499), college football 69.9 v 69.9, NBA 65.2 v 66.2 (-0.5), NFL 62.7 v 66.1 (-1.0, 193), rugby 69.8 v 70.1. Nothing is 2 standard errors under on the whole record. The only cells past -2 are college basketball reserve (z -2.8) and college basketball neutral 60%+ (z -3.1): the neutral-court fault the 28 Nov fix (`neutral0`, early neutral slope) addressed, already documented in `claude/reserve-other-sports-gap-2026-12-04.md`.

Forward read, college basketball games from 29 Nov 2026 (`sports-graded.json`, strict win test): all 1,203 picks 77.6% v 77.5% quoted (z +0.09); 60%+ 979 picks 81.9% v 82.7% (z -0.67); neutral 103 picks 73.8% v 67.5% (z +1.41); away 188 picks 65.4% v 63.1% (z +0.69); home 912 picks 80.5% v 81.6% (z -0.91). The fix worked; the old gap is history, so a second fix would be fitting noise (Rule 1, Rule 4).

Smaller cells (college football list 41 picks z -1.5, NFL reserve z -1.5, rugby reserve z -0.9) are under 100 picks and inside noise. Nothing tested, nothing shipped. Re-read college football list picks at 100 graded and NFL at 300.
