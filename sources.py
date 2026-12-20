"""
Data sources.

Primary source is openfootball (github.com/openfootball) which is public domain,
needs no key, and has no rate limit worth worrying about. Two shapes are used:

  football.json/<season>/<code>.json    completed seasons, with scores
  <country>/<season>/<n>-<league>.txt   current-season fixture lists

A live source (football-data.org or API-Football) should be layered on top for
same-day results and kick-off changes; see README. The parsers below normalise
everything into one shape so a second source only needs its own reader.
"""
import atexit, csv, gzip, io, json, os, re, sys, threading, time, urllib.error, urllib.request, concurrent.futures
from datetime import datetime, date, timedelta, timezone

RAW = "https://raw.githubusercontent.com/openfootball"
MONTHS = {m: i + 1 for i, m in enumerate(
    ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"])}

# code -> list of candidate paths for the current-season fixture list, tried in
# order. openfootball is volunteer-maintained and its layout is not uniform:
# England/Spain/Italy/Germany each have their own repo with a <season>/ folder,
# while France, the Netherlands and Portugal live inside a shared `europe` repo
# under a <season>_<code>.txt naming scheme. Hence a candidate list per league
# rather than one rule.
FIXTURE_FILES = {
    "en.1":  ["england/master/{s}/1-premierleague.txt"],
    "en.2":  ["england/master/{s}/2-championship.txt"],
    "en.3":  ["england/master/{s}/3-league1.txt"],
    "en.4":  ["england/master/{s}/4-league2.txt"],
    "en.5":  ["england/master/{s}/5-nationalleague.txt"],
    "es.1":  ["espana/master/{s}/1-liga.txt"],
    "es.2":  ["espana/master/{s}/2-liga2.txt"],
    "de.1":  ["deutschland/master/{s}/1-bundesliga.txt"],
    "de.2":  ["deutschland/master/{s}/2-bundesliga2.txt"],
    "it.1":  ["italy/master/{s}/1-seriea.txt"],
    "it.2":  ["italy/master/{s}/2-serieb.txt"],
    "fr.1":  ["europe/master/france/{s}_fr1.txt", "france/master/{s}/1-ligue1.txt"],
    "fr.2":  ["europe/master/france/{s}_fr2.txt"],
    "nl.1":  ["europe/master/netherlands/{s}_nl1.txt"],
    "pt.1":  ["europe/master/portugal/{s}_pt1.txt"],
    "be.1":  ["belgium/master/{s}/be1.txt", "europe/master/belgium/{s}_be1.txt"],
    "sco.1": ["europe/master/scotland/{s}_sco1.txt", "scotland/master/{s}/1-premiership.txt"],
    "at.1":  ["europe/master/austria/{s}_at1.txt", "austria/master/{s}/1-bundesliga.txt"],
    "gr.1":  ["europe/master/greece/{s}_gr1.txt"],
    "tr.1":  ["europe/master/turkey/{s}_tr1.txt"],
    "br.1":  ["south-america/master/brazil/{s}_br1.txt"],

    # Cup schedules. openfootball's naming for these has never been consistent,
    # so each competition lists every path it has used. None resolve for
    # 2026/27 yet; the first one that does switches the competition on.
    "en.fa":  ["england/master/{s}/cup.txt", "england/master/{s}/facup.txt",
               "england/master/{s}/5-facup.txt", "europe/master/england/{s}_engfacup.txt"],
    "en.lc":  ["england/master/{s}/leaguecup.txt", "england/master/{s}/6-leaguecup.txt",
               "europe/master/england/{s}_engleaguecup.txt"],
    "es.cup": ["espana/master/{s}/cup.txt", "europe/master/spain/{s}_escup.txt"],
    "de.cup": ["deutschland/master/{s}/cup.txt", "europe/master/germany/{s}_decup.txt"],
    "it.cup": ["italy/master/{s}/cup.txt", "europe/master/italy/{s}_itcup.txt"],
    # UEFA competitions live in their own repo, with the qualifying rounds in
    # separate files from the main draw. Qualifiers run through August, so they
    # are listed first: they are the ties actually being played right now.
    "eu.clq": ["champions-league/master/{s}/clq.txt"],
    "eu.cl":  ["champions-league/master/{s}/cl.txt"],
    "eu.elq": ["champions-league/master/{s}/elq.txt"],
    "eu.el":  ["champions-league/master/{s}/el.txt"],
    "eu.ecq": ["champions-league/master/{s}/confq.txt"],
    "eu.ec":  ["champions-league/master/{s}/conf.txt"],

    # rating-source leagues (history only)
    "nor.1": ["europe/master/norway/{s}_no1.txt"],
    "cze.1": ["europe/master/czech-republic/{s}_cz1.txt"],
    "pol.1": ["europe/master/poland/{s}_pl1.txt"],
    "dnk.1": ["europe/master/denmark/{s}_dk1.txt"],
    "swe.1": ["europe/master/sweden/{s}_se1.txt"],
    "ukr.1": ["europe/master/ukraine/{s}_ua1.txt"],
    "srb.1": ["europe/master/serbia/{s}_rs1.txt"],
    "hrv.1": ["europe/master/croatia/{s}_hr1.txt"],
    "rou.1": ["europe/master/romania/{s}_ro1.txt"],
    "cyp.1": ["europe/master/cyprus/{s}_cy1.txt"],
    "hun.1": ["europe/master/hungary/{s}_hu1.txt"],
    "bgr.1": ["europe/master/bulgaria/{s}_bg1.txt"],
    "svk.1": ["europe/master/slovakia/{s}_sk1.txt"],
    "svn.1": ["europe/master/slovenia/{s}_si1.txt"],
    "isr.1": ["europe/master/israel/{s}_il1.txt"],
    "fin.1": ["europe/master/finland/{s}_fi1.txt"],
    "irl.1": ["europe/master/ireland/{s}_ie1.txt"],
    "isl.1": ["europe/master/iceland/{s}_is1.txt"],
    "bih.1": ["europe/master/bosnia-herzegovina/{s}_ba1.txt"],
    "alb.1": ["europe/master/albania/{s}_al1.txt"],
    "arm.1": ["europe/master/armenia/{s}_am1.txt"],
    "geo.1": ["europe/master/georgia/{s}_ge1.txt"],
    "ltu.1": ["europe/master/lithuania/{s}_lt1.txt"],
    "lva.1": ["europe/master/latvia/{s}_lv1.txt"],
    "est.1": ["europe/master/estonia/{s}_ee1.txt"],
    "mkd.1": ["europe/master/north-macedonia/{s}_mk1.txt"],
    "mne.1": ["europe/master/montenegro/{s}_me1.txt"],
    "aze.1": ["europe/master/azerbaijan/{s}_az1.txt"],
    "blr.1": ["europe/master/belarus/{s}_by1.txt"],
    "mda.1": ["europe/master/moldova/{s}_md1.txt"],
    "nir.1": ["europe/master/northern-ireland/{s}_nir1.txt"],
    "wal.1": ["europe/master/wales/{s}_wal1.txt"],
    "fro.1": ["europe/master/faroe-islands/{s}_fo1.txt"],
    "lux.1": ["europe/master/luxembourg/{s}_lu1.txt"],
    "mlt.1": ["europe/master/malta/{s}_mt1.txt"],
}

# Status markers the schedules append to a side: [postponed], [awarded], etc.
ANNOTATION = re.compile(r"\s*(?:\[[^\]]*\]|\(\*+\))\s*$")

SUFFIXES = re.compile(
    r"\s+(FC|AFC|CF|SC|AC|BSC|VfL|VfB|TSG|SV|FSV|SpVgg|BV|SK|CD|UD|RCD|RC|SD|"
    r"US|SS|ASD|AS|OGC|RC|CA|NK|HNK|GNK)$", re.I)


def _open(req, timeout, tries=3, pause=1.5):
    """urlopen(...).read() with retries and backoff for transient failures
    (timeouts, resets, 5xx, 429). A 4xx such as 404 is an answer, not an
    outage: it is raised at once so callers can fall back. After the last try
    the error is raised and a warning printed, never swallowed here."""
    name = req if isinstance(req, str) else req.full_url
    for attempt in range(tries):
        try:
            return urllib.request.urlopen(req, timeout=timeout).read()
        except urllib.error.HTTPError as e:
            if 400 <= e.code < 500 and e.code != 429:
                raise
            err = e
        except Exception as e:
            err = e
        if attempt + 1 < tries:
            time.sleep(pause * (2 ** attempt))
    print(f"  source failed after {tries} tries: {name} ({err})", file=sys.stderr)
    raise err


def _raw_keep_path(url):
    return os.path.join(AF_CACHE_DIR, "raw-" + re.sub(r"[^a-zA-Z0-9._-]", "_", url)[-150:])


def _get(url, cache_dir=None, timeout=30):
    """One download. A good copy is kept in .afcache (which CI persists); when
    every retry fails on an outage (not a 4xx, which is an answer) the last
    good copy is used with a warning, so openfootball being down for a build
    no longer leaves most leagues with no history or fixtures (Rule 9)."""
    if cache_dir:
        os.makedirs(cache_dir, exist_ok=True)
        p = os.path.join(cache_dir, re.sub(r"[^a-zA-Z0-9._-]", "_", url)[-120:])
        if os.path.exists(p):
            return open(p, "rb").read()
    try:
        data = _open(url, timeout)
    except urllib.error.HTTPError as e:
        if 400 <= e.code < 500 and e.code != 429:
            raise
        data = _raw_last_good(url, e)
    except Exception as e:
        data = _raw_last_good(url, e)
    else:
        try:
            os.makedirs(AF_CACHE_DIR, exist_ok=True)
            keep = _raw_keep_path(url)
            tmp = f"{keep}.{os.getpid()}.{threading.get_ident()}.tmp"
            with open(tmp, "wb") as fh:
                fh.write(data)
            os.replace(tmp, keep)
        except OSError:
            pass                      # a failed cache write never fails the build
    if cache_dir:
        open(p, "wb").write(data)
    return data


def _raw_last_good(url, err):
    try:
        keep = _raw_keep_path(url)
        with open(keep, "rb") as fh:
            data = fh.read()
    except OSError:
        raise err                     # no earlier copy: the caller's fallback decides
    age = (time.time() - os.path.getmtime(keep)) / 86400
    print(f"WARNING: {url} unreachable: using the last good copy ({age:.1f} days old)",
          file=sys.stderr)
    return data


def clean_name(n):
    """Trim status markers and club-type suffixes so 'Arsenal FC' and 'Arsenal' are one team.
    Applied consistently to both sources, so any residual mismatch shows up as
    a team with zero matches rather than a silently wrong rating."""
    n = ANNOTATION.sub("", n.strip()).strip()
    prev = None
    while prev != n:
        prev = n
        n = SUFFIXES.sub("", n).strip()
    return n


# --- completed seasons ------------------------------------------------------

HISTORY_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "history")


def local_history(code, season):
    """A completed season cached in the repository by backfill.py.

    The competitions openfootball has never carried have no other way to get a
    prior season, and without one every side is unrated and the confidence
    number is a placeholder. Walking the live scoreboard for a whole season is
    three hundred requests, which is fine to do once and unacceptable to do
    every morning, so the result is committed.
    """
    path = os.path.join(HISTORY_DIR, f"{code}-{season}.json")
    if not os.path.exists(path):
        return [], False
    try:
        rows = json.load(open(path))
    except Exception:
        return [], False
    out = [(r["date"], clean_name(r["home"]), clean_name(r["away"]), r["hg"], r["ag"])
           for r in rows if r.get("hg") is not None]
    return (out, True) if out else ([], False)


# --- kick-off times ------------------------------------------------------------

# The two sources disagree about what a kick-off time means. openfootball
# prints the local time at the ground ("20:30" in Dortmund is 19:30 in London);
# the live scoreboard gives UTC. Shown side by side they were an hour or two
# apart for the same moment, and the Time sort interleaved them wrongly. Every
# fixture now carries one absolute instant, and the page shows it in the
# reader's own time zone.
KICKOFF_TZ = {
    "eng": "Europe/London", "sct": "Europe/London", "esp": "Europe/Madrid",
    "deu": "Europe/Berlin", "ita": "Europe/Rome", "fra": "Europe/Paris",
    "nld": "Europe/Amsterdam", "prt": "Europe/Lisbon", "bel": "Europe/Brussels",
    "tur": "Europe/Istanbul", "aut": "Europe/Vienna", "grc": "Europe/Athens",
    "bra": "America/Sao_Paulo",
    "eur": "Europe/Paris",   # openfootball prints UEFA ties in CET
    # every other country openfootball carries, so each kick-off reaches the
    # page as UK time (30 Sep 2026) instead of the source's own local time
    "alb": "Europe/Tirane", "arm": "Asia/Yerevan", "aze": "Asia/Baku",
    "bgr": "Europe/Sofia", "bih": "Europe/Sarajevo", "blr": "Europe/Minsk",
    "cyp": "Asia/Nicosia", "cze": "Europe/Prague", "dnk": "Europe/Copenhagen",
    "est": "Europe/Tallinn", "fin": "Europe/Helsinki", "fro": "Atlantic/Faroe",
    "geo": "Asia/Tbilisi", "hrv": "Europe/Zagreb", "hun": "Europe/Budapest",
    "irl": "Europe/Dublin", "isl": "Atlantic/Reykjavik", "isr": "Asia/Jerusalem",
    "ltu": "Europe/Vilnius", "lux": "Europe/Luxembourg", "lva": "Europe/Riga",
    "mda": "Europe/Chisinau", "mkd": "Europe/Skopje", "mlt": "Europe/Malta",
    "mne": "Europe/Podgorica", "nir": "Europe/London", "nor": "Europe/Oslo",
    "pol": "Europe/Warsaw", "rou": "Europe/Bucharest", "srb": "Europe/Belgrade",
    "svk": "Europe/Bratislava", "svn": "Europe/Ljubljana", "swe": "Europe/Stockholm",
    "ukr": "Europe/Kyiv", "wal": "Europe/London",
}


def parse_utc(ts):
    """A timezone-aware UTC datetime from an ISO timestamp ("...Z" or
    "...+01:00"), or None. A bare date or a timestamp with no zone returns
    None: guessing the zone would let a late price pass as early, so such a
    time is treated as unknown, never as UTC."""
    if not ts:
        return None
    s = str(ts).strip()
    if len(s) <= 10:
        return None
    s = s[:-1] + "+00:00" if s.endswith("Z") else s
    try:
        dt = datetime.fromisoformat(s)
    except ValueError:
        return None
    if dt.tzinfo is None:
        return None
    from datetime import timezone
    return dt.astimezone(timezone.utc)


def earliest_start(fixture_date):
    """The earliest instant a fixture dated `fixture_date` could kick off.

    Convention: a fixture's "date" is the calendar date its source gives,
    with no zone guaranteed (openfootball prints local dates, ESPN UTC ones).
    With no kick-off time, the date is read as the first instant that date
    exists anywhere: 00:00 at UTC+14, i.e. 10:00 UTC the day before. A price
    is only taken as published before kick-off if it came before this. It is
    deliberately conservative: it can refuse an honest price, never pass a
    late one."""
    from datetime import timezone
    d = date.fromisoformat(str(fixture_date)[:10])
    return datetime(d.year, d.month, d.day, 10, 0, tzinfo=timezone.utc) - timedelta(days=1)


def kickoff_utc(row, iso):
    """The fixture's kick-off as "YYYY-MM-DDTHH:MM:00Z", or None if unknown.

    None is an honest answer: a time with no known zone is left for the page
    to print as it came rather than converted with a guess.
    """
    t, d = row.get("time"), row.get("date")
    if not t or not d:
        return None
    try:
        hh, mm = (int(x) for x in str(t).split(":")[:2])
        y, mo, dd = (int(x) for x in str(d)[:10].split("-"))
        if row.get("utc"):
            return f"{y:04d}-{mo:02d}-{dd:02d}T{hh:02d}:{mm:02d}:00Z"
        zone = row.get("tz") or KICKOFF_TZ.get(iso)
        if not zone:
            return None
        from zoneinfo import ZoneInfo
        from datetime import timezone
        at = datetime(y, mo, dd, hh, mm, tzinfo=ZoneInfo(zone)).astimezone(timezone.utc)
        return at.strftime("%Y-%m-%dT%H:%M:00Z")
    except Exception:
        return None


# --- is a completed season actually complete? --------------------------------

# openfootball's football.json sometimes carries a season that stops a few
# weeks in: Norway 2025 holds 44 of 240 matches, Belgium 2025-26 104 of about
# 300. A partial season is not an error anywhere downstream. It rates every club
# off a handful of spring fixtures, sets the league goal rate off the same
# handful, and says nothing.
#
# Separately, the smaller European files carry corrupted years: Norway 2023 is
# a complete, correct season whose dates run on into 2028. The results are
# fine and a prior season never reads its dates, so completeness counts every
# row. Anything that filters by date (a walk-forward "played before this
# morning") has to use in_window, or a mis-dated result leaks from the future.
PRIOR_MIN_SHARE = 0.80


def in_window(rows, season):
    """Drop rows dated outside the season they claim to belong to."""
    lo, hi = season_window(season)
    out = []
    for r in rows:
        try:
            d = date.fromisoformat(str(r[0])[:10])
        except ValueError:
            continue
        if lo <= d <= hi:
            out.append(r)
    return out


def completeness(rows, older_rows=None, games=None):
    """(share, expected) for a season that is supposed to be finished.

    Judged against the season before it where there is one, since formats
    differ (split leagues, play-off rounds) and the previous season is the
    best statement of how many matches this league plays. Otherwise a double
    round robin of the clubs that appear at least three times: some files
    spell a club two ways, and counting every spelling as a team made
    complete seasons look a third short.

    games: regular-season games per club, for a league that is not a round
    robin (LEAGUES["us.1"]["games"]). MLS plays 34 across 30 clubs, about 510
    matches, and read as a double round robin (870) a complete season looked
    62% done and every MLS row was flagged as rated from a partial season.
    """
    if older_rows:
        expected = len(older_rows)
    else:
        seen = {}
        for r in rows:
            for t in (r[1], r[2]):
                seen[t] = seen.get(t, 0) + 1
        core = sum(1 for v in seen.values() if v >= 3)
        expected = core * games // 2 if games else core * (core - 1)
    if not expected:
        return 0.0, 0
    return min(1.0, len(rows) / expected), expected


# --- the season so far, for competitions the live source supplies ------------

CURRENT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "current")

