# Odds tab legs with no bookmaker price: the 5 Dec read (Oscar, 5 Dec 2026)

Task: price more legs. Read: the pool archive (`groupings-archive/pool-*.json.gz`), 60%+ legs, college sports and `multOnly` left out, legs with no `priced` block and an estimate as their only price.

- 5 Dec pool: 61 football/rugby legs at 60%+, 12 estimate-only. 4 Dec: 26, 6.
- 20 pool days (to 5 Dec): 340 legs, 110 estimate-only (football 109 of 327, rugby 1 of 13).
- Of those, only 36 are in leagues with any UK book. All of them are fifth-tier or reserve sides: Oberliga Bayern, Regionalliga Nordost, Tercera RFEF groups, National 2, 3. Lig Group 2, Challenger Pro League (Club Brugge II), Serie D. The rest are Tanzania, Macedonia, Burundi, Antigua, Suriname.
- The only core-sport miss is Lyon v Stade Toulousain (28 Nov), the Toulouse spelling already fixed by `PW_SPELLINGS` (#673).
- 5 Dec England v Ukraine (international friendly, unpriced): a friendly of that kind is listed by few books before the day; not a name or date mismatch that code can fix.

Finding: the remaining gap is leagues no bookmaker lists, not a spelling, date or normalisation fault. No free source found prices them (the free sources in `claude/free-prices-2026-11-11.md` cover major leagues). Estimates stay marked as estimates, and a leg without a real price stays off the Odds/Card groups. Nothing changed; prices never feed a model.

Re-open if: a core-league or rugby Card-reachable leg appears in the "noGame" / "noFixture" log lines again (names the fix), or a new source covering lower German/Spanish tiers is found.
