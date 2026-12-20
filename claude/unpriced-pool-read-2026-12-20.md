# Which pool legs stay unpriced, read from the archive (20 Dec 2026, Oscar)

Task: price more Odds tab legs. Read from `groupings-archive/pool-*.json.gz`
(no network in this sandbox, so no source could be probed or a match fix tested).

Estimate-only rows (no bookmaker price), 60%+ legs, per pool day:
18 Dec 32 of 70 rows (23 college basketball, 5 football, 3 rugby);
19 Dec 121 of 304 (75 ncaab, 30 football, 13 rugby); 20 Dec 55 of 207
(32 ncaab, 20 football); 21 Dec 34 of 62 (26 ncaab); 22 Dec 68 of 89
(59 ncaab, 8 NBA); 23 Dec 43 of 66 (38 ncaab, 5 football).

Football estimates on 19-20 Dec sit in leagues that were estimate on every
row: Spanish and Italian lower divisions (af.426, 428, 440-454), Algeria,
Indonesia, Gabon, Cambodia, San Marino, Myanmar, Lesotho, Suriname,
Cameroon, UAE, English step 6 and French women's. No bookmaker lists these,
the `noOdds` class that has no fix (`claude/football-unpriced-2026-11-14.md`).
The Card-reachable gaps (core football, NBA) already have named log lines and
a dedicated note each (`odds-api-slate-2026-12-20.md`, `apisports-misses-named-2026-12-04.md`).
College basketball is the bulk but is off the Card and the Daily 2x.

Conclusion: nothing found that a spelling or date match would price. Not
changed: any source, rule, model. Next lever stays the NBA US-region read
pre-registered in the 20 Dec slate note, once `ukSlate` shows NBA legs
`noPrice` at publication time.