# How far back to re-ask on every build. A scoreboard corrects a scoreline,
# finalises an abandoned match, or fills in a game that was still in progress
# when yesterday's build ran, so the tail is never taken on trust.
RESCAN = 3


def season_window(season):
    """The calendar range a season string covers.

    A calendar-year league ("2026") runs January to December; a split-year one
    ("2026-27") runs July to June. Drawn a month wide at each end, because
    play-offs and rearranged fixtures do not respect the boundary.
    """
    if "-" in season:
        y = int(season.split("-")[0])
        return date(y, 6, 1), date(y + 1, 7, 31)
    y = int(season)
    return date(y, 1, 1), date(y, 12, 31)


def _current_path(code, season):
    return os.path.join(CURRENT_DIR, f"{code}-{season}.json")


def load_current(code, season):
    """Results so far this season, plus the date they were walked up to."""
    try:
        doc = json.load(open(_current_path(code, season)))
    except Exception:
        return {}, None
    rows = {(r["date"], r["home"], r["away"]): r for r in doc.get("rows", [])}
    through = doc.get("through")
    return rows, (date.fromisoformat(through) if through else None)


def topup_current(code, season, until=None, sleep=0.12, log=None, since=None):
    """Walk this season's completed matches forward and cache the result.

    The problem this solves
    -----------------------
    For the sixty-one competitions the live source supplies, the build asked
    the scoreboard only for the fixture window — today and the next few days.
    Every row that came back was a match not yet played, so the current-season
    table was built from nothing, every club came back with no matches played,
    and the blend fell all the way to last season. The Greek, Mexican, American
    and Japanese leagues were all being priced on last year and nothing else.

    Fetching the season fresh each morning is three hundred requests per
    competition, so it is walked once and topped up. The cache is committed by
    the workflow, so a normal build asks for three or four days.

    `since` (13 Nov 2026) starts a first walk later than the season's start,
    for a league whose primary source already holds the early results
    (build.lagging_results): no point asking ESPN for August again.
    """
    start, _ = season_window(season)
    if since is not None:
        start = max(start, since)
    until = until or (date.today() - timedelta(days=1))
    rows, through = load_current(code, season)
    # Re-ask the tail: yesterday's build may have caught a game in progress.
    day = max(start, through - timedelta(days=RESCAN)) if through else start
    if day > until:
        return rows, 0

    slugs = ESPN_SLUGS.get(code) or []
    if not slugs:
        return rows, 0
    slug, fetched, first_bad, ok_days = slugs[0], 0, None, 0
    while day <= until:
        errs = []
        for ev in _espn_day(slug, day, 25, errs):
            r = _row(ev)
            if r and r["hg"] is not None:
                rows[(r["date"], r["home"], r["away"])] = {
                    "date": r["date"], "home": r["home"], "away": r["away"],
                    "hg": r["hg"], "ag": r["ag"]}
        if errs:
            if first_bad is None:
                first_bad = day
            if log is not None:
                log.append(f"{code} {day.isoformat()}: {errs[0]}")
        else:
            ok_days += 1
        fetched += 1
        day += timedelta(days=1)
        time.sleep(sleep)

    # A day that failed on every host is not a day with no games. Do not mark it
    # walked: stop `through` just before the first failure so the next build asks
    # again, instead of losing those results for good. A competition that has
    # never answered (dead slug, no cache yet) is saved as before, or every
    # build would re-walk the whole season. A lagging league's walk (`since`)
    # is never marked done on a failure: its primary source still has those
    # results to come, and marking it would leave the table stale for good.
    mark = until
    if first_bad is not None and (through is not None or ok_days or since is not None):
        mark = first_bad - timedelta(days=1)
        if through is not None:
            mark = max(mark, through)
        if log is not None:
            log.append(f"{code}: kept through {mark.isoformat()}, {first_bad.isoformat()} failed and will be retried")
    os.makedirs(CURRENT_DIR, exist_ok=True)
    tmp = _current_path(code, season) + ".tmp"
    json.dump({"through": mark.isoformat(), "rows": sorted(rows.values(),
               key=lambda r: (r["date"], r["home"]))},
              open(tmp, "w"), separators=(",", ":"))
    os.replace(tmp, _current_path(code, season))
    return rows, fetched


# --- football-data.co.uk's extra leagues ---------------------------------------
#
# Full results, current season included, for leagues nothing else here carries:
# ESPN has no Poland, Switzerland or Romania at all, and no fixtures for Finland
# or Ireland. new/<CODE>.csv is every match since 2012; new_league_fixtures.csv
# is the next round, refreshed weekly. Only the result and fixture columns are
# read. The bookmaker columns in the same files are ignored: the board is the
# model's own read.
#
# A league listed here takes ALL its data from this source, history and
# fixtures alike, so its clubs are spelled one way throughout. Mixing it with
# openfootball's history would put two spellings of every club in one table.
#
# Times are UK local (checked 27 Sep 2026: Seattle v Real Salt Lake is 02:30
# here, 01:30Z on ESPN), so rows carry tz and kickoff_utc converts them.
FDX_BASE = "https://www.football-data.co.uk"
FDX = {  # code: (file, country, league) as the files name them
    "pol.1": ("POL", "Poland", "Ekstraklasa"),
    "ch.1": ("SWZ", "Switzerland", "Super League"),
    "rou.1": ("ROU", "Romania", "Superliga"),
    "fin.1": ("FIN", "Finland", "Veikkausliiga"),
    "irl.1": ("IRL", "Ireland", "Premier Division"),
}
_FDX_CACHE, _FDX_LOCK = {}, threading.Lock()


def _fdx_keep_path(path):
    return os.path.join(AF_CACHE_DIR, "fdx-" + re.sub(r"[^a-zA-Z0-9._-]", "_", path.strip("/")))


def _fdx_last_good(path):
    """The last copy of a football-data.co.uk file that downloaded cleanly, or ""."""
    try:
        with open(_fdx_keep_path(path), encoding="utf-8") as fh:
            return fh.read()
    except OSError:
        return ""


def _fdx_text(path, cache_dir=None):
    """One file, fetched once per build however many seasons ask for it.

    These files are the only source for Poland, Switzerland, Romania, Finland
    and Ireland, so an outage used to leave five leagues with no history and
    no fixtures, silently. A good download is now kept in .afcache (which CI
    persists); when every retry fails the last good copy is used, with a
    warning, and is not remembered as the answer so a later call tries again."""
    with _FDX_LOCK:
        if path in _FDX_CACHE:
            return _FDX_CACHE[path]
    req = urllib.request.Request(FDX_BASE + path, headers={"User-Agent": "football-almanac/1.0"})
    try:
        text = _open(req, 40).decode("utf-8-sig", "replace")
    except urllib.error.HTTPError as e:
        if not 400 <= e.code < 500:
            return _fdx_fallback(path)    # outage after retries: not remembered as empty
        text = ""                         # file genuinely absent
    except Exception:
        return _fdx_fallback(path)        # outage after retries: not remembered as empty
    if text:
        try:
            os.makedirs(AF_CACHE_DIR, exist_ok=True)
            tmp = f"{_fdx_keep_path(path)}.{os.getpid()}.{threading.get_ident()}.tmp"
            with open(tmp, "w", encoding="utf-8") as fh:
                fh.write(text)
            os.replace(tmp, _fdx_keep_path(path))
        except OSError:
            pass                          # a failed cache write never fails the build
    with _FDX_LOCK:
        _FDX_CACHE[path] = text
    return text


def _fdx_fallback(path):
    old = _fdx_last_good(path)
    if old:
        age = (time.time() - os.path.getmtime(_fdx_keep_path(path))) / 86400
        print(f"WARNING: football-data.co.uk {path} unreachable: using the last good copy "
              f"({age:.1f} days old)", file=sys.stderr)
    else:
        print(f"WARNING: football-data.co.uk {path} unreachable and no earlier copy: "
              f"its leagues have no data this run", file=sys.stderr)
    return old


def _fdx_date(s):
    try:
        d, m, y = s.strip().split("/")
        y = int(y) + (2000 if len(y) == 2 else 0)
        return f"{y:04d}-{int(m):02d}-{int(d):02d}"
    except Exception:
        return None


def _fdx_season(season):
    """"2025-26" -> "2025/2026"; "2026" -> "2026"."""
    if "-" in season:
        y = int(season.split("-")[0])
        return f"{y}/{y + 1}"
    return season


def fdx_rows(code, season, cache_dir=None):
    """Every match of one season, played or not, as fixture rows."""
    f, country, league = FDX[code]
    want = _fdx_season(season)
    out = []
    for r in csv.DictReader(io.StringIO(_fdx_text(f"/new/{f}.csv", cache_dir))):
        if (r.get("Season") or "").strip() != want or (r.get("League") or "").strip() != league:
            continue
        d = _fdx_date(r.get("Date") or "")
        home, away = clean_name(r.get("Home") or ""), clean_name(r.get("Away") or "")
        if not d or not home or not away:
            continue
        try:
            hg, ag = int(r["HG"]), int(r["AG"])
        except (KeyError, TypeError, ValueError):
            hg = ag = None
        out.append({"date": d, "time": (r.get("Time") or "").strip() or None,
                    "tz": "Europe/London", "round": None,
                    "home": home, "away": away, "hg": hg, "ag": ag})
    return out


# 14 Dec 2026: what the next-round file held on this run, for the build log's
# "football-data next round:" line (build.fdx_next_line). No Swiss, Polish or
# Romanian league fixture has reached the board or the prediction archive
# since August (0 of 1,233 rows on 13 Dec) though their tables fill, so the
# line names the file's shape and the Country / League pairs it carries.
FDX_NEXT = {}


def _fdx_delim(text):
    """The next-round file's delimiter, read from its header line: a tab when
    the header has one, else a comma. The file was read as tab-separated from
    27 Sep 2026, but football-data writes it with commas (the first CI read of
    the "football-data next round:" line, 14 Dec 2026: 50 rows, header
    "Country,League,Date,Time,Home,Away,..."), so every row came back as one
    field and no Swiss, Polish, Romanian, Finnish or Irish fixture reached the
    board."""
    first = (text or "").splitlines()[:1]
    return "\t" if first and "\t" in first[0] else ","


def fdx_next_read(text):
    """The next-round file's header, delimiter, row count and Country / League
    pairs, as read with the delimiter fdx_upcoming uses."""
    rd = csv.DictReader(io.StringIO(text or ""), delimiter=_fdx_delim(text))
    pairs, n = {}, 0
    for r in rd:
        n += 1
        k = ((r.get("Country") or "").strip(), (r.get("League") or "").strip())
        pairs[k] = pairs.get(k, 0) + 1
    first = (text or "").splitlines()[:1]
    return {"bytes": len(text or ""), "rows": n, "fields": list(rd.fieldnames or []),
            "tabs": "\t" in (first[0] if first else ""), "pairs": pairs}


def fdx_upcoming(code, cache_dir=None):
    """The next round from new_league_fixtures.csv (comma-separated; a tab
    header still reads, _fdx_delim)."""
    _, country, league = FDX[code]
    text = _fdx_text("/new_league_fixtures.csv", cache_dir)
    if "file" not in FDX_NEXT:
        FDX_NEXT["file"] = fdx_next_read(text)
    out = []
    for r in csv.DictReader(io.StringIO(text), delimiter=_fdx_delim(text)):
        if (r.get("Country") or "").strip() != country or (r.get("League") or "").strip() != league:
            continue
        d = _fdx_date(r.get("Date") or "")
        home, away = clean_name(r.get("Home") or ""), clean_name(r.get("Away") or "")
        if d and home and away:
            out.append({"date": d, "time": (r.get("Time") or "").strip() or None,
                        "tz": "Europe/London", "round": None,
                        "home": home, "away": away, "hg": None, "ag": None})
    return out


# --- API-Football (paid, API_FOOTBALL_KEY) ----------------------------------
#
# Bought 30 Sep 2026 (claude/data-expansion-plan.md) to reach divisions no free
# source carries. Like FDX, one source per league for history and fixtures
# both, so each league has exactly one spelling. Kick-offs come back in UTC.
# No key (a local run without it) means these leagues have no data and are
# logged as missing, never guessed.
AF_BASE = "https://v3.football.api-sports.io"
AF = {  # code: API-Football league id
    # Steps 1-2 moved here 30 Sep 2026: the free sources held 296 of 552
    # National League games for 2025/26 and none at all for North or South,
    # so those clubs were rated off a half season or a season out of date.
    "en.5": 43,      # National League
    "en.6n": 50,     # National League North
    "en.6s": 51,     # National League South
    "en.7sc": 931,   # Southern League Premier Central (step 3)
    "en.7ss": 60,    # Southern League Premier South
    "en.7i": 58,     # Isthmian League Premier
    "en.7n": 59,     # Northern Premier League Premier
}
# The discovery-replay leagues (engine.AF_EXTRA, af-leagues.json).
import engine as _E
AF.update({e["code"]: e["id"] for e in _E.AF_EXTRA})
AF_EXTRA = {e["code"] for e in _E.AF_EXTRA}
# Domestic cups (engine.AF_CUPS, current/af-cups.json). Read off one shared
# pool of fixtures by date (af_cup_pool), not one call per cup per build.
AF_CUPS = set(_E.AF_CUPS)
AF.update({c: _E.LEAGUES[c]["afId"] for c in AF_CUPS})
AF_U21_START = set(_E.AF_U21)
AF.update({c: _E.LEAGUES[c]["afId"] for c in AF_U21_START})
# Replayed below the Daily List bar: board and reserve only, and kept out of
# the shared calibration fit (build.NO_LIST, tune.codes).
AF_BOARD_ONLY = {"en.7sc", "en.7ss", "en.7i", "en.7n"}
# Top flights that ESPN, openfootball and football-data.co.uk do not carry
# (claude/free-source-search-2026-10-05.md), fed from API-Football instead.
# UAE is not here: its Pro League already arrives as af.301 (AF_EXTRA).
# Board only until replayed (build.NEW_BOARD_ONLY), out of the calibration fit
# (tune.codes). Current seasons ride the shared date pool, so no per-build
# calls; the two finished seasons each cost one call, once, then sit on disk.
AF_NEW = {"hrv.1": 210, "hun.1": 271, "srb.1": 286, "ukr.1": 333, "kr.1": 292}
AF.update(AF_NEW)
AF_PLAYED = {"FT", "AET", "PEN"}          # full time reached; the 90-minute score is used
AF_DEAD = {"PST", "CANC", "ABD", "AWD", "WO", "SUSP", "INT"}
_AF_CACHE, _AF_LOCK = {}, threading.Lock()
# One lock per API path: two threads asking for the same thing at once wait
# for the one call, not make two (7 Oct 2026: unlocked, parallel league
# threads each fetched the same days and one run spent 2,717 calls).
_AF_PATH_LOCKS = {}


_AF_PACE, _AF_NEXT = 0.25, [0.0]   # Pro allows 5 calls a second; keep under it
# The free tier (the Pro plan lapsed, 30 Nov 2026) allows 10 calls a minute.
# Paced at 0.25 s, groupings.py's one-fixture price calls met the minute limit
# on 2 Dec 2026 and gave up on 25 Card-first legs after 42 s of retries each
# (12 minutes of build, nothing priced). A minute limit under AF_SLOW_MINUTE,
# read from the reply's x-ratelimit-limit header or told by a second refusal
# in a row, slows the run to one call every 60/limit + AF_SLOW_MARGIN seconds,
# and a repeated refusal waits out the minute (AF_MINUTE_WAIT) before its retry.
# claude/af-free-tier-pace-2026-12-02.md
AF_SLOW_MINUTE = 60        # a minute limit under this is not the Pro plan's
AF_SLOW_MARGIN = 0.5
AF_FREE_MINUTE = 10        # the free tier's minute limit, when no header says
AF_MINUTE_WAIT = 61
_AF_SLOW = [0.0]           # the run's slower pace once the minute limit is known


