# Why a side is unrated, named in the build log (13 Dec 2026)

The 13 Dec 16:05 UTC build (run 49131745058) named, on its "unrated sides:"
line, clubs that are plainly on file: NEC Nijmegen (KNVB Beker; the
Eredivisie's NEC, prior and table both on file), FC Lugano and Universitatea
Craiova (Conference League; Switzerland and Romania come from football-data's
extra files). A fixture with an unrated side is dropped, so each of these is
a tie missing from the board, and a European tie can reach the Daily List at
80%. The line could not say which half of the lookup failed.

Checked here: `sources.match_team("NEC Nijmegen", ...)` finds "NEC" on the
Eredivisie names and on every board name of the last 30 archive days, and
"FC Lugano" normalises to "lugano". So the miss is inside `domestic_of` /
`team_block` (the division found, the prior or table asked under which name,
the competition's eligible leagues), which the sandbox cannot reproduce: the
cup and European fixtures come from ESPN and API-Football.

## What was built

`build.unrated_why` and an "unrated why:" line under "unrated sides:": for
every unrated club side outside the API-Football wider leagues (one source
each, exact name, a Thai or Luxembourg side with no table is expected), the
reason: "no division" (no league fits it under its own name or a fuzzy
match) or "<division>: no prior as <name asked>, not in its table / 0
played". Up to `UNRATED_WHY_KEEP` (30) sides. Log only.

## Next

Read the first CI build's "unrated why:" line. "no division" for NEC
Nijmegen points at the cup's fuzzy pool; "nl.1: no prior as ..." at the
prior's spelling. Fix the spelling (rule 6) in a follow-up and add it to
`nametest.py` if it is a matcher case.

## Not changed

The model, any rating, the Card, the list, any record. Cups and European
ties stay off the Card.

## 19 Dec 2026: API-Football cups were left out

Build session, 19 Dec 21:17 London. The 19 Dec 20:01 UTC build dropped 48
fixtures as unrated and the "unrated sides:" line named afc.384 (Israel's State
Cup) 32, afc.677 (Qatar's QSL Cup) 12, afc.821, afc.871, afc.199, afc.66 and
afc.720, but the "unrated why:" line named none of them: `unrated_why_line`
skipped every code starting "af", which takes API-Football's domestic cups
("afc.") as well as the wider leagues ("af."). Those cups' sides are rated
through `domestic_of` like any cup, so a spelling or a missing division there
is exactly what the line is for. Now only "af." is skipped, and a competition
with `WHY_GROUP_MIN` (4)+ sides sharing one reason reads as one entry ("32
sides [afc.384] (no division): Ashdod, Beitar Jerusalem, Bnei Sakhnin (+29)"),
so one cup round cannot push the rest past the line's 30. Log only. The next
CI build's line says whether Israel's clubs miss for want of an isr.1 table
(no isr.1 file is committed under `current/`) or for a spelling. Cups are
never on the Card or the Daily List, so no pick changes.
