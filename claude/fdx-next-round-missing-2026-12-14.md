# football-data's leagues never reach the board (14 Dec 2026)

**Finding.** Switzerland's Super League, Poland's Ekstraklasa and Romania's
Superliga (and Finland and Ireland in their summer seasons) come only from
football-data.co.uk's extra-league files (`sources.FDX`, release
2026-09-27). Their tables fill: the 14 Dec 02:42 UTC build found FC Lugano
in `ch.1`'s current table for a Conference League tie. But not one of their
league fixtures is in the prediction archive, on any day from 20 Aug to
14 Dec (0 of 1,233 rows on 13 Dec; every `predictions/2026-*.json` read),
and none in the pool. Swiss, Polish and Romanian clubs reach the board only
through cups and Europe (Young Boys v Basel in the Swiss Cup, Lech Poznan in
the Europa League). So three in-season top flights, all with football-data
prices, have been off the board, the Daily List and the Card all autumn.

**Where it breaks.** `fetch_fixtures` takes a league's played rows from
`new/<CODE>.csv` and its upcoming ones only from `fdx_upcoming`, which reads
`/new_league_fixtures.csv` as tab-separated and keeps rows whose `Country`
and `League` equal the results file's (`Switzerland` / `Super League`...).
Played rows arrive; upcoming rows never do. The cause is one of: the file
is missing or empty, it is not tab-separated, or it names the leagues
another way. The sandbox cannot reach football-data.co.uk to tell which.

**What shipped.** A build-log line, "football-data next round:", per league
its played rows and unplayed rows inside the window, then the file's rows,
bytes, how many are ours, "header not tab-separated" and its columns when
Country or League is missing, and its Country / League pairs when none is
ours (`build.fdx_next_line`, `sources.fdx_next_read`, `sources.FDX_NEXT`).
Log only; nothing on the board changes.

**Next.** Read the line on the first CI build and fix the reader to match
(delimiter or names), with a test on the file's real header. If the file is
gone, the fallback is API-Football's day pool for these five leagues' next
round under football-data's spelling, all or nothing on names, as
`AF_LAG` does for the Czech league; one source per league for history stays.
Card effect: Swiss, Polish and Romanian football are not core leagues
(`CARD_CORE_ONLY`), so the Card gains nothing directly; the Daily List,
reserve, Edge flag (football-data leagues) and the List card do.