def af_minute_pace(limit):
    """Seconds between calls for a per-minute limit; 0.0 when it is the Pro
    plan's (or unknown)."""
    if not isinstance(limit, int) or limit <= 0 or limit >= AF_SLOW_MINUTE:
        return 0.0
    return 60.0 / limit + AF_SLOW_MARGIN


def _af_slow_to(limit):
    pace = af_minute_pace(limit)
    if pace > _AF_SLOW[0]:
        first = _AF_SLOW[0] == 0.0
        _AF_SLOW[0] = pace
        if first:
            print(f"  API-Football allows {limit} calls a minute: one call every {pace:.1f}s for the rest of this run",
                  file=sys.stderr)


_AF_SPENT = [False]   # the day's allowance is gone: stop calling for the rest of this run
AF_USAGE = {"calls": 0, "left": None, "limit": None}

# The free tier's reserve for the Card's prices (2 Dec 2026). On 100 calls a
# day the first build of the UTC day spent them in script order: nametest 23,
# build 50, score 20, leaving groupings.py's one-fixture price calls (Card-
# reachable legs first, `call_order`) about seven. A script that has not
# claimed priority (`af_priority`) stops calling once the day's limit, read
# from the reply's x-ratelimit-requests-limit, is under AF_PRO_DAY_MIN and
# AF_PRICE_RESERVE or fewer calls are left; its pools keep their last copy, as
# for a spent allowance. On the Pro plan nothing changes.
# claude/af-free-reserve-2026-12-02.md
AF_PRICE_RESERVE = 40
_AF_PRIORITY = [False]
_AF_RESERVED = [False]


def af_priority(on=True):
    """This run's calls may use the reserve (groupings.py's price calls)."""
    _AF_PRIORITY[0] = bool(on)


def _af_reserve_hit():
    """True when this run should leave the rest of the day's calls to the
    Card's price calls. Call with _AF_LOCK held."""
    if _AF_PRIORITY[0]:
        return False
    if _AF_RESERVED[0]:
        return True
    lim, left = AF_USAGE.get("limit"), AF_USAGE.get("left")
    if not isinstance(lim, int) or lim >= AF_PRO_DAY_MIN or not isinstance(left, int) or left > AF_PRICE_RESERVE:
        return False
    _AF_RESERVED[0] = True
    print(f"  API-Football: {left} of {lim} calls left today, kept for the Card's prices; "
          f"no more calls by {os.path.basename(sys.argv[0])} this run", file=sys.stderr)
    return True
AF_PAGING = {}   # path -> the response's "paging" block, for paged endpoints (/odds)


# The allowance resets at 00:00 UTC. Once a script hears it is gone, it leaves
# a marker in .afcache for the UTC day, so the next script in the run, and any
# build later that day, does not spend a call to hear it again (6 Oct 2026).
def _spent_marker():
    return os.path.join(AF_CACHE_DIR, f"spent-{datetime.now(timezone.utc).date().isoformat()}")


AF_SPENT_TTL = 90 * 60   # honour the marker this long, then try one call again (30 Oct 2026)


def _af_spent_today():
    """The marker says the allowance was gone, but it may have been renewed
    since (30 Oct 2026: the Pro plan lapsed, was renewed within the hour, and
    every build for the rest of the day still trusted the morning's marker).
    After AF_SPENT_TTL one call is spent to find out; a 'spent' answer writes
    the marker afresh."""
    path = _spent_marker()
    try:
        return time.time() - os.path.getmtime(path) < AF_SPENT_TTL
    except OSError:
        return False


def _af_mark_spent():
    try:
        os.makedirs(os.path.dirname(_spent_marker()), exist_ok=True)
        open(_spent_marker(), "w").close()
    except OSError:
        pass


def _af_usage_line():
    if AF_USAGE["calls"] or _AF_SPENT[0]:
        left = AF_USAGE["left"]
        print(f"  API-Football: {AF_USAGE['calls']} calls by {os.path.basename(sys.argv[0])}"
              + (f", {left} left today" if left is not None else "")
              + ("; allowance used up" if _AF_SPENT[0] else "")
              + ("; stood down for the Card's reserve" if _AF_RESERVED[0] and not _AF_SPENT[0] else ""),
              file=sys.stderr)


atexit.register(_af_usage_line)


def _af_get(path):
    """One API call, cached for the build. [] on any failure or missing key.

    Paced and retried: the plan refuses more than 5 calls a second with an
    error body, and on 30 Sep 2026 a parallel first build lost 46 leagues
    that way, each quietly read as "no data". A refused call is retried, and
    a failure is never remembered as an empty answer."""
    key = os.environ.get("API_FOOTBALL_KEY")
    if not key or _AF_SPENT[0]:
        return []
    with _AF_LOCK:
        if path in _AF_CACHE:
            return _AF_CACHE[path]
        plock = _AF_PATH_LOCKS.setdefault(path, threading.Lock())
    with plock:
        return _af_get_once(path, key)


def _af_get_once(path, key):
    with _AF_LOCK:
        if path in _AF_CACHE:        # answered while this thread waited
            return _AF_CACHE[path]
        if _AF_SPENT[0] or _af_reserve_hit():
            return []
    if _af_spent_today():
        with _AF_LOCK:
            _AF_SPENT[0] = True
        return []
    req = urllib.request.Request(AF_BASE + path, headers={"x-apisports-key": key,
                                                          "User-Agent": "football-almanac/1.0"})
    for attempt in range(6):
        with _AF_LOCK:
            wait = _AF_NEXT[0] - time.time()
            _AF_NEXT[0] = max(time.time(), _AF_NEXT[0]) + max(_AF_PACE, _AF_SLOW[0])
        if wait > 0:
            time.sleep(wait)
        try:
            resp = urllib.request.urlopen(req, timeout=40)
            doc = json.loads(resp.read().decode("utf-8"))
            hdrs = getattr(resp, "headers", None)
            left = hdrs.get("x-ratelimit-requests-remaining") if hasattr(hdrs, "get") else None
            per_min = hdrs.get("x-ratelimit-limit") if hasattr(hdrs, "get") else None
            per_day = hdrs.get("x-ratelimit-requests-limit") if hasattr(hdrs, "get") else None
            with _AF_LOCK:
                AF_USAGE["calls"] += 1
                if isinstance(left, str) and left.isdigit():
                    AF_USAGE["left"] = int(left)
                if isinstance(per_day, str) and per_day.isdigit():
                    AF_USAGE["limit"] = int(per_day)
                if isinstance(per_min, str) and per_min.isdigit():
                    _af_slow_to(int(per_min))
        except Exception:
            time.sleep(1 + attempt)
            continue
        errs = doc.get("errors")
        if errs:
            # {"requests": "...request limit for the day..."} is the daily
            # allowance, not a burst limit: retrying it cost a 3-hour build on
            # 5 Oct 2026. Stop calling for the rest of the run instead.
            if isinstance(errs, dict) and "requests" in errs and "rateLimit" not in errs:
                with _AF_LOCK:
                    first = not _AF_SPENT[0]
                    _AF_SPENT[0] = True
                    AF_USAGE["left"] = 0     # the header can still read 7499 on a refusal
                if first:
                    print(f"  API-Football daily allowance used up; no more calls this run ({errs['requests']})",
                          file=sys.stderr)
                    _af_mark_spent()
                return []
            if "rateLimit" in str(errs) or "requests" in str(errs).lower():
                if attempt == 0:
                    time.sleep(2)             # a burst on the Pro plan clears at once
                else:
                    # refused twice running: a minute limit (the free tier).
                    # Slow the run and wait the minute out, not 42 s of retries.
                    with _AF_LOCK:
                        _af_slow_to(AF_FREE_MINUTE)
                    time.sleep(AF_MINUTE_WAIT)
                continue
            return []                     # a real refusal (bad key, plan): not retried, not cached
        out = doc.get("response") or []
        with _AF_LOCK:
            _AF_CACHE[path] = out
            if isinstance(doc.get("paging"), dict):
                AF_PAGING[path] = doc["paging"]
        return out
    print(f"  API-Football gave up on {path} after retries", file=sys.stderr)
    return []


# The plan behind the key (1 Dec 2026). The Pro plan (7,500 calls a day) has
# lapsed to the free tier (100 a day) on its monthly date twice, 30 Oct and
# 30 Nov 2026, and both times the builds only said "allowance used up", which
# reads like a busy day: the board, prices, kick-off times and Czech results
# ran on the last copy until someone noticed. /status does not count against
# the daily quota (API-Football's documentation), so every build reads it and
# says plainly when the plan has dropped or is about to end.
# claude/af-plan-lapse-2026-12-01.md
AF_PRO_DAY_MIN = 1000      # a daily limit under this is not the Pro plan
AF_PLAN_WARN_DAYS = 3      # warn this many days before the subscription ends
_AF_STATUS = {}


def af_status():
    """{"plan", "end", "active", "limitDay", "used"} from /status, or None
    without a key or on any failure. Called once a run; never counted, never
    blocked by the spent marker (it is how a lapse is told from a busy day)."""
    if "v" in _AF_STATUS:
        return _AF_STATUS["v"]
    key = os.environ.get("API_FOOTBALL_KEY")
    out = None
    if key:
        try:
            req = urllib.request.Request(AF_BASE + "/status", headers={"x-apisports-key": key,
                                                                         "User-Agent": "football-almanac/1.0"})
            doc = json.loads(urllib.request.urlopen(req, timeout=20).read().decode("utf-8"))
            out = af_status_from(doc)
            if out is None:
                # 1 Dec 2026: the first build after this shipped printed no
                # plan line; say what /status answered (its words, never the key)
                _AF_STATUS["why"] = af_status_why(doc)
        except Exception as e:
            out = None
            _AF_STATUS["why"] = type(e).__name__
    _AF_STATUS["v"] = out
    return out


def af_status_why(doc):
    """Why a /status body gave no plan, in a line: its errors, else its shape."""
    errs = (doc or {}).get("errors")
    if errs:
        items = errs.items() if isinstance(errs, dict) else enumerate(errs if isinstance(errs, list) else [errs])
        return "; ".join(f"{k}: {str(v)[:160]}" for k, v in items)
    r = (doc or {}).get("response")
    return f"no subscription in the answer (response is {type(r).__name__})"


def af_status_from(doc):
    """The /status body read into a small dict (None when it says nothing)."""
    r = (doc or {}).get("response")
    if not isinstance(r, dict):
        return None
    sub, req = r.get("subscription") or {}, r.get("requests") or {}
    lim = req.get("limit_day")
    return {"plan": sub.get("plan"), "end": (sub.get("end") or "")[:10] or None,
            "active": sub.get("active"),
            "limitDay": lim if isinstance(lim, int) else None,
            "used": req.get("current") if isinstance(req.get("current"), int) else None}


AF_PRO_USE_DAY = 800       # about what the builds spend a day on the Pro plan


def af_plan_warnings(st, today, why=None):
    """Plain sentences for a lapsed, inactive or ending plan; [] when all is
    well or nothing is known. `today` is a date. `why` is af_status_why's line
    when /status gave no plan: it is refused for the day's request limit too
    (the first CI read, 1 Dec 2026), and the builds spend about
    AF_PRO_USE_DAY of the Pro plan's 7,500, so that refusal is the lapse."""
    if not st:
        if why and why.startswith("requests:") and "request limit" in why:
            return [f"API-Football refused even /status for the day's request limit, which the builds "
                    f"(about {AF_PRO_USE_DAY} calls a day) never reach on the Pro plan: the plan has most likely "
                    "lapsed; football prices, kick-off times and Czech results run on the last copy until it is "
                    "renewed at dashboard.api-football.com"]
        return []
    out = []
    if st.get("active") is False:
        out.append(f"API-Football subscription is inactive (plan {st.get('plan') or 'unknown'}): "
                   "renew it at dashboard.api-football.com")
    lim = st.get("limitDay")
    if lim is not None and lim < AF_PRO_DAY_MIN:
        out.append(f"API-Football daily limit is {lim} (plan {st.get('plan') or 'unknown'}): the Pro plan has lapsed; "
                   "football prices, kick-off times and Czech results run on the last copy until it is renewed")
    end = st.get("end")
    if end and not out:
        try:
            left = (datetime.fromisoformat(end).date() - today).days
        except ValueError:
            left = None
        if left is not None and left <= AF_PLAN_WARN_DAYS:
            out.append(f"API-Football plan {st.get('plan') or ''} ends {end}"
                       + (" (today)" if left == 0 else f" (in {left} day{'s' if left != 1 else ''})" if left > 0
                          else f" ({-left} day{'s' if left != -1 else ''} ago)")
                       + ": check the renewal at dashboard.api-football.com")
    return out


AF_CACHE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".afcache")


def _af_season(code, year, current):
    """A finished season never changes, so it is kept on disk (.afcache/, and
    the Actions cache in CI): with 240+ leagues this keeps a build to about one
    call per league, well inside the daily allowance."""
    path = os.path.join(AF_CACHE_DIR, f"{AF[code]}-{year}.json")
    if not current and os.path.exists(path):
        try:
            return json.load(open(path))
        except Exception:
            pass
    # A finished season the API has nothing for is asked again only weekly,
    # not every build (6 Oct 2026: each one was a call per build).
    empty = path[:-5] + ".empty"
    if not current and os.path.exists(empty) and time.time() - os.path.getmtime(empty) < 7 * 86400:
        return []
    rows = _af_get(f"/fixtures?league={AF[code]}&season={year}")
    if not current and rows:
        os.makedirs(AF_CACHE_DIR, exist_ok=True)
        json.dump(rows, open(path, "w"), separators=(",", ":"))
    elif not current and not _AF_SPENT[0] and os.environ.get("API_FOOTBALL_KEY") \
            and f"/fixtures?league={AF[code]}&season={year}" in _AF_CACHE:
        # cached as an answer, so the call succeeded and the season is empty
        os.makedirs(AF_CACHE_DIR, exist_ok=True)
        open(empty, "w").close()
    return rows


# --- API-Football domestic cups (6 Oct 2026) ---------------------------------
#
# Douglas asked for every domestic cup in the world. One /fixtures call per
# cup per build would be ~200 more calls a build, and with twenty-odd builds
# on a busy day the 7,500 daily allowance would run out before the leagues
# were fetched. So the cups share one pool: /fixtures?date=D returns every
# fixture worldwide on D in a single call, and a cup's rows are read out of
# it. A finished day is kept on disk for good; a live or future day for
# AF_DAY_TTL seconds, so the second build pass and score.py in the same run
# cost nothing.
AF_CUP_BACK, AF_CUP_AHEAD = 12, 8         # results to grade, fixtures to price
AF_DAY_TTL = 45 * 60
AF_FRUGAL_TTL = 24 * 3600   # a push-triggered build reuses a day this old (30 Oct 2026)
# 16 Nov 2026 (QA): day files finished before the half time was kept
# (_compact's 11th and 12th fields) are asked for once more, up to
# HT_REFETCH_MAX a process and HT_BACK_DAYS back, on scheduled builds only
# (never AF_FRUGAL), so periods.py can keep this season's half-time scores.
# About 170 calls once, a few builds' worth, against a 7,500 daily allowance.
HT_BACK_DAYS = 180
HT_REFETCH_MAX = 25
_HT_REFETCH = {"n": 0}
_HT_LOCK = threading.Lock()


def _ht_refetch(d, doc, today):
    rows = doc.get("rows") or []
    if not rows or len(rows[0]) > 11 or os.environ.get("AF_FRUGAL") or d < today - timedelta(days=HT_BACK_DAYS):
        return False
    with _HT_LOCK:
        if _HT_REFETCH["n"] >= HT_REFETCH_MAX:
            return False
        _HT_REFETCH["n"] += 1
        return True
_AF_POOL = {}
_AF_POOL_LOCK = threading.Lock()   # a pool is built once, by one thread; the rest wait for it

# Not domestic senior cups: youth, women's, one-off super cups, friendlies,
# qualifying rounds of other competitions.
_CUP_SKIP = re.compile(
    r"\b(u-?\d{2}|under ?\d{2}|youth|junior|juniors|reserve|reserves|women|womens|feminin\w*|"
    r"femenin\w*|frauen|ladies|girls|super ?cup|supercup|supercopa|supercoppa|super coupe|"
    r"superkupa|supercupa|shield|charity|trophee des champions|friendl\w*|play-?offs?|"
    r"qualif\w*|premier league 2|amateur)\b", re.I)


def af_cup_wanted(league, country):
    """Whether an API-Football /leagues entry is a senior domestic cup."""
    if (league.get("type") or "").lower() != "cup":
        return False
    if not country or country.lower() in ("world", "europe", "asia", "africa",
                                          "south-america", "north-america", "oceania"):
        return False
    return not _CUP_SKIP.search(league.get("name") or "")


