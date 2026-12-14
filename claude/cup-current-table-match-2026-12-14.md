# Cup sides found in their division's table under another spelling (14 Dec 2026)

The first CI read of the "unrated why:" line (run 49176522804, 13 Dec 23:05
UTC) said "no division" for every named side, NEC Nijmegen (KNVB Beker),
FC Lugano and Universitatea Craiova (Conference League) and Maritimo (Taça)
among them. All four have been on the "unrated sides:" line on every build
read since 11 Dec (runs 48757619619, 48931667105, 48999860206,
49078218283), so each was a cup or European tie dropped from the board.

"No division" means no prior season named the club, the prior-season fuzzy
pool found nothing, and `current_league_of` (11 Dec) found no table holding
the fixture's exact name.

## Maritimo, proved here

openfootball's 2026-27 Primeira Liga spells the club "CS Marítimo"
(promoted this season, so no prior season in pt.1 names it, and Liga
Portugal 2 has no prior on file). ESPN's Taça fixture says "Maritimo", the
exact-name current-table lookup missed it, and the tie was dropped. A
sandbox build with the fixture injected confirmed the miss and the fix.

## NEC, Lugano, Craiova: not reproduced

In the sandbox NEC Nijmegen resolves through the prior pool to "NEC"
(nl.1). In CI it does not; the sandbox lacks the football-data,
API-Football and ESPN data that CI's pool is built from, so the exact cause
stays unseen (Lugano and Craiova come from football-data's extra files,
which the sandbox cannot reach). All three are in their league's current
table, so the same fallback should find them.

## What was built

`build.current_club_of`: after the exact name, the club matcher's own
conservative match (`sources.match_team`: one candidate, never a bare
city, never a youth side for a senior one) over the names in the eligible
current tables (same country or confederation, same gender, no cups, the
API-Football wider leagues exact-only as in the prior pool). The side is
then rated in that division as a league game would rate it, by the name the
table uses. Each join prints on a new build-log line, "cup sides by their
current table:", so the first CI build can be read join by join (rule 6).
Only reached when every earlier lookup failed: no rated side moves.

Sandbox build, 35 named unrated sides injected into five cups: one join
(Maritimo as CS Marítimo [pt.1]), no false join.

## Next

Read the first CI build's "cup sides by their current table:" line. Expect
NEC Nijmegen as NEC [nl.1], FC Lugano as Lugano [ch.1] and Craiova under
football-data's Romanian spelling; any join that names the wrong club is a
revert. If NEC still reads "no division", the cause is in CI's current
table and the "unrated why:" reason needs the table's names beside it.

## Not changed

The model, any rating of a side already rated, the Card (cups and European
ties stay off it, CARD_RULE 14), the list rule, any record.
