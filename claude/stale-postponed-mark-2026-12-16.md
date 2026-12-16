# The stale-fixtures warning names API-Football's postponements (16 Dec 2026)

Build session, 16 Dec 2026, 00:34 London.

## What was seen

The 21:05 UTC build of 15 Dec (run 49647120914) warned, as it had for days:
"34 unplayed fixture(s) dated before 2026-12-15 are not on the board (8 outside
the wider af.* leagues, named first)": cze.1 14 Dec FC Fastav Zlín v Viktoria
Plzeň, sco.1 13 Dec Celtic v Hibernian, cze.1 13 Dec FK Jablonec v Bohemians
1905, sco.1 12 Dec Saint Johnstone v Rangers, nl.1 6 Dec ADO Den Haag v
Excelsior, ukr.1 20 Nov Shakhtar v Livyi Bereh, pt.1 8 Nov Estoril v Marítimo,
sco.1 31 Oct Dundee United v Hearts.

Each reads as a possible missing result (a game played and never scored, so
the ratings miss it). Zlín v Plzeň was chased this session through the Czech
API-Football fill (`sources.AF_LAG`, 71 results filled on that build) before a
listing showed it postponed ("14/12/2026 11:00 Reporté", sportytrader). Saint
Johnstone v Rangers was chased the same way on 9 Dec
(`claude/nofixture-near-day-after-2026-12-09.md`). The fill was right; the
games were not played.

## What changed

`build.stale_postponed` reads API-Football's cached day files (no call:
`sources.af_cached_fixtures`, from `STALE_DEAD_BACK` 60 days before the window
to `STALE_DEAD_NEAR` 3 days into it) and marks a stale row whose pair it lists
postponed, cancelled, abandoned or suspended (`sources.AF_DEAD`) within 3 days
of the row's date. The warning then names it "(PST at API-Football)" and the
headline counts "N listed postponed or off by API-Football". A pair also
listed played in that span is not marked (a re-arranged game still owes a
result). Names match on the distinctive words of `sources._norm` (four letters
or more, `STALE_GENERIC` left out), home and away both; a log line, so no
all-or-nothing rule is needed, but a single shared word on one side never
marks a row.

## What it is not

Log only. No row is moved, filled, dropped or graded; the board, the ratings
and the Card are unchanged. A row it leaves unmarked may still be postponed
(a league API-Football does not cover, or a name its words cannot join).

## What the next CI build should print

The same warning with Zlín v Plzeň marked "(PST at API-Football)" if
API-Football carries the postponement, and the count in the headline. A core
row left unmarked there is the one worth chasing.