def af_refresh_cups(path=None, max_age_days=3, log=None):
    """Find every current senior domestic cup (one /leagues call) and keep the
    list in current/af-cups.json. Entries are only ever added or updated, never
    dropped, so an archived prediction keeps its competition. A country with no
    rated league is left out: both sides would come back unrated and every
    tie would be dropped at the publish gate anyway. Returns new entries."""
    path = path or _E.AF_CUPS_FILE
    try:
        doc = json.load(open(path))
    except Exception:
        doc = {"cups": []}
    fresh = doc.get("checked") and (time.time() - doc["checked"]) < max_age_days * 86400
    if fresh or not os.environ.get("API_FOOTBALL_KEY"):
        return []
    resp = _af_get("/leagues?type=cup&current=true")
    if not resp:
        return []
    rated = {_E.canon_country(m["country"]) for m in _E.LEAGUES.values()
             if not m.get("cup") and not m.get("international")}
    have = {e["code"]: e for e in doc.get("cups", [])}
    new, skipped = [], set()
    for item in resp:
        lg, ct = item.get("league") or {}, (item.get("country") or {}).get("name") or ""
        if not lg.get("id") or not af_cup_wanted(lg, ct):
            continue
        country = _E.canon_country(ct)
        if country not in rated:
            skipped.add(country)
            continue
        season = next((x.get("year") for x in item.get("seasons") or [] if x.get("current")), None)
        code = f"afc.{lg['id']}"
        e = {"code": code, "id": lg["id"], "name": lg["name"], "country": country, "season": season}
        if code not in have:
            new.append(e)
        have[code] = e
    doc = {"note": "Domestic cups found on API-Football by sources.af_refresh_cups; written by the build.",
           "checked": int(time.time()), "cups": sorted(have.values(), key=lambda e: (e["country"], e["name"]))}
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(doc, f, ensure_ascii=False, indent=0)
    if log is not None:
        log.append(f"{len(have)} domestic cups on file ({len(new)} new); "
                   f"{len(skipped)} countries skipped with no rated league")
    return new


def af_season_codes():
    """The leagues whose season API-Football decides: the discovery-replay
    set and the hand-set top flights (not cups, not Premier League 2)."""
    return sorted(set(AF_EXTRA) | set(AF_NEW))


def af_refresh_seasons(path=None, max_age_days=3, log=None):
    """Ask /leagues (one call, at most every three days) which season each
    API-Football league is playing now and keep it in current/af-seasons.json.
    Until 25 Oct 2026 the seasons in af-leagues.json were static, 23 had
    rolled, and each of those leagues quietly fetched a finished season and
    left the board (bug 5, claude/full-review-2026-10-25.md). A league the
    API lists with no current season is logged as a WARNING and keeps its
    configured season, so a finished one is never fetched silently (rule 6).
    Returns the document, or the one on file."""
    path = path or _E.AF_SEASONS_FILE
    try:
        with open(path) as f:
            doc = json.load(f)
    except Exception:
        doc = {}
    fresh = doc.get("checked") and (time.time() - doc["checked"]) < max_age_days * 86400
    if fresh or not os.environ.get("API_FOOTBALL_KEY"):
        return doc
    resp = _af_get("/leagues?type=league")
    if not resp:
        return doc
    by_id = {}
    for item in resp:
        lg = item.get("league") or {}
        if lg.get("id"):
            by_id[int(lg["id"])] = item.get("seasons") or []
    seasons = dict(doc.get("seasons") or {})
    for code in af_season_codes():
        lid = AF.get(code)
        if lid not in by_id:
            if log is not None:
                log.append(f"WARNING: {code} (AF id {lid}) not in /leagues; season {_E.LEAGUES[code].get('season')} kept")
            continue
        cur = next((x for x in by_id[lid] if x.get("current")), None)
        if not cur or not cur.get("year"):
            if log is not None:
                log.append(f"WARNING: {code} no current season")
            seasons.pop(code, None)
            continue
        start, end = (cur.get("start") or "")[:4], (cur.get("end") or "")[:4]
        split = (start != end) if (start and end) else None
        seasons[code] = {"current": int(cur["year"]), "split": split,
                         "years": sorted({x.get("year") for x in by_id[lid] if x.get("year")})}
    doc = {"note": "API-Football's current season per wider league (sources.af_refresh_seasons); written by the build.",
           "checked": int(time.time()), "seasons": seasons}
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(doc, f, ensure_ascii=False, indent=0)
    if log is not None:
        log.append(f"{len(seasons)} API-Football league seasons on file")
    return doc


# --- Academy (U21) sides: Premier League 2 (6 Oct 2026) ----------------------
#
# EFL Trophy group games pit every Category One academy's U21 side against
# League One and Two clubs. Until today "Sunderland U21" matched Sunderland
# and was priced as the Premier League first team; since the youth guard in
# match_team those ties are unrated and dropped. Their own league, Premier
# League 2, gives U21 sides a rating; build.fit_u21 then sets how strong that
# league is against the senior game from last season's EFL Trophy ties.
AF_U21 = set(AF_U21_START)
_U21_NAME = re.compile(r"^premier league 2\b", re.I)


def af_refresh_u21(path=None, max_age_days=7, log=None):
    """Find Premier League 2 and the EFL Trophy on API-Football (one
    /leagues?country=England call a week) and keep them in current/af-u21.json.
    Returns the document, or the one on file."""
    path = path or _E.AF_U21_FILE
    try:
        with open(path) as f:
            doc = json.load(f)
    except Exception:
        doc = {}
    fresh = doc.get("checked") and (time.time() - doc["checked"]) < max_age_days * 86400
    if fresh or not os.environ.get("API_FOOTBALL_KEY"):
        return doc
    resp = _af_get("/leagues?country=England")
    if not resp:
        return doc
    leagues, trophy = [], None
    for item in resp:
        lg = item.get("league") or {}
        years = sorted({x.get("year") for x in item.get("seasons") or [] if x.get("year")})
        cur = next((x.get("year") for x in item.get("seasons") or [] if x.get("current")), None)
        if (lg.get("type") or "").lower() == "league" and _U21_NAME.search(lg.get("name") or ""):
            leagues.append({"code": f"afu.{lg['id']}", "id": lg["id"], "name": lg["name"],
                            "current": cur, "years": years})
        if (lg.get("type") or "").lower() == "cup" and (lg.get("name") or "").lower() in ("efl trophy", "football league trophy"):
            trophy = {"id": lg["id"], "years": years}
    if not leagues:
        return doc
    doc = {"note": "Premier League 2 and the EFL Trophy on API-Football; written by the build (sources.af_refresh_u21).",
           "checked": int(time.time()), "leagues": leagues, "trophy": trophy}
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(doc, f, ensure_ascii=False, indent=0)
    if log is not None:
        log.append(f"{len(leagues)} Premier League 2 competition(s); EFL Trophy id {trophy and trophy['id']}")
    return doc


def register_u21(doc):
    """Make Premier League 2 usable in this run. Returns the codes added."""
    added = _E.register_u21(doc)
    for c in added:
        AF[c] = _E.LEAGUES[c]["afId"]
        AF_U21.add(c)
    return added


def af_season_by_id(lid, year):
    """A finished season of any API-Football competition by id: one call,
    then on disk for good."""
    path = os.path.join(AF_CACHE_DIR, f"{lid}-{year}.json")
    if os.path.exists(path):
        try:
            with open(path) as f:
                return json.load(f)
        except Exception:
            pass
    rows = _af_get(f"/fixtures?league={lid}&season={year}")
    if rows:
        os.makedirs(AF_CACHE_DIR, exist_ok=True)
        with open(path, "w") as f:
            json.dump(rows, f, separators=(",", ":"))
    return rows


def register_new_cups(entries):
    """Make freshly found cups usable in this run."""
    added = _E.register_cups(entries)
    for c in added:
        AF[c] = _E.LEAGUES[c]["afId"]
        AF_CUPS.add(c)
    return added


def _compact(f):
    """The fields this project reads from a fixture, as a short list."""
    fx, lg = f.get("fixture") or {}, f.get("league") or {}
    tm, ft = f.get("teams") or {}, (f.get("score") or {}).get("fulltime") or {}
    ht = (f.get("score") or {}).get("halftime") or {}
    # The country rides tenth (20 Oct 2026): af_rows checks it for the hand-set
    # AF_NEW ids, and without it every current-season row of those five
    # leagues was dropped as "wrong country". Day files written before then
    # have nine fields and expand with no country.
    return [lg.get("id"), lg.get("season"), fx.get("id"), fx.get("date"),
            (fx.get("status") or {}).get("short"), (tm.get("home") or {}).get("name"),
            (tm.get("away") or {}).get("name"), ft.get("home"), ft.get("away"), lg.get("country"),
            # 16 Nov 2026: the half-time score rides last (periods.py keeps it
            # for our graded fixtures); day files written before have ten fields
            ht.get("home"), ht.get("away")]


def _expand(c):
    lid, season, fid, when, st, home, away, hg, ag = c[:9]
    country = c[9] if len(c) > 9 else None
    league = {"id": lid, "season": season}
    if country:
        league["country"] = country
    score = {"fulltime": {"home": hg, "away": ag}}
    if len(c) > 11 and c[10] is not None and c[11] is not None:
        score["halftime"] = {"home": c[10], "away": c[11]}
    return {"league": league, "fixture": {"id": fid, "date": when, "status": {"short": st}},
            "teams": {"home": {"name": home}, "away": {"name": away}}, "score": score}


def _af_day(d):
    """Every API-Football fixture on one UTC date, cached on disk.

    One /fixtures?date= call answers for every league at once, so this is the
    one way the project reads API-Football's current seasons (6 Oct 2026: the
    per-league calls, ~240 a build and three passes a run, spent the whole
    7,500 daily allowance by mid-afternoon). A finished day is kept for good;
    an open one (yesterday, today, the week ahead) for AF_DAY_TTL, so every
    script in one run and any run inside that time share it. Kept gzipped and
    trimmed to the fields read (_compact) so a season of days stays small."""
    path = os.path.join(AF_CACHE_DIR, f"day-{d.isoformat()}.json.gz")
    today = date.today()
    stale = None
    if os.path.exists(path):
        age = time.time() - os.path.getmtime(path)
        try:
            with gzip.open(path, "rt", encoding="utf-8") as fh:
                doc = json.load(fh)
            stale = [_expand(c) for c in doc.get("rows") or []]
            # 30 Oct 2026: AF_FRUGAL (a push-triggered build, deploy.yml) keeps a
            # day's fixtures for a day rather than 45 minutes; see odds.af_odds_day
            if doc.get("final") and _ht_refetch(d, doc, today):
                pass
            elif doc.get("final") or age < (AF_FRUGAL_TTL if os.environ.get("AF_FRUGAL") else AF_DAY_TTL):
                return stale
        except Exception:
            pass
    rows = _af_get(f"/fixtures?date={d.isoformat()}")
    if not rows and stale:
        # No answer (allowance spent, network): the last copy beats an empty
        # board. On 6 Oct 2026 the afternoon builds showed 471 games, not ~2,000.
        return stale
    if rows:
        live = any(((f.get("fixture") or {}).get("status") or {}).get("short") not in AF_PLAYED | AF_DEAD
                   for f in rows)
        # Two days on, a game still not finished was postponed or abandoned;
        # it will not change by asking again.
        final = d < today - timedelta(days=2) or (d < today - timedelta(days=1) and not live)
        os.makedirs(AF_CACHE_DIR, exist_ok=True)
        # A temp name per thread: two pools (different date windows) can ask
        # for the same day at once, and a shared name made one os.replace
        # find the file already moved (7 Oct 2026 build failure). A failed
        # cache write must never fail the build; the rows are in hand.
        tmp = f"{path}.{os.getpid()}.{threading.get_ident()}.tmp"
        try:
            with gzip.open(tmp, "wt", encoding="utf-8") as fh:
                json.dump({"final": final, "rows": [_compact(f) for f in rows]}, fh, separators=(",", ":"))
            os.replace(tmp, path)
        except OSError:
            try:
                os.remove(tmp)
            except OSError:
                pass
        rows = [_expand(_compact(f)) for f in rows]
    return rows


AF_KEEP_DAYS = 560      # day files older than this are never read again


def af_day_pool(start, end):
    """{API-Football league id: [fixture, ...]} for every day start..end."""
    key = (start, end)
    with _AF_POOL_LOCK:
        return _af_day_pool_build(key, start, end)


def _af_day_pool_build(key, start, end):
    if key not in _AF_POOL:
        try:
            cut = (date.today() - timedelta(days=AF_KEEP_DAYS)).isoformat()
            for fn in os.listdir(AF_CACHE_DIR):
                if fn.startswith("day-") and (fn[4:14] < cut or fn.endswith(".json")):
                    os.remove(os.path.join(AF_CACHE_DIR, fn))
        except OSError:
            pass
        # Newest first: if the allowance runs out part way, the days the board
        # prices and grades are in hand and only old backfill is missing.
        days = [end - timedelta(days=i) for i in range((end - start).days + 1)]
        pool = {}
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
            got = list(ex.map(_af_day, days))
        for rows in reversed(got):           # back into date order
            for f in rows:
                pool.setdefault((f.get("league") or {}).get("id"), []).append(f)
        _AF_POOL[key] = pool
    return _AF_POOL[key]


def af_cached_fixtures(start, end):
    """Every API-Football fixture start..end read from day files already on
    disk, never asking the API: a day with no file is skipped. For replays
    (build.cup_replay), which must cost no calls."""
    out, d = [], start
    while d <= end:
        path = os.path.join(AF_CACHE_DIR, f"day-{d.isoformat()}.json.gz")
        if os.path.exists(path):
            try:
                with gzip.open(path, "rt", encoding="utf-8") as fh:
                    out.extend(_expand(c) for c in json.load(fh).get("rows") or [])
            except Exception:
                pass
        d += timedelta(days=1)
    return out


def af_days_missing(start, end):
    """Days start..end with no API-Football day file on disk, or one older than
    a day while the day is still open: the fixtures the board did not get.
    Empty without a key (a local build reads no API-Football)."""
    if not os.environ.get("API_FOOTBALL_KEY"):
        return []
    out, d = [], start
    while d <= end:
        path = os.path.join(AF_CACHE_DIR, f"day-{d.isoformat()}.json.gz")
        try:
            age = time.time() - os.path.getmtime(path)
            if age > 86400 and d >= date.today() - timedelta(days=1):
                out.append(d.isoformat())
        except OSError:
            out.append(d.isoformat())
        d += timedelta(days=1)
    return out


def af_cup_pool():
    """{API-Football league id: [fixture, ...]} over the cup window."""
    today = date.today()
    return af_day_pool(today - timedelta(days=AF_CUP_BACK), today + timedelta(days=AF_CUP_AHEAD))


def af_season_window(season, today=None):
    """(first day, last day) of an API-Football season still being played, or
    None once it is over. Calendar seasons ("2026") run January to December;
    split seasons ("2026-27") are taken from 1 June, early enough for every
    league in the set, to the end of the following June."""
    today = today or date.today()
    parts = season.split("-")
    y = int(parts[0])
    if len(parts) == 1:
        start, end = date(y, 1, 1), date(y, 12, 31)
    else:
        start, end = date(y, 6, 1), date(y + 1, 6, 30)
    if end < today - timedelta(days=AF_CUP_BACK):
        return None
    if start > today:
        # 11 Nov 2026: the API marks some leagues' season in play by its later
        # year (Vietnam's V.League 1 and 2 "2027", Cameroon's Elite One and Two
        # "2027-28" in November 2026). Read from a year earlier, or the window
        # opens after it closes and the league silently leaves the board; the
        # season-year filter in af_rows still keeps only that season's matches.
        start = date(start.year - 1, start.month, start.day)
    return start, min(end, today + timedelta(days=AF_CUP_AHEAD))


def af_season_pool(season):
    """One pool from the earliest open season's start to the window's end, so
    every league reads the same cached days."""
    today = date.today()
    win = af_season_window(season, today)
    if not win:
        return None
    # The earliest start any open season needs: 1 Jan this year, or 1 June
    # last year once a split season crosses New Year.
    first = min(date(today.year, 1, 1), date(today.year - (today.month < 7), 6, 1))
    return af_day_pool(first, today + timedelta(days=AF_CUP_AHEAD))


def af_rows_from(src):
    """API-Football fixtures as this project's fixture rows."""
    out = []
    for f in src:
        st = ((f.get("fixture") or {}).get("status") or {}).get("short")
        if st in AF_DEAD:
            continue
        when = (f.get("fixture") or {}).get("date") or ""
        home = clean_name(((f.get("teams") or {}).get("home") or {}).get("name") or "")
        away = clean_name(((f.get("teams") or {}).get("away") or {}).get("name") or "")
        if len(when) < 16 or not home or not away:
            continue
        ft = (f.get("score") or {}).get("fulltime") or {}
        played = st in AF_PLAYED and ft.get("home") is not None and ft.get("away") is not None
        out.append({"date": when[:10], "time": when[11:16], "utc": True, "round": None,
                    "home": home, "away": away,
                    "hg": ft["home"] if played else None, "ag": ft["away"] if played else None})
    return out


