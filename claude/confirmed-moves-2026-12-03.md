# Moved kick-offs confirmed by two sources (3 Dec 2026)

## What the 00:50 UTC build of 3 Dec showed

The first build after #640 named 11 football legs as `moved` (board day and
API-Football's day differ, so the leg is never priced) and two
`unboarded` warnings, all in the coming weekend:

| league | fixture | board | API-Football |
|---|---|---|---|
| Ligue 1 | Toulouse v Paris Saint-Germain | 5 Dec | 4 Dec |
| Ligue 1 | Marseille v Nice | 5 Dec | 6 Dec |
| Primeira Liga | Nacional v Benfica | 6 Dec | 5 Dec |
| Primeira Liga | Santa Clara v Porto | 6 Dec | 5 Dec |
| Primeira Liga | Braga v Arouca | 6 Dec | 5 Dec |
| Primeira Liga | Sporting v Marítimo | 6 Dec | 4 Dec (unboarded) |
| Scottish Premiership | Hibernian v Rangers | 5 Dec | 7 Dec (unboarded, also noFixture) |
| Serie B | Cremonese v Catanzaro, Avellino v Südtirol, Entella v Empoli | 6 Dec | 5 Dec |
| Eerste Divisie, Liga MX, Venezuela | three more | | |

The leagues' TV picks move games a day or two after openfootball writes its
dates. Every core-league game here is off the Card (no price) and on the wrong
day of the board, the Daily List and the archive.

## Why API-Football alone does not move them

Its time has been the wrong one twice (Palermo v Benevento, Iraklis v
Panetolikos, `claude/kickoff-board-right-2026-11-25.md`), and the deploy logs
of 28 Nov to 3 Dec (every fourth successful build read) name one resolved date
disagreement where it was wrong: Deportivo Recoleta v Sportivo Luqueño,
listed 29 Nov, played 2 Dec (the committed ESPN cache). Mushuc Runa v Técnico
Universitario was listed 29 Nov and ESPN dates the result 30 Nov (an evening
game in Ecuador, so a UTC date either side). Web listings (gidstats, oddslot,
futboltotal) agree with API-Football on Marseille v Nice, Nacional v Benfica,
Sporting v Marítimo and Hibernian v Rangers, but those sites are fed by
API-Sports, so they are not a second source.

## The change

`build.confirm_moves`, for the leagues in `sources.AF_CONFIRM` (openfootball
boards ESPN carries: fr.1, fr.2, it.2, pt.1, sco.1, gr.1, nl.1, de.1, de.2,
es.2, at.1; not the `AF_UNTIMED` / `AF_RETIME` leagues, which API-Football
already leads): an unplayed row, the only one of its ordered pair within
three days, whose pair API-Football lists once within three days at a
kick-off 90+ minutes away (or another day, for an untimed row), dated from
today, moves to that kick-off only when ESPN lists the same pair within a day
at a kick-off 15 minutes or less from API-Football's. ESPN is asked only for
the days a disagreement names (no calls on a build with none; API-Football's
side is the day pool already read). All or nothing on names for each source.
A moved row carries `movedFrom`, `confirmedBy` "espn" and `timeFrom`
"apifootball". Disagreements ESPN does not back are named in the build log
("confirmed <league>: n ...; not moved: ..."), so a time-only miss like
Palermo's stays as it is.

`sources.ALIASES` gains "rennes" (API-Football's Ligue 1 spelling, already in
`groupings.AF_SPELLINGS` for prices), without which fr.1 is refused whole.

Archived copies under the old day give way to the newer copy
(`daylist.pinned`, `ROUND_DAYS` 3) and grade from the ESPN cache within
`score.NEAR_DAYS`, as for the untimed leagues.

## What the first CI build should print

On a build with these games still ahead: "confirmed fr.1: 2 fixture(s) moved
where API-Football and ESPN agree", similar lines for pt.1 and sco.1, and
fewer legs under "football moved:". A "moved kick-offs not checked, club names
unmatched" warning names a spelling for `ALIASES`. A "not moved" entry with an
ESPN time equal to the board's is the board being right.

## Checked

