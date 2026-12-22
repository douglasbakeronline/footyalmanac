# Replay the Card over 2022-23 to 2024-25: already done, twice (22 Dec 2026)

HQ planner task of 22 Dec asked for `tools/card_legs_history.py` over 2022-23,
2023-24 and 2024-25. Nothing new was run: both reads exist and the sandbox
cannot fetch football-data.co.uk.

- 9 Nov 2026, `claude/card-seasons-2026-11-09.md` (CI run 42543472973): legs
  landed v quoted, singles return, gap bands, the opposition's price bands,
  the whole Card and losing months, by season.
- 17 Dec 2026, `claude/card-five-seasons-variants-2026-12-17.md` (run
  49977582378): every rule 7 variant on five seasons, live on each season
  (215 groups, 91 won v 90.27 expected, return 1.025 a unit pooled).

Summary of the answer to "does the rule hold across seasons":
- Under-market 60%+ football legs land 2-5 points above quote every full
  season; about break-even at the average price (-1.0% to +0.8%), +1.7% to
  +3.3% at best. Never beats the closing line.
- No gap band is positive in every season (10+ under +3.4%, +3.1% in 2023-25,
  -6.5% in 2025-26), so the gap is not where the edge is.
- The opposition at 9+ is the only condition positive in four of five
  seasons (2022-23 -3.5%); the 4-6 band loses in all five.
- The Card on football-data leagues alone is 19-25 groups a season with
  3-5 losing months: not consistent without the other sports' legs.

No code or model change; Rule 1 respected (nothing fitted on the record).
Re-run only with new seasons or a new variant; do not repeat this task.