# Leagues whose primary source has stopped scoring and that ESPN does not
# score either, read instead from the API-Football day pool the build already
# holds (18 Nov 2026). openfootball's Czech 2026-27 file stopped after 20 Sep
# and ESPN's cze.1 slug answers nothing for the season, so the Czech table had
# been flagged under Celtic's Law since 14 Nov (build.stale_leagues). The ids
# were set by hand, so a row from another country is dropped (rule 6).
AF_LAG = {"cze.1": 345}
# 20 Dec 2026: football-data.co.uk's results reach Poland's, Switzerland's and
# Romania's top flights (sources.FDX, their only source) one to three days
# after the match: the 20 Dec 07:05 UTC build still held Swiss games of 19 Dec
# and Romanian games of 18 and 19 Dec unplayed, 16 and 17 Dec's Polish games
# on 18 Dec, so tables behind core, Card-reachable leagues ran a round behind
# into the midweek rounds. The same day pool fills them under football-data's
# spelling, all or nothing on names; football-data's own result stands once
# it arrives (fill_lagging fills only unplayed rows). Finland and Ireland are
# out of season. claude/fdx-lag-api-football-2026-12-20.md.
AF_LAG.update({"pol.1": 106, "ch.1": 207, "rou.1": 283})


def af_lag_results(code, season):
    """Played fixtures of one AF_LAG league's current season from the shared
    API-Football date pool, as fixture rows. No calls beyond the pool every
    API-Football league already reads; [] without a key (a local build) or
    when the pool has none. The country check is af_rows' for AF_NEW: rows
    cached before the country was kept carry none and are judged by the rest;
    at least one must carry it and every one that does must match, or none is
    used. Returns (rows, None) or ([], reason)."""
    if code not in AF_LAG or not os.environ.get("API_FOOTBALL_KEY"):
        return [], None
    pool = af_season_pool(season)
    if not pool:
        return [], None
    return af_lag_pick(code, season, pool.get(AF_LAG[code], []))


def af_lag_pick(code, season, fixtures):
    """af_lag_results' filter on one league's pool fixtures (testable apart)."""
    year = int(season.split("-")[0])
    src = [f for f in fixtures if (f.get("league") or {}).get("season") == year]
    if not src:
        return [], None
    want = _E.canon_country(_E.LEAGUES[code]["country"])
    got = {_E.canon_country(c) for c in ((f.get("league") or {}).get("country") for f in src) if c}
    if got != {want}:
        return [], f"AF id {AF_LAG[code]} returned {sorted(got)}, expected {want}"
    return [r for r in af_rows_from(src) if r["hg"] is not None], None


# Leagues whose primary source (openfootball) dates a round nominally and gives
# no kick-off (19 Nov 2026, #417): every row of La Liga, the Süper Lig and
# Brazil's Serie A on the board had `kickoff` null and a date a day either
# side of the real one. build.fill_untimed takes the date and time from
# API-Football. Ids set by hand, so the country is checked (rule 6).
AF_UNTIMED = {"es.1": 140, "tr.1": 203, "br.1": 71}
# 19 Nov 2026 (night): Serie A's 29 Nov round reaches openfootball with no
# time either (10 of 10), so it.1 joins. The Premier League's file does carry
# times, but nominal ones: every game of the 21 and 28 Nov rounds at Saturday
# 15:00, so the 19:39 UTC build could not price Manchester City v Fulham or
# Newcastle v Arsenal (`kickoff`: API-Football has the TV times), counted
# Liverpool v Manchester United as `moved` (Sunday) and left a Card group
# holding a 12:30 game open to 15:00. For AF_RETIME leagues a timed row also
# takes API-Football's date and time when they differ (build.fill_untimed
# `retime`), under the same rules: all or nothing on names, one fixture.
# 20 Nov 2026: the 07:01 UTC build's "football kickoff:" line named two more
# timed rows the board had wrong: Sheffield United v Watford (Championship)
# at 12:30 UTC on the board, API-Football 15:00 (published listings agree:
# 3pm), and Bologna v Udinese (Serie A) at 17:00 on the board, API-Football
# 14:00. Each was unpriced (`kickoff`) and, had it been priced inside the
# 90-minute guard, would have carried the board's start into the Card. So the
# Championship joins, and Serie A moves here from AF_UNTIMED: a retime league
# also fills its untimed rows, so its 29 Nov round is still covered.
AF_RETIME = {"en.1": 39, "en.2": 40, "it.1": 135}
# 22 Nov 2026 (evening): postponed games in leagues outside the two lists
# above stayed off the board when replayed (the Primeira Liga's Braga v Gil
# Vicente, 16 Aug; Estoril v Marítimo, 8 Nov), as they are only ever read for
# rescheduling, never for times (openfootball's Portuguese file carries real
# kick-offs). build.fill_untimed(postponed_only=True) moves such a row only
# when API-Football lists its ordered pair once, in the window. Only leagues
# that play each ordered pair once a season, with no split: Scotland, Greece
# and Czechia repeat pairs after their split, so the one-listing rule fails
# there (claude/rescheduled-postponed-portugal-2026-11-22.md).
# 22 Nov 2026 (night): Scotland, Greece and Czechia join under AF_SPLIT. Their
# openfootball files hold the whole regular season before the split (sco.1 33
# rounds, gr.1 26, cze.1 30), so a pair the split repeats is either already a
# second unplayed row in the file (refused, as before) or played after the
# file's last fixture, which a postponed row may never move past
# (claude/rescheduled-postponed-split-leagues-2026-11-22.md).
AF_RESCHEDULE = {"pt.1": 94, "sco.1": 179, "gr.1": 197, "cze.1": 345}
AF_SPLIT = {"sco.1", "gr.1", "cze.1"}
# 3 Dec 2026: a game moved a day or two by the league's TV picks (Ligue 1's
# Toulouse v Paris Saint-Germain and Marseille v Nice, the Primeira Liga's
# Nacional v Benfica and Santa Clara v Porto, Hibernian v Rangers) stayed on
# openfootball's first date: off its real day on the board, never priced
# (`moved`), so off the Card. API-Football alone is not trusted to move a
# timed row in these leagues: twice its time was the wrong one (Palermo v
# Benevento, Iraklis v Panetolikos, claude/kickoff-board-right-2026-11-25.md)
# and once its date (Deportivo Recoleta v Sportivo Luqueño, listed 29 Nov,
# played 2 Dec). So build.confirm_moves moves a row only when ESPN, a second
# source, lists the same pair at the same kick-off (within 15 minutes) as
# API-Football, and asks ESPN only for the days a disagreement names.
# Leagues whose board comes from openfootball and which ESPN carries; the ids
# set by hand, so the country is checked as for the lists above
# (claude/confirmed-moves-2026-12-03.md).
AF_CONFIRM = {"fr.1": 61, "fr.2": 62, "it.2": 136, "pt.1": 94, "sco.1": 179,
              "gr.1": 197, "nl.1": 88, "de.1": 78, "de.2": 79, "es.2": 141,
              "at.1": 218}


def af_untimed_rows(code, start, end):
    """API-Football's fixtures for one AF_UNTIMED league over start..end as
    fixture rows (UTC date and time), TBD stand-in times left out. [] without
    a key or when the country is not the league's."""
    lid = (AF_UNTIMED.get(code) or AF_RETIME.get(code) or AF_RESCHEDULE.get(code)
           or AF_CONFIRM.get(code))
    if not lid or not os.environ.get("API_FOOTBALL_KEY"):
        return []
    src = af_day_pool(start, end).get(lid, [])
    return af_untimed_pick(code, src)


def af_untimed_pick(code, fixtures):
    """af_untimed_rows' filter on one league's pool fixtures (testable apart)."""
    src = [f for f in fixtures
           if ((f.get("fixture") or {}).get("status") or {}).get("short") != "TBD"]
    if not src:
        return []
    want = _E.canon_country(_E.LEAGUES[code]["country"])
    got = {_E.canon_country(c) for c in ((f.get("league") or {}).get("country") for f in src) if c}
    if got and got != {want}:
        return []
    return af_rows_from(src)


def af_rows(code, season):
    """Every match of one season, played or still to come, as fixture rows.
    For a domestic cup, the matches inside the shared date pool's window."""
    from engine import LEAGUES as _L
    if code in AF_CUPS:
        src = af_cup_pool().get(_L[code]["afId"], [])
    else:
        year = int(season.split("-")[0])
        current = season == _L.get(code, {}).get("season", season)
        pool = af_season_pool(season) if current else None
        if current and pool is None and (code in AF_EXTRA or code in AF_NEW):
            # The configured season is over by the calendar. Before fetching
            # it as finished, look in the shared pool (already built for every
            # wider league still playing, so no extra calls) for the season
            # the API is playing now (bug 5: 23 static seasons in
            # af-leagues.json had rolled and each league quietly left the board).
            pool = af_season_pool(_E.season_label(date.today().year, "-" in season))
            if pool is not None and not any((f.get("league") or {}).get("season", 0) > year
                                            for f in pool.get(AF[code], [])):
                pool = None
        if pool is not None:
            # A season still being played: read from the shared date pool,
            # matches of this league and this season only.
            win = af_season_window(season) or af_season_window(_E.season_label(date.today().year, "-" in season))
            lo, hi = win[0].isoformat(), win[1].isoformat()
            mine = [f for f in pool.get(AF[code], [])
                    if lo <= ((f.get("fixture") or {}).get("date") or "")[:10] <= hi]
            src = [f for f in mine if (f.get("league") or {}).get("season") == year]
            if not src and mine:
                # The configured season has nothing in the window but the API
                # is already playing a newer one: use it, and say so, rather
                # than fetch a finished season and drop the league (bug 5).
                newer = max((f.get("league") or {}).get("season") or 0 for f in mine)
                if isinstance(newer, int) and newer > year:
                    src = [f for f in mine if (f.get("league") or {}).get("season") == newer]
                    print(f"  {code}: configured season {season} has no fixtures; "
                          f"API-Football is playing {newer}, using that", file=sys.stderr)
        else:
            # Finished: one call, then on disk for good.
            src = _af_season(code, year, False)
    if code in AF_NEW and src:
        # The league ids were set by hand: a feed from the wrong country is
        # dropped, loudly, never rated (rule 6).
        # A row from a day file cached before the country was kept carries
        # none; it is judged by the rows that do. At least one must, and every
        # one that does must match, or the whole feed is dropped.
        want = _E.canon_country(_L[code]["country"])
        got = {_E.canon_country(c) for c in ((f.get("league") or {}).get("country") for f in src) if c}
        if got != {want}:
            print(f"WARNING: {code} (AF id {AF[code]}) returned {sorted(got)}, expected {want}: ignored",
                  file=sys.stderr)
            return []
    return af_rows_from(src)


# A finished season openfootball stopped scoring part way (12 Dec 2026).
# openfootball's 2025-26 files for the Scottish Premiership, the Belgian and
# Greek top flights and the second divisions of Germany, France, Spain and
# Italy stop scoring on 1-3 Nov 2025 although every fixture is listed, so
# those clubs are rated from 2024-25 with a quarter of 2025-26 beside it (the
# build log's "PRIOR sco.1: 2025-26 incomplete (63 of ~228)"), and the
# replays' fit season holds only its autumn. football-data.co.uk carries the
# whole season for each. prior_fill reads its results under openfootball's
# own spelling, all or nothing: football-data's rows are paired to
# openfootball's fixtures (odds.match: same day or one either side, both names
# alike, one clear candidate), the scored pairs must agree on the score, every
# football-data name must map to one openfootball name, and a result after the
# file's last fixture (the split rounds) is added only under that map.
# PRIOR_FILL False logs what it would do ("PRIOR FILL" in the build log) and
# changes nothing. Switched on 12 Dec 2026 (night) after the first CI read
# (run 49025034696): every league it fills agreed on every scored pair (sco.1
# 63/63, be.1 104/104, gr.1 62/62, tr.1 99/99, de.2, fr.2, es.2, it.2), the
# totals land on the season's size (sco.1 228, gr.1 236); en.3 and en.4
# refused themselves (a third of openfootball's scores disagree).
PRIOR_FILL = True
PRIOR_FILL_LOG = []
PRIOR_FILL_CHECK_MIN = 20       # scored openfootball rows football-data must agree on
PRIOR_FILL_CHECK_SHARE = 0.70   # of openfootball's scored rows, paired to football-data
PRIOR_FILL_DISAGREE = 0.02      # share of paired scored rows allowed to differ
PRIOR_FILL_DIFFER_KEEP = 4      # disagreeing pairs named on a refusal line
PRIOR_FILL_DUP_DAYS = 14        # an unpaired result this close to a scored copy is that copy
_PRIOR_FILL_SEEN = {}
_PRIOR_FILL_LOCK = threading.Lock()
# Leagues with no football-data main division, read from its extra-league
# file (new/<FILE>.csv: every season in one file, Season "2025/2026") under
# the same all-or-nothing rule (13 Dec 2026). The Austrian Bundesliga's
# 2025-26 openfootball file scored 71 of its 132 regular-season fixtures
# (last 2 Nov 2025) and lists none of the 60 championship and relegation
# round games, so every Austrian club is rated from 2024-25 with an autumn
# beside it ("PRIOR at.1: 2025-26 incomplete (71 of ~194)").
PRIOR_FILL_FDX = {"at.1": ("AUT", "Austria", "Bundesliga")}
# A league here logs "would fill" and keeps openfootball's rows until its
# first CI read is checked (claude/prior-fill-austria-2026-12-13.md). at.1
# came off on 13 Dec 2026: run 49061183242 read 71 of 71 scored pairs
# agreeing, 58 unscored and 63 split-round results to add, 192 in all, the
# season's full count (claude/prior-fill-austria-on-2026-12-13.md).
PRIOR_FILL_TRIAL = set()
# The break read (13 Dec 2026). openfootball's 2025-26 League One and League
# Two files agree with football-data on their early rounds and on few pairs
# from round 15 (6-8 Nov 2025) on, where the files change hands (the score
# column moves two places): ESPN has Reading 1-0 Stevenage on 6 Nov 2025, as
# football-data does; openfootball 2-0. A refusal whose disagreements all
# start on one date, with at least check_min clean pairs before it (no more
# than PRIOR_FILL_DISAGREE differing, so none on a short run) and at least
# PRIOR_FILL_BREAK_SHARE of the check_min+ pairs from it differing, names
# that break; with PRIOR_FILL_BREAK on, openfootball's scored rows before it
# stand and football-data's results are taken from it on, under the same
# name map. Off until the first CI line is read: the line says "would take
# football-data from it" (claude/prior-fill-break-2026-12-13.md). Since the
# afternoon the share is read from the break to its last disagreement, not to
# the season's end: en.3's rounds 24-31 agree, so its 86 wrong of about 184
# fell under half while rounds 15-23 are nearly all wrong; the pairs after
# the last disagreement agree by construction and are named as `tail`
# (claude/prior-fill-break-window-2026-12-13.md).
# On since 13 Dec 2026 (afternoon): run 49111953283 named en.3's break
# 2025-11-06 (163 pairs before clean, 86 of 97 to 2025-12-29 wrong, 82 after
# agree) and en.4's 2025-11-08 (168 clean, 96 of 106 wrong), the round 15
# format change ESPN confirms (claude/prior-fill-break-on-2026-12-13.md).
# False rolls it back.
PRIOR_FILL_BREAK = True
PRIOR_FILL_BREAK_SHARE = 0.5


def fd_result_rows(text, code, season=None, league=None):
    """football-data.co.uk results of one division as dicts with goals; a row
    with no full-time score is left out. season ("2025-26") and league keep
    only that season and league of an extra-league file (new/<FILE>.csv),
    which holds every season since 2012 in one file."""
    import odds
    out = []
    if not text:
        return out
    want = _fdx_season(season) if season else None
    for r in csv.DictReader(io.StringIO(text.lstrip("﻿"))):
        if want and (r.get("Season") or "").strip() != want:
            continue
        if league and (r.get("League") or "").strip() != league:
            continue
        d = odds._date(r.get("Date") or "")
        home = (r.get("HomeTeam") or r.get("Home") or "").strip()
        away = (r.get("AwayTeam") or r.get("Away") or "").strip()
        try:
            hg, ag = int(r.get("FTHG") or r.get("HG")), int(r.get("FTAG") or r.get("AG"))
        except (TypeError, ValueError):
            continue
        if d and home and away:
            out.append({"code": code, "date": d, "home": home, "away": away, "hg": hg, "ag": ag})
    return out