Six tests (`tests/test_confirm_moves.py`): a move when both agree (and ESPN
asked once, for those days), a refusal when ESPN sides with the board, ESPN
silent, a time-only miss (Palermo's shape), unmatched names, a pair listed or
held twice, a target before today, a played row. Full suite OK (1,750),
`nametest.py` all clear, fast build ran. The sandbox reaches neither
API-Football nor ESPN.

## Not changed

Any Card rule (`CARD_RULE` 14), the model, the record. Leagues whose board is
ESPN's own (the Eerste Divisie, Liga MX) are not in the list: ESPN cannot
confirm a move against itself.

## First CI read (3 Dec 2026, 07:05 UTC build)

Moved where API-Football and ESPN agree: de.1 3, gr.1 1, pt.1 5, sco.1 2.
Serie B refused two (Cremonese v Catanzaro, Avellino v Südtirol): ESPN sides
with the board, as designed. Ligue 1 was refused whole: "fr.1: moved kick-offs
not checked, club names unmatched: Estac Troyes" (API-Football's Troyes; the
board says ES Troyes, ESPN Troyes). So Toulouse v Paris Saint-Germain and
Marseille v Nice, both Ligue 1 and Card-reachable, stayed under "football
moved:" on the wrong day, unpriced. `ALIASES` now maps "estac troyes" to
"es troyes" (`tests/test_confirm_moves.py` `test_ligue1_board_names_map`, on
the live board's 18 names). The next build should print "confirmed fr.1: 2
fixture(s) moved" and drop both from "football moved:". The alias also reaches
the price fallback (`af_same` reads `sources._norm`).

## Austria and LaLiga 2 refused on one name each (4 Dec 2026)

The 21:31 UTC build of 3 Dec still refused two leagues whole: "at.1: moved
kick-offs not checked, club names unmatched: WSG Wattens" and "es.2: ...
Celta de Vigo II". Both are API-Football's spellings of board clubs (WSG
Tirol, RC Celta Fortuna) that `groupings.AF_SPELLINGS` already carried for
prices since 26 and 27 Nov, but `confirm_moves` maps names through
`sources._map_names`, which reads `ALIASES` only. `ALIASES` now maps "wsg
wattens" to "wsg tirol" and "celta vigo ii" to "celta fortuna"
(`tests/test_confirm_moves.py` `test_austria_laliga2_board_names_map`, on the
board's 12 and 22 names; Celta de Vigo and Real Sociedad II stay apart). The
same build confirmed de.1 3, fr.1 4, gr.1 2, pt.1 5, sco.1 2, so every other
`AF_CONFIRM` league already reads. The next build should print a "confirmed
at.1" and a "confirmed es.2" line in place of the two warnings. No Card rule
touched (`CARD_RULE` 14).

## ESPN-board leagues left out (5 Dec 2026)

The 11:05 UTC build of 5 Dec refused two leagues whole again: "de.2: moved
kick-offs not checked, club names unmatched: Dynamo Dresden; Energie Cottbus;
VfL Osnabrück" and "fr.2: ... Grenoble; Metz; Montpellier; PAU; Sochaux".
Not spellings: every one of those names matches the board under
`sources.match_team`. openfootball has no 2026-27 file for de.2, fr.2, es.2
or it.2 (the build's "live fallback supplied: es.2(15), de.2(9), it.2(19),
fr.2(8)"), so their rows are ESPN's window only, while `confirm_moves` reads
API-Football from the day before the window: Friday's clubs with no game
later in the window are not on the board, and the league is refused (Rule 6,
all or nothing). It would never have moved a row in those leagues anyway: the
board is ESPN's, so a move needs ESPN to agree with API-Football against
ESPN's own kick-off. es.2 and it.2 had run and printed only "ESPN not listed"
refusals for the same reason.

`build.confirm_codes(fixtures, gaps)` now leaves out any `AF_CONFIRM` league
that is a gap this build and logs it ("confirm skipped (ESPN is the board):
de.2, es.2, fr.2, it.2"). When openfootball publishes a league's 2026-27 file
it stops being a gap and is checked again with no change here. Tests:
`tests/test_confirm_moves.py` `ConfirmCodes` (the skip, the no-gap case, and
the window-only refusal itself). No board row changes: those leagues' rows
were never moved by this step. No Card rule touched (`CARD_RULE` 14).

## 6 Dec 2026: a game brought into the window from past its end

The 22:55 UTC build of 5 Dec warned "pt.1: API-Football fixture(s) with no
row on the board: Académico de Viseu v FC Arouca 2026-12-11 (board
2026-12-13)". The TV picks moved the game two days earlier; openfootball
still dates it 13 Dec, past the board's last day (11 Dec), and
`confirm_moves` read only rows dated up to `end`, so it never looked. The
game would have stayed off the board until 13 Dec came into the window (the
7 Dec build), losing a day or more of prices and Card reach for a core
league. `confirm_moves` now also reads unplayed rows up to `close` (3) days
past `end`, and moves one only when the agreed listing (API-Football and ESPN
within 15 minutes, as before) falls inside the window; a row and listing both
past the end are left alone, not on the board yet by design. Tests:
`tests/test_confirm_moves.py` `BroughtIntoTheWindow` (fails on the old code).
First CI read to check: the next build should print "confirmed pt.1: 1
fixture(s) moved" and drop the pt.1 unboarded warning, unless ESPN does not
list the game yet, which prints it under "not moved". No Card rule touched
(`CARD_RULE` 14).
