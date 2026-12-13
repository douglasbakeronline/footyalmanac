# Unpriced Odds-tab legs, read on the 12 and 13 Dec pools (12 Dec 2026)

Task: price more legs. Read `groupings-archive/pool-2026-12-12.json.gz` (286 legs) and `pool-2026-12-13.json.gz` (265 legs), legs still at the estimate with no `priced` block and no `lastOdds`.

## Result

- 12 Dec: 33 unpriced legs, 15 at 60%+ (5 college basketball, 4 football). 13 Dec: 71 unpriced, 22 college basketball, 4 rugby, 6 football at 60%+ (the 13 Dec file is early: prices land nearer the start).
- The football ones are lower leagues (Macedonia, Spanish Tercera RFEF groups, Zambia, Lesotho, Malaysia, Turkish 3. Lig) bar Celtic v Hibernian (72%, `odds-api-football-misses-2026-12-12.md` already names why it stays unpriced at build time).
- Names checked through `af_same` (Johor Darul Ta'zim, Penang FC, Shkendija 79, Zanaco FC, ZESCO, Chievo Verona, Biesheim, Villa Valle): all match. Only `Alanyaspor` v "Alanya 1221 FK" and the initials "JDT" fail, and those need a named API-Football miss to justify a spelling.
- The cloud sandbox has no `ODDS_API_KEY` or `API_FOOTBALL_KEY`, so no feed could be read. A new spelling would be a guess, which Rule 6 forbids.

## Verdict

No gap to close from the data on file: the unpriced 60%+ legs are games no UK bookmaker lists, not matcher misses. Nothing changed. Next lever: read the "football noFixture:", "Odds API football noGame:" and "apiSports noGame:" lines on the next CI build and add a spelling only where one names `oneName` or a near fixture.