def prior_fill(code, of_rows, fd_rows, today, check_min=None, break_on=None):
    """(played rows, info). of_rows: openfootball's fixtures of a finished
    season as (date, home, away, hg, ag), hg None when unscored. fd_rows:
    fd_result_rows. info is None when openfootball has no unscored fixture
    dated before `today` and football-data no result it lacks; otherwise
    {"checked", "agree", "filled", "appended", "refused"}. A refusal returns
    openfootball's scored rows untouched."""
    import odds
    check_min = PRIOR_FILL_CHECK_MIN if check_min is None else check_min
    break_on = PRIOR_FILL_BREAK if break_on is None else break_on
    played = [r for r in of_rows if r[3] is not None]
    gap = [r for r in of_rows if r[3] is None and r[0] and r[0] < today]
    if not gap and len(fd_rows) <= len(played):
        return played, None
    info = {"scored": len(played), "listed": len(of_rows), "fd": len(fd_rows),
            "last": max((r[0] for r in played), default=None),
            "checked": 0, "agree": 0, "filled": 0, "appended": 0, "refused": None}
    fixtures = [(i, code, r[0], r[1], r[2]) for i, r in enumerate(of_rows)]
    pairs = odds.match(fd_rows, fixtures)              # {of index: fd row}
    fwd, back = {}, {}
    for i, f in pairs.items():
        for a, b in ((f["home"], of_rows[i][1]), (f["away"], of_rows[i][2])):
            fwd.setdefault(a, set()).add(b)
            back.setdefault(b, set()).add(a)
    clash = sorted([a for a, bs in fwd.items() if len(bs) > 1] +
                   [b for b, as_ in back.items() if len(as_) > 1])
    if clash:
        info["refused"] = "names map two ways: " + ", ".join(clash[:4])
        return played, info
    name = {a: next(iter(bs)) for a, bs in fwd.items()}
    disagree = 0
    for i, f in pairs.items():
        r = of_rows[i]
        if r[3] is None:
            continue
        info["checked"] += 1
        if (r[3], r[4]) == (f["hg"], f["ag"]):
            info["agree"] += 1
        else:
            disagree += 1
            # Named on a refusal, so the next read can tell a swapped score,
            # a date drift or a wrong file from noise (en.3 and en.4 2025-26
            # refused on a third of their pairs, 13 Dec 2026).
            info.setdefault("differ", [])
            if len(info["differ"]) < PRIOR_FILL_DIFFER_KEEP:
                info["differ"].append(f"{r[0]} {r[1]} v {r[2]} {r[3]}-{r[4]}, "
                                      f"football-data {f['date']} {f['hg']}-{f['ag']}")
            if (r[3], r[4]) == (f["ag"], f["hg"]):
                info["swapped"] = info.get("swapped", 0) + 1
    if info["checked"] < max(check_min, PRIOR_FILL_CHECK_SHARE * len(played)):
        info["refused"] = (f"too few scored rows to check ({info['checked']} paired "
                           f"of {len(played)})")
        return played, info
    cut = None
    if disagree > PRIOR_FILL_DISAGREE * info["checked"]:
        info["refused"] = f"{disagree} of {info['checked']} scores disagree"
        brk = _prior_break(of_rows, pairs, check_min)
        if not brk:
            return played, info
        info["break"] = brk
        if not break_on:
            return played, info
        cut = brk["from"]
        brk["used"] = True
        info["refused"] = None
    # From a break on, openfootball's scored rows give way to football-data's.
    keep = [r for r in played if cut is None or (r[0] and r[0] < cut)]
    redo = (lambda r: r[3] is None) if cut is None else (
        lambda r: r[3] is None or not r[0] or r[0] >= cut)
    out = list(keep)
    for i, f in pairs.items():
        if redo(of_rows[i]):
            out.append((f["date"], of_rows[i][1], of_rows[i][2], f["hg"], f["ag"]))
            info["filled"] += 1
    if cut is not None:
        info["break"]["replaced"] = len(played) - len(keep)
        played_for_dups = keep
    else:
        played_for_dups = played
    paired = {id(f) for f in pairs.values()}
    extra = []
    for f in fd_rows:
        if id(f) in paired:
            continue
        miss = [n for n in (f["home"], f["away"]) if n not in name]
        if miss:
            info["refused"] = f"football-data name with no openfootball match: {miss[0]}"
            return played, info
        h, a = name[f["home"]], name[f["away"]]
        d0 = date.fromisoformat(f["date"])
        if any(r[1] == h and r[2] == a
               and abs((date.fromisoformat(r[0]) - d0).days) <= PRIOR_FILL_DUP_DAYS
               for r in played_for_dups if r[0]):
            # A scored copy on another date, whatever its score: openfootball's
            # copy stands and the game is counted once (it.2 2025-26 read 381
            # of 380 on the first CI line, 12 Dec 2026).
            info["skipped"] = info.get("skipped", 0) + 1
            continue
        extra.append((f["date"], h, a, f["hg"], f["ag"]))
    out += extra
    info["appended"] = len(extra)
    out.sort(key=lambda r: r[0])
    return out, info


def _prior_break(of_rows, pairs, check_min):
    """The date the disagreements start from, when the scored pairs before it
    are clean (check_min+ of them) and PRIOR_FILL_BREAK_SHARE+ of the check_min+
    pairs from it to the last disagreement differ; else None. The pairs after
    the last disagreement agree by construction and are counted as `tail`
    (en.3 2025-26: rounds 15-23 wrong, rounds 24-31 right, so a share read to
    the season's end fell under half, 13 Dec 2026). A break is read on dated
    rows only."""
    scored = sorted((of_rows[i][0], (of_rows[i][3], of_rows[i][4]) != (f["hg"], f["ag"]))
                    for i, f in pairs.items() if of_rows[i][3] is not None and of_rows[i][0])
    first = next((d for d, bad in scored if bad), None)
    if first is None:
        return None
    last = max(d for d, bad in scored if bad)
    before = [bad for d, bad in scored if d < first]
    window = [bad for d, bad in scored if first <= d <= last]
    tail = [bad for d, bad in scored if d > last]
    if len(before) < check_min or sum(before) > PRIOR_FILL_DISAGREE * len(before):
        return None
    if len(window) < check_min or sum(window) < PRIOR_FILL_BREAK_SHARE * len(window):
        return None
    return {"from": first, "to": last, "before": len(before), "after": len(window),
            "afterDisagree": sum(window), "tail": len(tail)}


def prior_fill_line(code, season, info):
    """The build log's one line for a prior_fill read."""
    head = (f"{code} {season}: openfootball scored {info['scored']} of {info['listed']} "
            f"fixtures (last {info['last']}); football-data {info['fd']} results, "
            f"{info['agree']} of {info['checked']} scored pairs agree")
    b = info.get("break")
    if info.get("refused"):
        line = f"{head}; refused: {info['refused']}"
        if info.get("differ"):
            line += (f" ({info.get('swapped', 0)} of them the score reversed; e.g. "
                     + "; ".join(info["differ"]) + ")")
        if b:
            line += (f"; break {b['from']}: {b['before']} scored pairs before it clean, "
                     f"{b['afterDisagree']} of {b['after']} from it to {b.get('to')} disagree, "
                     f"{b.get('tail', 0)} after that agree; "
                     f"would take football-data from it")
        return line
    verb = "filled" if (PRIOR_FILL and code not in PRIOR_FILL_TRIAL) else "would fill"
    if b and b.get("used"):
        kept = info["scored"] - b.get("replaced", 0)
        return (f"{head}; {verb} football-data from the break {b['from']} "
                f"({b['before']} pairs before it clean, {b['afterDisagree']} of {b['after']} "
                f"from it disagreed): kept {kept} openfootball, {info['filled']} paired "
                f"+ {info['appended']} after the file's fixtures "
                f"({kept + info['filled'] + info['appended']} in all)")
    return (f"{head}; {verb} {info['filled']} unscored + {info['appended']} after the file's "
            f"fixtures ({info['scored'] + info['filled'] + info['appended']} in all)")


def _prior_fill_fetch(code, season, of_rows, played, cache_dir):
    """fetch_season's hook: openfootball's played rows, or filled ones when
    PRIOR_FILL is on and the fill is clean. Never raises."""
    try:
        import odds
        div = {v: k for k, v in odds.DIVS.items()}.get(code)
        extra = PRIOR_FILL_FDX.get(code)
        today = date.today().isoformat()
        if (not (div or extra) or "-" not in season or season == _E.current_season(code)
                or not any(r[3] is None and r[0] and r[0] < today for r in of_rows)):
            return played
        with _PRIOR_FILL_LOCK:
            if (code, season) in _PRIOR_FILL_SEEN:
                rows, info = _PRIOR_FILL_SEEN[(code, season)]
                return rows if _prior_fill_applies(code, info) else played
        if div:
            url = odds.HIST_URL.format(yy=odds._yy(season), div=div)
            text = _get(url, cache_dir).decode("utf-8-sig", errors="replace")
            fd_rows = fd_result_rows(text, code)
        else:
            text = _fdx_text(f"/new/{extra[0]}.csv", cache_dir)
            fd_rows = fd_result_rows(text, code, season=season, league=extra[2])
        rows, info = prior_fill(code, of_rows, fd_rows, today)
    except Exception as e:                          # a fill never fails the build
        with _PRIOR_FILL_LOCK:
            if (code, season) not in _PRIOR_FILL_SEEN:
                _PRIOR_FILL_SEEN[(code, season)] = (played, None)
                PRIOR_FILL_LOG.append(f"{code} {season}: football-data not read ({e})")
        return played
    with _PRIOR_FILL_LOCK:
        if (code, season) not in _PRIOR_FILL_SEEN:
            _PRIOR_FILL_SEEN[(code, season)] = (rows, info)
            if info:
                PRIOR_FILL_LOG.append(prior_fill_line(code, season, info))
    return rows if _prior_fill_applies(code, info) else played


def _prior_fill_applies(code, info):
    """A clean fill is used only with PRIOR_FILL on and the league off trial."""
    return bool(PRIOR_FILL and code not in PRIOR_FILL_TRIAL and info and not info.get("refused"))


def fetch_season(code, season, cache_dir=None):
    """Return (matches, ok). matches: list of (date, home, away, hg, ag).

    Order is: the local backfill, then openfootball's football.json, then
    openfootball's plain-text schedule. The local file comes first because a
    competition that has one is a competition openfootball does not carry, and
    going out to the network to be told so is pure latency.
    """
    rows, ok = local_history(code, season)
    if ok:
        return rows, True
    if code in FDX:
        played = [(r["date"], r["home"], r["away"], r["hg"], r["ag"])
                  for r in fdx_rows(code, season, cache_dir) if r["hg"] is not None]
        return (played, True) if played else ([], False)
    if code in AF:
        played = [(r["date"], r["home"], r["away"], r["hg"], r["ag"])
                  for r in af_rows(code, season) if r["hg"] is not None]
        return (played, True) if played else ([], False)

    url = f"{RAW}/football.json/master/{season}/{code}.json"
    try:
        doc = json.loads(_get(url, cache_dir))
    except Exception:
        rows, ok = fetch_fixtures(code, season, cache_dir)
        played = [(r["date"], r["home"], r["away"], r["hg"], r["ag"])
                  for r in rows if r["hg"] is not None] if ok else []
        return (played, True) if played else ([], False)
    out, listed, redated = [], [], 0
    for m in doc.get("matches", []):
        ft = _full_time(m)
        d = season_date(m.get("date", ""), season)
        redated += d != m.get("date", "")
        row = (d, clean_name(m["team1"]), clean_name(m["team2"]),
               ft[0] if ft else None, ft[1] if ft else None)
        listed.append(row)
        if ft is not None:
            out.append(row)
    if redated:
        with _PRIOR_FILL_LOCK:
            line = (f"{code} {season}: {redated} fixture(s) dated a year before the season "
                    f"re-dated into it (openfootball's year slip)")
            if line not in PRIOR_FILL_LOG:
                PRIOR_FILL_LOG.append(line)
    return _prior_fill_fetch(code, season, listed, out, cache_dir), True


def season_date(d, season):
    """A fixture date for a two-year season ("2025-26"), with openfootball's
    year slip repaired: a date in January to May of the start year is a year
    early and moves to the end year (13 Dec 2026: the 2025-26 League One file
    dates rounds 24-46, 276 of its 552 fixtures and 85 results, Jan to May
    2025, so those results sat before the season they belong to, the
    finished-season fill could not pair them and the prior read the season
    as 356 of ~552). Anything else, a calendar-year season or a date that is
    not a valid day, is returned as written."""
    if not d or not season or "-" not in season or len(d) < 10:
        return d
    try:
        y = int(season.split("-")[0])
        dd = date.fromisoformat(d[:10])
    except ValueError:
        return d
    if dd.year != y or dd.month > 5:
        return d
    try:
        return dd.replace(year=y + 1).isoformat() + d[10:]
    except ValueError:
        return d


def _full_time(m):
    """openfootball has used three shapes for the score over the years:
    {"score": {"ft": [h, a]}}, {"score": [h, a]}, and {"score1": h, "score2": a}.
    Accept all three rather than silently dropping a season's worth of results."""
    sc = m.get("score")
    if isinstance(sc, dict):
        ft = sc.get("ft")
        if isinstance(ft, (list, tuple)) and len(ft) == 2:
            return int(ft[0]), int(ft[1])
    if isinstance(sc, (list, tuple)) and len(sc) == 2:
        return int(sc[0]), int(sc[1])
    if m.get("score1") is not None and m.get("score2") is not None:
        return int(m["score1"]), int(m["score2"])
    return None


# --- current season fixture lists ------------------------------------------

_DATE = re.compile(r"^\s{0,6}(?:\w{3}\s+)?(\w{3})\s+(\d{1,2})(?:\s+(\d{4}))?\s*$")
_ROUND = re.compile(r"^\s*[▪•]\s*(.+?)\s*$")
# One space is enough before the separator: these files pad the home column to a
# fixed width, so the longest club name in a division ("Brighton & Hove Albion
# FC") gets a single space and a \s{2,} rule drops all nineteen of its fixtures.
_MATCH = re.compile(
    r"^\s{2,8}(?:(\d{1,2}:\d{2})\s+)?(.+?)\s+(?:v|vs)\s+(.+?)\s*$")
_PLAYED = re.compile(
    r"^\s{2,8}(?:(\d{1,2}:\d{2})\s+)?(.+?)\s{2,}(\d+)-(\d+).*?\s{2,}(.+?)\s*$")
# openfootball uses two result layouts. Most repos put the score between the
# sides ("Liverpool  4-2 (1-0)  Bournemouth"); the South American repo appends
# it after the away side ("CA Mineiro  v SE Palmeiras  2-2 (1-1)"). Without this
# the score is silently absorbed into the away team's name and every played
# match is read as a future fixture.
_TRAILING = re.compile(r"^(.+?)\s+(\d+)\s*-\s*(\d+)(?:\s*\(\s*\d+\s*-\s*\d+\s*\))?\s*$")
# A tie decided after 90 minutes carries the extra-time or shootout score first
# and the 90-minute score in the bracket: "0-1 a.e.t. (0-0)", "4-5 pen. 2-2
# a.e.t. (2-2, 2-1)". The board prices 90 minutes, so that bracket is the result
# (23 Oct 2026: before this the whole string stayed in the away side's name and
# the game read as unplayed). The same marker between the sides, in the layout
# above, would otherwise grade the extra-time score as the 90-minute one.
_EXTRA = re.compile(r"\b(?:a\.e\.t\.|pen\.)")
_TRAILING_ET = re.compile(
    r"^(.+?)\s{2,}(?:\d+\s*-\s*\d+\s+pen\.\s+)?(?:\d+\s*-\s*\d+\s+a\.e\.t\.|\d+\s*-\s*\d+\s+pen\.)"
    r"\s*\(\s*(\d+)\s*-\s*(\d+)\s*(?:,[^)]*)?\)\s*$")
_REGULAR = re.compile(r"\(\s*(\d+)\s*-\s*(\d+)\s*(?:,[^)]*)?\)")


