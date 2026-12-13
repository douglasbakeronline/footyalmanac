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