def parse_fixture_txt(text):
    """Parse an openfootball .txt schedule.

    Handles the two quirks of the format: the date line is only printed when it
    changes, and the kick-off time is only printed when it changes within a day.
    """
    rows, cur_date, cur_time, cur_round, year = [], None, None, None, None
    for line in text.splitlines():
        if not line.strip() or line.startswith(("=", "#")):
            continue
        mr = _ROUND.match(line)
        if mr and not re.search(r"\d{1,2}:\d{2}", line):
            cur_round = mr.group(1)
            # A round header is always followed by its own date line when the
            # fixture is actually dated — every round in every file checked
            # does this, without exception. A round with no date line right
            # after it is openfootball's own way of saying the pairing is
            # confirmed but the date is not yet ("datum TBC" and similar):
            # Belgium alone carries 27 such rounds for 2026/27. Carrying the
            # previous round's date and kick-off time forward across that gap
            # stamped nearly 250 undated fixtures with one Saturday's date,
            # showing nine different mid-table sides as playing the same club
            # at the same kick-off. Resetting here means an undated match has
            # no date to attach to and is silently dropped, exactly like an
            # unresolved team name — not shown rather than shown wrong.
            cur_date = cur_time = None
            continue
        if "TBC" in line and " v " not in line and " vs " not in line:
            # The same problem at single-fixture granularity: a match pulled
            # from its slot ("TBC (postponed, new date follows)") with no
            # replacement date given yet. Whatever match line comes next must
            # not inherit whatever date was current before this note.
            cur_date = cur_time = None
            continue
        md = _DATE.match(line)
        if md and md.group(1) in MONTHS:
            if md.group(3):
                year = int(md.group(3))
            mon, day = MONTHS[md.group(1)], int(md.group(2))
            # season rolls over the new year: Aug-Dec then Jan-May
            y = year
            if cur_date and mon < cur_date.month and year:
                y = year + 1
                year = y
            try:
                cur_date = date(y or 1900, mon, day)
            except ValueError:
                # A malformed date line should skip that line, not abort the
                # whole competition. openfootball has occasional typos.
                continue
            cur_time = None
            continue
        mp = _PLAYED.match(line)
        if mp and cur_date:
            if mp.group(1):
                cur_time = mp.group(1)
            hg, ag = int(mp.group(3)), int(mp.group(4))
            between = line[mp.end(4):mp.start(5)]
            if _EXTRA.search(between):
                reg = _REGULAR.search(between)
                hg, ag = (int(reg.group(1)), int(reg.group(2))) if reg else (None, None)
            rows.append({"date": cur_date.isoformat(), "time": cur_time,
                         "round": cur_round, "home": clean_name(mp.group(2)),
                         "away": clean_name(mp.group(5)),
                         "hg": hg, "ag": ag})
            continue
        mm = _MATCH.match(line)
        if mm and cur_date and " v " in line.replace(" vs ", " v "):
            if mm.group(1):
                cur_time = mm.group(1)
            away, hg, ag = mm.group(3), None, None
            mt = _TRAILING.match(away)
            if mt:
                away, hg, ag = mt.group(1), int(mt.group(2)), int(mt.group(3))
            else:
                me = _TRAILING_ET.match(away)
                if me:
                    away, hg, ag = me.group(1), int(me.group(2)), int(me.group(3))
            rows.append({"date": cur_date.isoformat(), "time": cur_time,
                         "round": cur_round, "home": clean_name(mm.group(2)),
                         "away": clean_name(away), "hg": hg, "ag": ag})
    return rows


def fetch_fixtures(code, season, cache_dir=None):
    if code in AF:
        rows = af_rows(code, season)
        return (rows, True) if rows else ([], False)
    if code in FDX:
        # The season so far plus the next round: the same shape as an
        # openfootball schedule, so the build treats it identically.
        rows = fdx_rows(code, season, cache_dir)
        seen = {(r["date"], r["home"], r["away"]) for r in rows}
        rows += [r for r in fdx_upcoming(code, cache_dir)
                 if (r["date"], r["home"], r["away"]) not in seen]
        return (rows, True) if rows else ([], False)
    for path in FIXTURE_FILES.get(code, []):
        try:
            txt = _get(f"{RAW}/{path.format(s=season)}", cache_dir).decode("utf-8", "replace")
        except Exception:
            continue
        rows = parse_fixture_txt(txt)
        if rows:
            return rows, True
    return [], False


def fetch_all_seasons(plan, cache_dir=None, workers=10):
    """plan: {code: (current_season, [prev_seasons])}. Leagues run on different
    calendars, so each one carries its own season strings."""
    jobs = []
    for c, (season, prevs) in plan.items():
        for s in prevs:
            jobs.append(("hist", c, s))
        # season=None means the competition is a rating source only: pull its
        # history so its clubs can be priced in Europe, but never its fixtures.
        if season is not None:
            jobs.append(("fix", c, season))

    def run(j):
        kind, c, s = j
        if kind == "hist":
            m, ok = fetch_season(c, s, cache_dir)
            return ("hist", c, s, m, ok)
        m, ok = fetch_fixtures(c, s, cache_dir)
        return ("fix", c, s, m, ok)

    history, fixtures, missing = {}, {}, []
    with concurrent.futures.ThreadPoolExecutor(workers) as ex:
        for kind, c, s, m, ok in ex.map(run, jobs):
            if not ok or not m:
                missing.append(f"{c} {s} ({kind})")
                continue
            if kind == "hist":
                history.setdefault(c, {})[s] = m
            else:
                fixtures[c] = m
    return history, fixtures, missing


def fetch_all(codes, season, prev_seasons, cache_dir=None, workers=10):
    """Pull everything in parallel. Returns (history, fixtures, missing)."""
    jobs = []
    for c in codes:
        for s in prev_seasons:
            jobs.append(("hist", c, s))
        jobs.append(("fix", c, season))

    def run(j):
        kind, c, s = j
        if kind == "hist":
            m, ok = fetch_season(c, s, cache_dir)
            return ("hist", c, s, m, ok)
        m, ok = fetch_fixtures(c, s, cache_dir)
        return ("fix", c, s, m, ok)

    history, fixtures, missing = {}, {}, []
    with concurrent.futures.ThreadPoolExecutor(workers) as ex:
        for kind, c, s, m, ok in ex.map(run, jobs):
            if not ok or not m:
                missing.append(f"{c} {s} ({kind})")
                continue
            if kind == "hist":
                history.setdefault(c, {})[s] = m
            else:
                fixtures[c] = m
    return history, fixtures, missing


# ---------------------------------------------------------------------------
# Live fallback: ESPN's public scoreboard
#
# openfootball is volunteer-maintained and its European coverage lags badly:
# as of this build the champions-league repo stops at 2025/26, so no UEFA
# fixture exists there for the current season even though the ties are being
# played. ESPN publishes a public scoreboard endpoint that needs no key and
# covers every competition below.
#
# This runs only when openfootball has nothing for a competition, so the public
# domain source stays primary and ESPN is the gap-filler.
#
# NOTE: this could not be exercised in the environment it was written in, which
# could only reach github.com. It is written to fail closed — any error, any
# unexpected shape, and it returns nothing and the competition simply does not
# appear, exactly as it does today.
# ---------------------------------------------------------------------------

# Two hosts serving the same payload. site.api is the usual one; site.web.api
# is what espn.com itself calls and sometimes answers when the other refuses.
ESPN_HOSTS = ["https://site.api.espn.com", "https://site.web.api.espn.com"]
ESPN_PATH = "/apis/site/v2/sports/soccer/{slug}/scoreboard?dates={d}&limit=400"

# Requests are made one date at a time. A range ("20260827-20260831") is
# accepted by some competitions and silently ignored by others, which is how a
# whole week of fixtures went missing without a single error being raised.
# Single dates are the form ESPN's own site uses and the only one that behaves
# consistently across every slug.

ESPN_HEADERS = {
    "User-Agent": ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                   "AppleWebKit/537.36 (KHTML, like Gecko) "
                   "Chrome/126.0.0.0 Safari/537.36"),
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "en-GB,en;q=0.9",
    "Referer": "https://www.espn.com/soccer/scoreboard",
    "Origin": "https://www.espn.com",
}

# Several slugs per competition, tried in order. ESPN splits qualifying rounds
# onto their own slug, and does not always open a new season on the main slug
# until the league phase starts, so the qualifying slug is the one carrying
# August ties.
ESPN_SLUGS = {
    "en.1": ["eng.1"], "en.2": ["eng.2"], "en.3": ["eng.3"], "en.4": ["eng.4"],
    "en.5": ["eng.5"],
    "en.fa": ["eng.fa"], "en.lc": ["eng.league_cup"],
    "es.1": ["esp.1"], "es.2": ["esp.2"], "es.cup": ["esp.copa_del_rey"],
    "de.1": ["ger.1"], "de.2": ["ger.2"], "de.cup": ["ger.dfb_pokal"],
    "it.1": ["ita.1"], "it.2": ["ita.2"], "it.cup": ["ita.coppa_italia"],
    "fr.1": ["fra.1"], "fr.2": ["fra.2"],
    "nl.1": ["ned.1"], "pt.1": ["por.1"], "be.1": ["bel.1"], "tr.1": ["tur.1"],
    "at.1": ["aut.1"], "gr.1": ["gre.1"], "sco.1": ["sco.1"], "br.1": ["bra.1"],
    # One slug each. Letting the main competition fall back to the qualifying
    # slug meant the same tie was fetched twice under two codes and rendered as
    # a duplicate row.
    "eu.cl":  ["uefa.champions"],
    "eu.clq": ["uefa.champions_qual"],
    "eu.el":  ["uefa.europa"],
    "eu.elq": ["uefa.europa_qual"],
    "eu.ec":  ["uefa.europa.conf"],
    "eu.ecq": ["uefa.europa.conf_qual"],

    # ---- competitions that exist ONLY here ------------------------------
    # openfootball publishes no schedule for any of these, so the slug is the
    # whole source: fixtures, results, and the past season backfill.py walks to
    # produce their ratings.
    #
    # Probed 27 Sep 2026 against ESPN's league index and eight club dates.
    # Every slug ESPN answered 400 to (no such league) was deleted, as was
    # slv.1, which is El Salvador, not Slovenia: it had been publishing
    # Salvadoran fixtures as PrvaLiga. A slug that exists but returned nothing
    # is kept only where ESPN names it as the right competition (sui.1 is
    # "Swiss Super League"), or the league was between seasons. ESPN does not
    # carry Poland, Croatia, Serbia, Ukraine, Hungary, Korea, the UAE, the
    # 3. Liga, Liga Portugal 2 or most of the smaller European leagues at all.
    # Check a new slug's sample fixture by eye before adding it: `backfill.py
    # --probe --on <club dates>`.
    "us.1": ["usa.1"], "us.2": ["usa.usl.1"], "mx.1": ["mex.1"],
    "ar.1": ["arg.1"], "br.2": ["bra.2"], "co.1": ["col.1"], "cl.1": ["chi.1"],
    "uy.1": ["uru.1"], "pe.1": ["per.1"], "ec.1": ["ecu.1"],
    "sa.lib": ["conmebol.libertadores"], "sa.sud": ["conmebol.sudamericana"],
    "na.ccc": ["concacaf.champions_cup", "concacaf.champions"],
    "jp.1": ["jpn.1"], "cn.1": ["chn.1"], "au.1": ["aus.1"],
    "sa.1": ["ksa.1"], "in.1": ["ind.1"],
    "ch.1": ["sui.1"], "ru.1": ["rus.1"], "nl.2": ["ned.2"], "sco.2": ["sco.2"],

    # The European leagues that used to be ratings-only. They already carry
    # history from openfootball, so a working slug here adds their fixtures
    # without needing a backfill at all.
    "nor.1": ["nor.1"], "swe.1": ["swe.1"], "dnk.1": ["den.1"], "fin.1": ["fin.1"],
    "irl.1": ["irl.1"], "cze.1": ["cze.1"], "rou.1": ["rou.1"], "cyp.1": ["cyp.1"],
    "isr.1": ["isr.1"], "nir.1": ["nir.1"], "wal.1": ["wal.1"], "mlt.1": ["mlt.1"],

    # New countries, added alongside the LEAGUES entries above.
    "za.1": ["rsa.1"], "th.1": ["tha.1"],
    "py.1": ["par.1"], "bo.1": ["bol.1"], "ve.1": ["ven.1"], "cr.1": ["crc.1"],
    "hn.1": ["hon.1"],

    # Women's football.
    "en.w1": ["eng.w.1"], "us.w1": ["usa.nwsl"],

    # More domestic cups. The slugs from here down are taken from ESPN's own
    # league index (sports.core.api.espn.com/v2/sports/soccer/leagues).
    "fr.cup": ["fra.coupe_de_france"], "nl.cup": ["ned.cup"],
    "pt.cup": ["por.taca.portugal"], "br.cup": ["bra.copa_do_brazil"], "ar.cup": ["arg.copa"],
    "afc.cl": ["afc.champions"], "caf.cl": ["caf.champions"],

    # Women's leagues and cup.
    "es.w1": ["esp.w.1"], "fr.w1": ["fra.w.1"],
    "uwcl": ["uefa.wchampions"], "en.w.cup": ["eng.w.league_cup"],

    "sco.challenge": ["sco.challenge"], "efl.trophy": ["eng.trophy"], "en.faq": ["eng.fa_qual"],
    "cl.cup": ["chi.copa_chi"],

    # International.
    "wc.q.uefa": ["fifa.worldq.uefa"], "wc.q.conmebol": ["fifa.worldq.conmebol"],
    "wc.q.concacaf": ["fifa.worldq.concacaf"], "wc.q.caf": ["fifa.worldq.caf"],
    "wc.q.afc": ["fifa.worldq.afc"], "afcon.q": ["caf.nations_qual"],
    "wc.q.ofc": ["fifa.worldq.ofc"],
    "concacaf.gold.q": ["concacaf.gold_qual"],
    "uefa.nations": ["uefa.nations"], "concacaf.nations": ["concacaf.nations.league"],
    "friendly": ["fifa.friendly"], "u21.uefa.q": ["uefa.euro_u21_qual"],
}


_ESPN_DOWN = {"run": 0}      # consecutive days that failed on every host and retry
_ESPN_DOWN_AT = 20           # then ESPN is treated as unreachable: no more retries


def _espn_day(slug, day, timeout, errs, pause=1.0):
    """One competition, one date. Returns a list of raw event dicts.

    Each host is tried in turn; if all fail on something transient (timeout,
    reset, 5xx, 429) the round is repeated once after a pause, because one
    blip used to drop a whole day of fixtures silently. A 4xx such as 404 is an
    answer and is not retried. After _ESPN_DOWN_AT days in a row fail outright
    the retry is skipped, so a blocked network costs one pass, not two."""
    d = day.strftime("%Y%m%d")
    last = None
    for rnd in range(2):
        transient = False
        for host in ESPN_HOSTS:
            url = host + ESPN_PATH.format(slug=slug, d=d)
            try:
                req = urllib.request.Request(url, headers=ESPN_HEADERS)
                ev = json.loads(urllib.request.urlopen(req, timeout=timeout).read()).get("events") or []
                _ESPN_DOWN["run"] = 0
                return ev
            except urllib.error.HTTPError as e:
                last = f"{type(e).__name__} {e}"
                if e.code >= 500 or e.code == 429:
                    transient = True
            except Exception as e:
                last = f"{type(e).__name__} {e}"
                transient = True
        if not transient or _ESPN_DOWN["run"] >= _ESPN_DOWN_AT or rnd:
            break
        time.sleep(pause)
    _ESPN_DOWN["run"] += 1
    if last:
        errs.append(f"{slug} {d}: {last}")
    return []


NOT_PLAYED = ("STATUS_CANCELED", "STATUS_POSTPONED", "STATUS_ABANDONED",
              "STATUS_SUSPENDED", "STATUS_FORFEIT")
AFTER_90 = ("STATUS_FINAL_AET", "STATUS_FINAL_PEN")


def _row(ev):
    """One ESPN event -> the same row shape parse_fixture_txt produces."""
    comp = (ev.get("competitions") or [{}])[0]
    sides = comp.get("competitors") or []
    home = next((c for c in sides if c.get("homeAway") == "home"), None)
    away = next((c for c in sides if c.get("homeAway") == "away"), None)
    if not home or not away:
        return None
    iso = comp.get("date") or ev.get("date") or ""
    if len(iso) < 10:
        return None
    stype = (comp.get("status") or {}).get("type") or {}
    # completed is also set on abandoned or forfeited games, whose score is
    # partial or a placeholder: not a result, never graded.
    done = bool(stype.get("completed")) and stype.get("name") not in NOT_PLAYED
    # The board prices the 90-minute result. After extra time or a shootout
    # ESPN's score is the 120-minute one (a game level at 90 can read 2-1), so
    # it is not graded, as API-Football's AET / PEN rows use the 90-minute score.
    if stype.get("name") in AFTER_90:
        done = False
    hg = ag = None
    if done:
        try:
            hg, ag = int(home.get("score")), int(away.get("score"))
        except (TypeError, ValueError):
            hg = ag = None
    return {
        "date": iso[:10],
        "time": iso[11:16] if len(iso) >= 16 else None,
        "utc": True,     # the scoreboard's times are UTC; see kickoff_utc
        "round": (ev.get("season") or {}).get("slug"),
        "home": clean_name((home.get("team") or {}).get("displayName") or ""),
        "away": clean_name((away.get("team") or {}).get("displayName") or ""),
        "hg": hg, "ag": ag,
        # Only meaningful for internationals — a World Cup qualifier is
        # always a real home fixture, but a Nations League final or a
        # tournament played at a pre-set host is not, and pricing it as one
        # would hand a "home" side an advantage it was never given. ESPN's
        # own field name for this, unverified like every other field this
        # build hasn't hit yet — confirm on the first real international
        # fetch rather than assume it's spelled the same in every sport.
        "neutral": bool(comp.get("neutralSite", False)),
    }


def fetch_espn(code, start, end, timeout=25, log=None, clip=True, keep=False):
    """Fixtures for one competition across a date range, queried day by day.

    Returns the same row shape as parse_fixture_txt so callers cannot tell the
    difference. Failures are reported through `log` rather than swallowed: a
    blocked request and an empty competition are different problems and must
    not look identical.

    ESPN's dates= is a US Eastern day, but rows carry the UTC date, so an
    evening kick-off in the Americas comes back from Tuesday's query dated
    Wednesday. clip=True keeps only rows dated inside the window, which drops
    those; a caller walking day by day (backfill.walk) passes clip=False and
    de-duplicates itself, or it loses every evening game.

    keep=True (5 Dec 2026; the build's fixture window only): the last window
    that came back without an error is kept in .afcache, and when ESPN then
    fails (errors, nothing in the window) the kept rows still dated inside the
    window are used with a WARNING, up to ESPN_KEEP_DAYS old, so an outage does
    not drop a league off the board silently (Rule 9). Never for results.
    """
    slugs = ESPN_SLUGS.get(code)
    if not slugs:
        return [], False
    days = []
    d = start
    while d <= end:
        days.append(d)
        d += timedelta(days=1)

    for slug in slugs:
        rows, errs, seen = [], [], set()
        for day in days:
            for ev in _espn_day(slug, day, timeout, errs):
                r = _row(ev)
                if not r:
                    continue
                key = (r["date"], r["home"], r["away"])
                if key not in seen:
                    seen.add(key)
                    rows.append(r)
        inwin = (rows if not clip else
                 [r for r in rows if start.isoformat() <= r["date"] <= end.isoformat()])
        if log is not None:
            note = f"  ERROR {errs[0]}" if errs else ""
            log.append(f"{code}/{slug}: {len(rows)} returned, {len(inwin)} in window{note}")
        if inwin:
            if keep and clip and not errs:
                _espn_keep_write(code, slug, inwin)
            return inwin, True
        if keep and clip and errs:
            old = _espn_keep_read(code, slug, start, end)
            if old:
                if log is not None:
                    log.append(f"{code}/{slug}: WARNING ESPN failed ({errs[0]}); "
                               f"using {len(old)} kept fixture(s) from the last good read")
                print(f"WARNING: ESPN failed for {code}/{slug}: using the last good "
                      f"fixture window ({len(old)} rows)", file=sys.stderr)
                return old, True
    return [], False


ESPN_KEEP_DAYS = 3


def _espn_keep_path(code, slug):
    return os.path.join(AF_CACHE_DIR, "espnwin-" + re.sub(r"[^a-zA-Z0-9._-]", "_", f"{code}-{slug}") + ".json")


def _espn_keep_write(code, slug, rows):
    try:
        os.makedirs(AF_CACHE_DIR, exist_ok=True)
        p = _espn_keep_path(code, slug)
        tmp = f"{p}.{os.getpid()}.{threading.get_ident()}.tmp"
        with open(tmp, "w") as fh:
            json.dump({"at": time.time(), "rows": rows}, fh, separators=(",", ":"))
        os.replace(tmp, p)
    except (OSError, TypeError, ValueError):
        pass                          # a failed cache write never fails the build


def _espn_keep_read(code, slug, start, end):
    try:
        with open(_espn_keep_path(code, slug)) as fh:
            doc = json.load(fh)
        if time.time() - float(doc["at"]) > ESPN_KEEP_DAYS * 86400:
            return []
        return [r for r in doc["rows"]
                if start.isoformat() <= r["date"] <= end.isoformat()]
    except (OSError, ValueError, KeyError, TypeError):
        return []


# --- reconciling ESPN's club names with openfootball's ---------------------

# English exonyms against the local spellings openfootball uses. This is a whole
# class of failure rather than a handful of clubs: the live source says Prague,
# Cologne, Milan, Warsaw, Belgrade, the schedules say Praha, Köln, Milano,
# Warszawa, Beograd, and no amount of normalising letters bridges the two.
# Applied to the city token, so it fixes every club in that city at once rather
# than one alias per club.
CITIES = {
    "prague": "praha", "cologne": "koln", "munich": "munchen",
    "milan": "milano", "turin": "torino", "florence": "firenze",
    "genoa": "genova", "naples": "napoli", "rome": "roma",
    "seville": "sevilla", "lisbon": "lisboa", "warsaw": "warszawa",
    "moscow": "moskva", "athens": "athina", "copenhagen": "kobenhavn",
    "gothenburg": "goteborg", "vienna": "wien", "belgrade": "beograd",
    "bucharest": "bucuresti", "zurich": "zurich", "brussels": "brussel",
    "antwerp": "antwerpen", "the hague": "den haag", "hague": "den haag",
    "salonika": "thessaloniki", "nicosia": "lefkosia", "kiev": "kyiv",
    "bruges": "brugge", "ghent": "gent", "eindhoven": "eindhoven",
}


def _base(n):
    """Letters and generic words only. Deliberately stops before the city map
    and the alias table, because both of those have to be applied in a
    particular order and doing it inside here got them the wrong way round."""
    n = clean_name(n).lower()
    for a, b in (("&", "and"), ("-", " "), (".", ""), ("'", ""), ("ø", "o"), ("ë", "e"),
                 ("ł", "l"), ("ż", "z"), ("ą", "a"), ("ę", "e"), ("š", "s"), ("ž", "z"),
                 ("č", "c"), ("ș", "s"), ("ț", "t"), ("ă", "a"), ("â", "a"), ("î", "i"),
                 ("å", "a"), ("æ", "ae"), ("ğ", "g"), ("ı", "i"), ("ş", "s"),
                 ("é", "e"), ("è", "e"), ("ü", "u"), ("ö", "o"), ("ä", "a"), ("á", "a"),
                 ("í", "i"), ("ó", "o"), ("ú", "u"), ("ç", "c"), ("ñ", "n"),
                 # 13 Nov 2026: Portuguese and Turkish letters ESPN writes plain
                 # (Famalicão, Guimarães, İstanbul lowers to i + a combining dot)
                 ("ã", "a"), ("õ", "o"), ("ê", "e"), ("ô", "o"), ("\u0307", ""),
                 # 18 Nov 2026: Czech letters (openfootball writes Viktoria
                 # Plzeň, API-Football Plzen), for the Czech results fill
                 ("ň", "n"), ("ř", "r"), ("ý", "y"), ("ů", "u"), ("ě", "e"),
                 ("ť", "t"), ("ď", "d"),
                 # 20 Dec 2026: Romanian t with a cedilla (U+0163), which
                 # API-Football writes for Oţelul; the comma-below form above
                 # (U+021B) was folded, this one was not
                 ("ţ", "t")):
        n = n.replace(a, b)
    drop = {"fc", "cf", "afc", "sc", "ac", "as", "ss", "us", "cd", "ud", "rc",
            "sd", "ca", "sv", "tsg", "vfl", "vfb", "bv", "sk", "nk", "hnk",
            "the", "club", "de", "futbol", "calcio"}
    return " ".join(w for w in n.split() if w not in drop).strip()


def _nonum(norm):
    """The same name with bare numbers taken out.

    A number in a club name is nearly always a founding year, and only one of
    the two sources tends to carry it: openfootball says "Bayer 04 Leverkusen"
    where the live source says "Bayer Leverkusen", and containment cannot see
    through a token wedged into the middle of the name.

    Nearly always, though, is not always — CSKA Sofia and CSKA 1948 Sofia are
    two different clubs in the same city, and the year is the only thing
    telling them apart. So this is a last resort in match_team rather than part
    of the comparable form, and it still has to come back with exactly one
    candidate before anything is matched.
    """
    words = [w for w in norm.split() if not w.isdigit()]
    return " ".join(words) if words else norm


def _norm(n):
    """The comparable form of a club name.

    Aliases resolve first and the city map second. The other way round,
    "Inter Milan" becomes "inter milano" before the alias table gets a look at
    it, the alias for "inter milan" never fires, and the name goes on to be
    matched against whatever else is in Milan.
    """
    b = _base(n)
    b = ALIASES.get(b, b)
    return " ".join(CITIES.get(w, w) for w in b.split())


# A candidate whose whole name reduces to a city and nothing else cannot
# identify a club: every side in that city contains it. Matching "Inter Milan"
# against a candidate that has reduced to "milano" returned AC Milan, which is
# the exact failure the conservative matching here exists to prevent, and it
# would have priced the fixture with another club's rating and said nothing.
def _bare_place(norm):
    toks = set(norm.split())
    return bool(toks) and toks <= set(CITIES.values())


# ESPN abbreviates; openfootball spells out. Normalisation cannot bridge
# "Man City" to "Manchester City" or "Spurs" to "Tottenham Hotspur", so the
# common cases are listed explicitly. Extend this as mismatches show up on the
# site as "not rated" rows.
ALIASES = {
    # 13 Nov 2026: Belgian Pro League, ESPN's spellings
    "racing genk": "krc genk", "royal charleroi": "sporting charleroi",
    "sint truidense": "stvv", "union st gilloise": "royale union saint gilloise",
    # 18 Nov 2026: Czech First League, API-Football's short spelling
    "plzen": "viktoria plzen",
    # 20 Dec 2026: Liga I, API-Football's full names for football-data's short
    # ones (the first CI read of rou.1 in AF_LAG refused the fill on these)
    "sepsi osk sfantu gheorghe": "sepsi sf gheorghe",
    "universitatea cluj": "u cluj", "universitatea craiova": "univ craiova",
    "man city": "manchester city", "man utd": "manchester united",
    "man united": "manchester united", "spurs": "tottenham hotspur",
    "wolves": "wolverhampton wanderers", "nottm forest": "nottingham forest",
    "brighton": "brighton and hove albion", "leicester": "leicester city",
    "newcastle": "newcastle united", "west ham": "west ham united",
    "leeds": "leeds united", "west brom": "west bromwich albion",
    "sheff utd": "sheffield united", "sheff wed": "sheffield wednesday",
    "bayern munich": "bayern munchen", "borussia mgladbach": "borussia monchengladbach",
    "monchengladbach": "borussia monchengladbach", "dortmund": "borussia dortmund",
    "leverkusen": "bayer leverkusen", "eintracht frankfurt": "eintracht frankfurt",
    "inter milan": "internazionale milano", "inter": "internazionale milano",
    "ac milan": "milan", "roma": "roma", "atletico madrid": "atletico madrid",
    "atleti": "atletico madrid", "athletic club": "athletic club",
    "real sociedad": "real sociedad", "psg": "paris saint germain",
    "paris sg": "paris saint germain", "marseille": "olympique marseille",
    "lyon": "olympique lyonnais", "psv eindhoven": "psv",
    "ajax": "ajax", "porto": "porto", "benfica": "benfica",
    # Sporting has to name the city. Mapping it to a bare "sporting" made it
    # ambiguous between Lisbon and Braga, the matcher correctly refused to
    # guess, and every Sporting tie in Europe rendered as a club with no
    # rating on file.
    "sporting cp": "sporting clube portugal",
    "sporting lisbon": "sporting clube portugal",
    "sporting braga": "sporting clube braga",
    "braga": "sporting clube braga",
    # Found by eurotest.py: European fixture names that never reached their
    # domestic club. Each one was a tie priced off two placeholder ratings.
    "sl benfica": "benfica",
    "az alkmaar": "az",
    "red bull salzburg": "rb salzburg", "salzburg": "rb salzburg",
    "olympiacos": "olympiakos piraeus", "olympiakos": "olympiakos piraeus",
    "pae olympiakos sfp": "olympiakos piraeus",
    "qarabag": "qarabag fk", "qarabag agdam fk": "qarabag fk",
    "pafos": "paphos",
    # "Club Brugge" loses "club" as a generic word and reduces to the bare
    # city, which the matcher rightly refuses (Cercle Brugge is also there).
    "brugge": "brugge kv",
    # ESPN's Austrian and Greek spellings against openfootball's (13 Nov 2026,
    # from the lagging-league fill: current/at.1 and gr.1 against the 2026-27 files)
    "rheindorf altach": "scr altach", "wsg swarovski tirol": "wsg tirol",
    "aek athens": "aek", "ofi crete": "ofi", "saint johnstone": "st johnstone",
    # the first lagging-league build's unmatched names (13 Nov 2026 CI log)
    "athletico pr": "paranaense", "atletico mg": "mineiro",
    "red bull bragantino": "rb bragantino", "deportivo": "deportivo la coruna",
    "nec nijmegen": "nec", "erzurum bb": "bb erzurumspor",
    # 19 Nov 2026: API-Football's Süper Lig spelling; the one unmatched name
    # that kept every tr.1 row from taking API-Football's kick-off (#417)
    "erzurumspor fk": "bb erzurumspor",
    # 20 Nov 2026: API-Football's Championship spellings, the two unmatched
    # names that kept every en.2 row from taking its kick-off under AF_RETIME
    # (11:05 UTC build: "club names unmatched: QPR; Sheffield Utd")
    "sheffield utd": "sheffield united", "qpr": "queens park rangers",
    # 22 Nov 2026 (night): API-Football's Scottish spelling; "Dundee Utd"
    # otherwise reduces to "Dundee", a second club, and the matcher refuses
    # the league whole under sources.AF_RESCHEDULE
    "dundee utd": "dundee united",
    # 3 Dec 2026: API-Football's Ligue 1 spelling (groupings.AF_SPELLINGS has
    # it for prices since 26 Nov); without it fr.1 refuses AF_CONFIRM whole
    "rennes": "stade rennais",
    # 3 Dec 2026 (morning): API-Football's Troyes; the one unmatched name that
    # kept every fr.1 row out of build.confirm_moves on the 07:05 UTC build, so
    # Toulouse v Paris Saint-Germain and Marseille v Nice stayed on the wrong
    # day, unpriced ("fr.1: moved kick-offs not checked ... Estac Troyes")
    "estac troyes": "es troyes",
    # 4 Dec 2026: API-Football's Austrian and LaLiga 2 spellings
    # (groupings.AF_SPELLINGS has both for prices); the 21:31 UTC build of
    # 3 Dec refused at.1 and es.2 whole in build.confirm_moves on them
    # ("moved kick-offs not checked, club names unmatched: WSG Wattens" and
    # "... Celta de Vigo II"), so no TV-moved game in either league moved
    "wsg wattens": "wsg tirol", "celta vigo ii": "celta fortuna",
    # 11 Dec 2026: The Odds API's Scottish spelling; the 04:20 UTC build could
    # not read its event list for sco.1 ("Odds API names unmatched: Hearts"),
    # so Saint Johnstone v Rangers stayed unconfirmed. Exact name only: Kelty
    # Hearts keeps its own name (claude/hearts-spelling-2026-12-11.md)
    "hearts": "heart of midlothian",
    # 11 Dec 2026 (night): openfootball's own spellings changed between
    # seasons, so five core-league clubs lost their prior season and were rated
    # from this season alone (claude/prior-season-spellings-2026-12-11.md):
    # the 2024-25 and 2025-26 files say "AEK Athen", "Aris Saloniki", "OFI
    # Heraklion", "Sint-Truidense VV" and "Oud-Heverlee Leuven"; 2026-27 says
    # AEK, Aris Thessaloniki, OFI, STVV and OH Leuven. Exact names only (AEK
    # Larnaca, Aris Limassol, OFI's namesakes untouched)
    "aek athen": "aek", "aris saloniki": "aris thessaloniki",
    "ofi heraklion": "ofi", "sint truidense vv": "stvv",
    "oud heverlee leuven": "oh leuven",
}


# Youth, academy and reserve sides (6 Oct 2026). "Sunderland U21" in the EFL
# Trophy matched "Sunderland" by containment and was priced as the Premier
# League first team (54% away at Sheffield Wednesday). A containment match
# now needs the same markers on both sides; an exact name still matches.
_SIDE_RE = re.compile(r"\b(u-?\d{2}|under[- ]?\d{2}|sub-?\d{2}|ii|iii|b|reserves?|youth|"
                      r"academy|jong|castilla|primavera|juvenil|atl[eè]tic)\b", re.I)


def _side_marks(name):
    return frozenset(m.lower().replace("-", "").replace(" ", "")
                     for m in _SIDE_RE.findall(name or ""))


def match_team(name, pool):
    """Map a live-source club name onto a rated team, or None.

    Deliberately conservative: an exact normalised match, then a containment
    match with two guards, and nothing cleverer. A wrong match would silently
    price a fixture with another club's rating, which is far worse than leaving
    it unrated — an unrated fixture says so on the page, a mismatched one lies
    quietly.
    """
    if name in pool:
        return name
    target = _norm(name)
    if not target:
        return None

    norm = {}
    for t in pool:
        norm.setdefault(_norm(t), t)
    if target in norm:
        return norm[target]

    side = _side_marks(name)
    hits = [(k, v) for k, v in norm.items()
            if (target in k or k in target) and min(len(k), len(target)) >= 4
            # guard one: a candidate that is only a city name identifies nobody
            and not _bare_place(k)
            # guard three: a youth or reserve side is not its senior club
            and _side_marks(v) == side]
    # guard two: more than one candidate means the name is ambiguous, and a
    # guess here is a silently wrong rating rather than a visible gap
    if len(hits) == 1:
        return hits[0][1]
    if hits:
        return None

    # Last resort: try again with founding years taken out of both sides. Both
    # guards still apply, so a name that only a year separates from another
    # club comes back unmatched rather than wrong.
    bare = _nonum(target)
    hits = [(k, v) for k, v in ((_nonum(k), v) for k, v in norm.items())
            if (bare in k or k in bare) and min(len(k), len(bare)) >= 4
            and not _bare_place(k) and _side_marks(v) == side]
    hits = {v for _, v in hits}
    return next(iter(hits)) if len(hits) == 1 else None
