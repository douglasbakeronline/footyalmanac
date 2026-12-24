#!/usr/bin/env python3
"""
Bookmaker prices, and the test of whether the model can find value in them.

    python3 odds.py --report          run the backtest, print it, write the report
    python3 odds.py --live            fetch this week's prices and show the matches

Where the prices come from
--------------------------
football-data.co.uk, free, no key. Two kinds of file:

  fixtures.csv       the next round in 22 divisions (England down to the
                     National League, Scotland, the big five and their second
                     tiers, Netherlands, Belgium, Portugal, Turkey, Greece).
                     Collected Friday afternoon for the weekend, Tuesday
                     lunchtime for midweek. So the prices shown are a snapshot,
                     not live: they will have moved by kick-off.
  mmz4281/<yy>/<div>.csv
                     every past match of a season with its result, the same
                     prices, and the closing prices. This is what the test
                     below is built on.

What "value" means here, and why it is gated
--------------------------------------------
A price is value if the model thinks the outcome is likelier than the price
implies: model probability x best price > 1. That test is only worth anything
if the model is actually better than the market somewhere. Most models are not,
and one that is badly calibrated finds "value" exactly where it is wrong: this
model is under-confident about big favourites, so an ungated value finder would
mostly point at the underdogs in those games.

So value is never shown on trust. backtest() replays the last completed season
and the current one: the model's morning-of prediction against the prices on
the file for the same matches. It measures three things:

  1. Log loss, model against market. Who prices matches better overall.
  2. Closing line value on the bets the model would have made: did the price
     taken beat the closing price? The least noisy evidence of an edge there
     is, because it does not wait for results to wash out luck.
  3. Profit on the same bets at the best price, flat stakes.

Value flags appear on the site only when the report says the model beats the
closing line on both seasons. Otherwise the site shows the market's number and
the best price beside the model's, and nothing more. The report lives in
current/odds-report.json, is refreshed weekly by the daily build, and is
committed with the rest of current/.

Standard library only.
"""
import csv, gzip, io, json, math, os, random, sys, time, urllib.request
from datetime import date, datetime, timedelta, timezone
from difflib import SequenceMatcher

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E
import sources as S

HERE = os.path.dirname(os.path.abspath(__file__))
REPORT = os.path.join(HERE, "current", "odds-report.json")
BASE = "https://www.football-data.co.uk"
LIVE_URL = BASE + "/fixtures.csv"
HIST_URL = BASE + "/mmz4281/{yy}/{div}.csv"
REFRESH_DAYS = 7

# football-data division -> this project's competition code
DIVS = {
    "E0": "en.1", "E1": "en.2", "E2": "en.3", "E3": "en.4", "EC": "en.5",
    "SC0": "sco.1", "SC1": "sco.2",
    "D1": "de.1", "D2": "de.2", "I1": "it.1", "I2": "it.2",
    "SP1": "es.1", "SP2": "es.2", "F1": "fr.1", "F2": "fr.2",
    "N1": "nl.1", "B1": "be.1", "P1": "pt.1", "T1": "tr.1", "G1": "gr.1",
}

# A "best price" more than this far above the market average is a stale or
# mistyped line, not a price anyone could have taken.
MAX_SANE = 1.25

# The value gate. A bet is a model pick of Lean or better (>= 55%) whose best
# price beats the model's own fair price by EDGE.
EDGE = 0.05
PICK_MIN = 0.55
MIN_BETS = 60          # fewer bets than this in a season proves nothing
MAX_P_WORSE = 0.10     # closing line value must be positive with this confidence

# football-data's own abbreviations that the club matcher cannot see through.
# Everything else is handled by sources._norm plus the similarity test below.
ALIASES = {
    "Ein Frankfurt": "Eintracht Frankfurt", "M'gladbach": "Monchengladbach",
    "Sp Lisbon": "Sporting CP", "Sp Braga": "Braga", "Sp Gijon": "Sporting Gijon",
    "Ath Madrid": "Atletico Madrid", "Ath Bilbao": "Athletic Bilbao",
    "Sociedad": "Real Sociedad", "Vallecano": "Rayo Vallecano",
    "Espanol": "Espanyol", "La Coruna": "Deportivo La Coruna",
    "Santander": "Racing Santander", "Queen of Sth": "Queen of the South",
    "Inverness C": "Inverness Caledonian Thistle", "Bristol Rvs": "Bristol Rovers",
    "Raith Rvs": "Raith Rovers", "Sheffield Weds": "Sheffield Wednesday",
    "Peterboro": "Peterborough", "For Sittard": "Fortuna Sittard",
    "Buyuksehyr": "Basaksehir", "Goztep": "Goztepe", "St. Gilloise": "Union Saint-Gilloise",
    "Nijmegen": "NEC", "Den Haag": "ADO Den Haag", "St Etienne": "Saint-Etienne",
    "QPR": "Queens Park Rangers", "Wolves": "Wolverhampton",
}


# ---------------------------------------------------------------------------
# fetching and parsing
# ---------------------------------------------------------------------------

def _get(url, tries=3, log=None):
    """The file as text, or None. Backs off politely on a rate limit. A 4xx
    other than 429 is an answer (a file that does not exist): not retried. No
    pause after the last try, and a failure is always named in `log`."""
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "football-almanac/1.0"})
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read().decode("utf-8-sig", errors="replace")
        except Exception as e:
            last = e
            if log is not None:
                log.append(f"{url}: {e}")
            code = getattr(e, "code", None)
            if isinstance(code, int) and 400 <= code < 500 and code != 429:
                break
            if i + 1 < tries:
                time.sleep(2 + 4 * i)
    if log is not None:
        log.append(f"football-data.co.uk unreachable after retries: {url} ({last})")
    return None


def _num(r, key):
    try:
        v = float(r.get(key) or "")
        return v if v > 1.0 else None
    except ValueError:
        return None


def _triple(r, keys):
    t = [_num(r, k) for k in keys]
    return t if all(t) else None


def _date(s):
    for fmt in ("%d/%m/%Y", "%d/%m/%y"):
        try:
            return datetime.strptime(s.strip(), fmt).date().isoformat()
        except (ValueError, AttributeError):
            pass
    return None


def parse(text):
    """Rows of a football-data file: one dict per match with prices."""
    out = []
    if not text:
        return out
    for r in csv.DictReader(io.StringIO(text.lstrip("\ufeff"))):
        code = DIVS.get((r.get("Div") or "").strip())
        d = _date(r.get("Date") or "")
        home = (r.get("HomeTeam") or r.get("Home") or "").strip()
        away = (r.get("AwayTeam") or r.get("Away") or "").strip()
        if not code or not d or not home or not away:
            continue
        avg = _triple(r, ("AvgH", "AvgD", "AvgA"))
        if not avg:
            continue
        ftr = (r.get("FTR") or "").strip()
        out.append({
            "code": code, "date": d, "time": (r.get("Time") or "").strip() or None,
            "home": home, "away": away,
            "avg": avg,
            "max": _triple(r, ("MaxH", "MaxD", "MaxA")),
            "close": (_triple(r, ("PSCH", "PSCD", "PSCA"))
                      or _triple(r, ("AvgCH", "AvgCD", "AvgCA"))),
            "result": {"H": 0, "D": 1, "A": 2}.get(ftr),
            # 24 Dec 2026: the final score and the Asian handicap (the home
            # side's line, then home and away prices), for the "wins by a
            # distance" read in tools/prime_seasons.py. No model reads them.
            "goals": _score(r), "ah": _handicap(r),
        })
    return out


def _cell(r, k):
    try:
        return float(r.get(k) or "")
    except ValueError:
        return None


def _score(r):
    h, a = _cell(r, "FTHG"), _cell(r, "FTAG")
    return None if h is None or a is None else [int(h), int(a)]


def _handicap(r):
    line, h, a = _cell(r, "AHh"), _cell(r, "AvgAHH"), _cell(r, "AvgAHA")
    if line is None or not h or not a or h <= 1 or a <= 1:
        return None
    return {"line": line, "avg": [h, a], "max": [_cell(r, "MaxAHH") or h, _cell(r, "MaxAHA") or a]}


def fair(odds):
    """Market probabilities with the bookmaker's margin taken out."""
    inv = [1.0 / o for o in odds]
    s = sum(inv)
    return [x / s for x in inv]


def best(row):
    """The best price per outcome that is plausibly real."""
    a, m = row["avg"], row.get("max")
    if not m:
        return list(a)
    return [mx if mx <= av * MAX_SANE else av for mx, av in zip(m, a)]


# ---------------------------------------------------------------------------
# matching a price to a fixture
# ---------------------------------------------------------------------------

def _tokens(name):
    return S._norm(ALIASES.get(name, name)).split()


def name_sim(a, b):
    """0..1. Token prefixes carry most of it, because football-data shortens
    words ("Nott'm", "Weds", "Sp") rather than rewording them."""
    ta, tb = _tokens(a), _tokens(b)
    if not ta or not tb:
        return 0.0
    short, long_ = (ta, tb) if len(ta) <= len(tb) else (tb, ta)
    hit = 0
    for t in short:
        for u in long_:
            n = 0
            while n < min(len(t), len(u)) and t[n] == u[n]:
                n += 1
            if n >= min(4, len(t), len(u)):
                hit += 1
                break
    tok = hit / len(short)
    return max(tok, SequenceMatcher(None, " ".join(ta), " ".join(tb)).ratio())


def match(price_rows, fixtures):
    """{fixture key: price row}. A price is only attached when exactly one of
    the fixtures in that competition on that day (a day either side, for
    time zones) is clearly the same match. A price that fits two fixtures, or
    none well, is dropped: a missing price costs nothing, a wrong one misleads.

    fixtures: iterable of (key, code, date, home, away).
    """
    idx = {}
    for key, code, d, h, a in fixtures:
        idx.setdefault((code, d), []).append((key, h, a))
    out, used = {}, set()
    for r in price_rows:
        d0 = date.fromisoformat(r["date"])
        cands = []
        for off in (0, -1, 1):
            cands = idx.get((r["code"], (d0 + timedelta(days=off)).isoformat()), [])
            if cands:
                break
        scored = []
        for key, h, a in cands:
            sh, sa = name_sim(r["home"], h), name_sim(r["away"], a)
            if min(sh, sa) >= 0.5:
                scored.append((sh + sa, key))
        scored.sort(reverse=True)
        if not scored:
            continue
        if len(scored) > 1 and scored[0][0] - scored[1][0] < 0.25:
            continue
        key = scored[0][1]
        if key in used:
            continue
        used.add(key)
        out[key] = r
    return out


def market_block(r, model_p=None):
    """What the page shows for one fixture."""
    fp = fair(r["avg"])
    b = best(r)
    blk = {"p": [round(x, 4) for x in fp], "best": [round(x, 2) for x in b],
           "avg": [round(x, 2) for x in r["avg"]]}
    if model_p:
        blk["ev"] = [round(mp * bp - 1, 4) for mp, bp in zip(model_p, b)]
    return blk


LIVE_KEEP = os.path.join(S.AF_CACHE_DIR, "odds-live-fixtures.csv")
LIVE_KEEP_MAX_H = 36          # a last good copy older than this is not used


def fetch_live(log=None, keep=None, now=None):
    """football-data.co.uk's upcoming prices. A good copy is kept in .afcache;
    when the fetch fails the copy is used (up to LIVE_KEEP_MAX_H old) with a
    warning, so one outage no longer drops every price, and with them the
    Edge flags, from the build silently (Rule 9). Empty only when there is no
    copy or it is too old, and that is said in the log."""
    keep = keep or LIVE_KEEP
    text = _get(LIVE_URL, log=log)
    if text:
        try:
            os.makedirs(os.path.dirname(keep), exist_ok=True)
            tmp = f"{keep}.{os.getpid()}.tmp"
            with open(tmp, "w", encoding="utf-8") as fh:
                fh.write(text)
            os.replace(tmp, keep)
        except OSError:
            pass                      # a failed cache write never fails the build
        return parse(text)
    try:
        age_h = ((now or time.time()) - os.path.getmtime(keep)) / 3600
        with open(keep, encoding="utf-8") as fh:
            old = fh.read()
    except OSError:
        old, age_h = None, None
    if old and age_h <= LIVE_KEEP_MAX_H:
        if log is not None:
            log.append(f"WARNING: football-data.co.uk prices unreachable: using the last good copy "
                       f"({age_h:.1f} hours old)")
        return parse(old)
    if log is not None:
        log.append("WARNING: football-data.co.uk prices unreachable and "
                   + ("no earlier copy" if old is None else f"the last copy is {age_h:.0f} hours old")
                   + ": no bookmaker prices from this source this build")
    return []


# ---------------------------------------------------------------------------
# API-Football prices for every fixture it lists (22 Oct 2026, Douglas)
# ---------------------------------------------------------------------------
# football-data.co.uk covers 22 divisions and updates twice a week, so on
# 22 Oct 0 of 2,188 upcoming fixtures carried a price. API-Football (paid,
# 7,500 calls a day, ~100 used) lists Match Winner prices from every bookmaker
# it carries, ten fixtures a page, by date. One date is read whole, cached in
# .afcache (kept between CI runs), so a build costs a page per ten priced
# fixtures and only when the cache has aged out. Display only: these prices
# never feed a model or the Daily List, and do not set the value tag, whose
# gate was tested on football-data.co.uk's prices alone.

AF_ODDS_TTL_NEAR = 90 * 60       # today and tomorrow: prices move
AF_ODDS_TTL_FAR = 4 * 3600       # further out: they barely do
AF_FRUGAL_TTL = 24 * 3600        # a push-triggered build reuses prices this old (30 Oct 2026)
AF_ODDS_MAX_PAGES = 150          # a date's ceiling: 1,500 priced fixtures
AF_ODDS_SIDE = {"Home": 0, "Draw": 1, "Away": 2}
AF_ODDS_VERSION = 3              # 2: max / maxBook over UK-licensed books only (25 Oct 2026); 3: ukBooks per side (29 Oct 2026)


def _af_odds_path(d):
    return os.path.join(S.AF_CACHE_DIR, f"odds-date-{d.isoformat()}.json.gz")


# 25 Oct 2026 (review bug 2): the best price used to be the maximum over every
# bookmaker API-Football carries, so the Card named 1xBet, Betano and Dafabet,
# which a UK punter cannot use, and one stale book set the maximum unchallenged.
# "Best" is now the best among UK-licensed books only. Matched on API-Football's
# bookmaker names, case-insensitively and ignoring spaces, so "Sky Bet",
# "SkyBet" and "888Sport" all match. Average stays over every bookmaker.
UK_BOOKS = ("Bet365", "William Hill", "Betfair", "Paddy Power", "Betway", "Unibet", "Ladbrokes", "Coral",
            "Betfred", "Sky Bet", "BetVictor", "888sport")
_UK_KEYS = {b.replace(" ", "").lower() for b in UK_BOOKS}


def uk_name(name):
    """The UK_BOOKS spelling of a bookmaker name, or the name as given."""
    k = str(name or "").replace(" ", "").replace("-", "").replace(".", "").lower()
    return next((b for b in UK_BOOKS if b.replace(" ", "").lower() == k), name)


def uk_book(name):
    """Whether a bookmaker name (as API-Football or another source spells it) is on UK_BOOKS."""
    if not name:
        return False
    k = str(name).replace(" ", "").replace("-", "").replace(".", "").lower()
    return k in _UK_KEYS


def af_parse_odds(items):
    """{fixture id: {"avg": [h, d, a], "max": [h, d, a], "maxBook": [..],
    "books": n}} from /odds response items, Match Winner (bet 1) only. The
    average is over every bookmaker; max and maxBook are the best price among
    UK-licensed books (UK_BOOKS). When none priced a side, max falls back to
    the average and maxBook is None."""
    out = {}
    for item in items or []:
        fid = (item.get("fixture") or {}).get("id")
        if not fid:
            continue
        sides, books = ([], [], []), set()
        top = [(0.0, None), (0.0, None), (0.0, None)]   # best UK price per side and who offers it
        uk_px = [{}, {}, {}]                              # 29 Oct 2026: each UK book's price per side
        for b in item.get("bookmakers") or []:
            uk = uk_book(b.get("name"))
            for bet in b.get("bets") or []:
                if bet.get("id") != 1:
                    continue
                for v in bet.get("values") or []:
                    i = AF_ODDS_SIDE.get(v.get("value"))
                    try:
                        o = float(v.get("odd"))
                    except (TypeError, ValueError):
                        continue
                    if i is not None and o > 1.0:
                        sides[i].append(o); books.add(b.get("name") or b.get("id"))
                        if uk and o > top[i][0]: top[i] = (o, b.get("name"))
                        if uk: uk_px[i][uk_name(b.get("name"))] = round(o, 2)
        if all(sides):
            avg = [round(sum(x) / len(x), 3) for x in sides]
            out[str(fid)] = {"avg": avg,
                             "max": [t[0] if t[1] else a for t, a in zip(top, avg)], "books": len(books),
                             # 25 Oct 2026: which UK bookmaker has the best price, for the Bets tab
                             "maxBook": [t[1] for t in top], "ukBooks": uk_px}
    return out


def af_odds_day(d, log=None, now=None):
    """Every API-Football Match Winner price on one UTC date, {fid: row}.
    Cached; a failed fetch keeps the last copy rather than an empty one."""
    now = now or time.time()
    path, stale = _af_odds_path(d), None
    try:
        with gzip.open(path, "rt", encoding="utf-8") as fh:
            doc = json.load(fh)
        stale = doc.get("rows") or {}
        near = (d - datetime.fromtimestamp(now, timezone.utc).date()).days <= 1
        # A copy parsed before the UK-only best price (AF_ODDS_VERSION) is re-read.
        ttl = AF_ODDS_TTL_NEAR if near else AF_ODDS_TTL_FAR
        # 30 Oct 2026: a build that a push to main started (AF_FRUGAL, set by
        # deploy.yml) reuses any price copy from the last day; the scheduled
        # builds refresh them. A code change should not cost a day's allowance.
        if os.environ.get("AF_FRUGAL"): ttl = max(ttl, AF_FRUGAL_TTL)
        if doc.get("v") == AF_ODDS_VERSION and now - doc.get("fetched", 0) < ttl:
            return stale
    except (OSError, ValueError):
        pass
    if not os.environ.get("API_FOOTBALL_KEY"):
        return stale or {}
    rows, page, total, calls = {}, 1, 1, 0
    while page <= min(total, AF_ODDS_MAX_PAGES):
        q = f"/odds?date={d.isoformat()}&bet=1&page={page}"
        items = S._af_get(q); calls += 1
        if not items and page == 1:
            break
        rows.update(af_parse_odds(items))
        total = int((S.AF_PAGING.get(q) or {}).get("total") or page)
        page += 1
    if not rows:
        if log is not None:
            # 2 Dec 2026: once the run is spent or stood down for the Card's
            # reserve, _af_get makes no request; saying "nothing returned (1
            # calls)" read as API-Football answering empty.
            if S._AF_SPENT[0]:
                why = "not asked, the day's allowance is used up; "
            elif S._AF_RESERVED[0]:
                why = "not asked, the last calls are kept for the Card's prices; "
            else:
                why = f"nothing returned ({calls} calls), "
            log.append(f"API-Football odds {d}: {why}"
                       + ("kept the last copy" if stale else "no copy on file"))
        return stale or {}
    os.makedirs(S.AF_CACHE_DIR, exist_ok=True)
    with gzip.open(path, "wt", encoding="utf-8") as fh:
        json.dump({"fetched": now, "v": AF_ODDS_VERSION, "rows": rows}, fh)
    if log is not None:
        log.append(f"API-Football odds {d}: {len(rows)} fixtures priced, {calls} calls")
    return rows


def af_fixture_index(dates):
    """API-Football's own fixtures on these UTC dates (the build's cached day
    pool, normally no calls): [(fid, kick-off, home, away, league id,
    country)]. The league id and country (17 Dec 2026) let match_af refuse a
    fixture from another competition; a day file written before 20 Oct 2026
    carries no country (None)."""
    out = []
    for d in sorted(dates):
        try:
            fx = S._af_day(d)
        except Exception:
            continue
        for f in fx:
            when = (f.get("fixture") or {}).get("date")
            try:
                t = datetime.fromisoformat(when.replace("Z", "+00:00")) if when else None
            except ValueError:
                t = None
            lg = f.get("league") or {}
            out.append((str(f["fixture"]["id"]), t, f["teams"]["home"]["name"], f["teams"]["away"]["name"],
                        lg.get("id"), lg.get("country")))
    return out


# 17 Dec 2026 (claude/af-match-league-guard-2026-12-17.md): match_af took any
# fixture of the day whose names cleared 0.5, whatever its competition, so a
# game API-Football's day pool did not list took another country's: Mintack v
# Tonnerre (Cameroon's Elite Two) read Manacor v Porreres (Spain), Kastoria v
# Vatolakkos (Gamma Ethniki) read Kalamata v Levadiakos, Sportivo Trinidense v
# Deportivo Recoleta (Paraguay) read Deportivo Lara v Fundacion Lara
# (Venezuela). All eight graded results periods.py named as "scored another
# way" were such matches, and build.py and markets.py attach prices through
# the same matcher. A candidate is now refused when the board's league has a
# known API-Football id and the fixture's is another, or when the names are
# not both strong (MATCH_STRONG) and the countries differ.
MATCH_STRONG = 0.8
_NO_COUNTRY = {"Europe", "World", "International", "Asia", "Africa", "CONCACAF", "South America", "Oceania"}


def af_league_id(code):
    """API-Football's league id for a board league code, or None when the
    build has none on file: af.<id>, sources.AF and the hand-set lists, a
    league's own afId."""
    if not code:
        return None
    if code.startswith("af.") and code[3:].isdigit():
        return int(code[3:])
    for table in (S.AF, S.AF_UNTIMED, S.AF_RETIME, S.AF_CONFIRM, S.AF_LAG,
                  getattr(S, "AF_RESCHEDULE", {})):
        lid = table.get(code) if isinstance(table, dict) else None
        if lid:
            return int(lid)
    lid = (E.LEAGUES.get(code) or {}).get("afId")
    return int(lid) if lid else None


def _board_country(code):
    c = (E.LEAGUES.get(code) or {}).get("country") if code else None
    return None if not c or c in _NO_COUNTRY else E.canon_country(c)


def _other_competition(code, lid, country, sh, sa, want=None, mine=None):
    """True when an index fixture plainly belongs to another competition than
    the board league `code` (see MATCH_STRONG above). `want` and `mine`, the
    league's id and country, may be passed in when already looked up."""
    want = af_league_id(code) if want is None else want
    if want and lid and int(lid) != want:
        return True
    mine = _board_country(code) if mine is None else mine
    if mine and country and country not in _NO_COUNTRY and E.canon_country(country) != mine:
        return min(sh, sa) < MATCH_STRONG
    return False


def match_af(games, index, refused=None):
    """{key: fid} for games = [(key, kick-off datetime or None, date str, home,
    away[, board league code])]. A fixture matches on both names (name_sim >=
    0.5 each) and a kick-off within 90 minutes, or the same date when the board
    has no time; with a league code, never a fixture of another competition
    (_other_competition). Index rows are (fid, kick-off, home, away[, league
    id, country]). Ambiguous or reused fixtures are dropped: a wrong price
    misleads. `refused`, a list, collects the keys left unmatched that a
    fixture of another competition would otherwise have taken."""
    by_date = {}
    for row in index:
        fid, t, h, a = row[:4]
        lid, country = (tuple(row[4:6]) + (None, None))[:2]
        if t:
            by_date.setdefault(t.date().isoformat(), []).append((fid, t, h, a, lid, country))
    out, used = {}, set()
    for g in games:
        key, t, d, h, a = g[:5]
        code = g[5] if len(g) > 5 else None
        want, mine = (af_league_id(code) or 0, _board_country(code) or "") if code else (0, "")
        d0 = date.fromisoformat(d)
        cands = [c for off in (0, -1, 1) for c in by_date.get((d0 + timedelta(days=off)).isoformat(), [])]
        scored, other = [], False
        for fid, ft, fh, fa, lid, country in cands:
            if t and abs((t - ft).total_seconds()) > 5400:
                continue
            if not t and ft.date() != d0:
                continue
            sh, sa = name_sim(h, fh), name_sim(a, fa)
            if min(sh, sa) >= 0.5:
                if code and _other_competition(code, lid, country, sh, sa, want, mine):
                    other = True
                else:
                    scored.append((sh + sa, fid))
        scored.sort(reverse=True)
        if not scored and other and refused is not None:
            refused.append(key)
        if not scored or (len(scored) > 1 and scored[0][0] - scored[1][0] < 0.25):
            continue
        fid = scored[0][1]
        if fid in used:
            continue
        used.add(fid); out[key] = fid
    return out


def af_prices(dates, log=None):
    """Every API-Football price for these UTC dates, {fid: row}."""
    out = {}
    for d in sorted(dates):
        out.update(af_odds_day(d, log=log))
    return out


# ---------------------------------------------------------------------------
# the backtest
# ---------------------------------------------------------------------------

def _yy(season):
    """'2025-26' -> '2526'."""
    return season[2:4] + season[5:7]


def _boot(xs, reps=1500, seed=11):
    """Mean, and the bootstrap probability that the true mean is <= 0."""
    if not xs:
        return 0.0, 1.0
    rng = random.Random(seed)
    n = len(xs)
    mu = sum(xs) / n
    worse = sum(1 for _ in range(reps)
                if sum(xs[rng.randrange(n)] for _ in range(n)) / n <= 0)
    return mu, worse / reps


def evaluate(pairs):
    """pairs: [(model probabilities, price row)] for matches with a result."""
    n = len(pairs)
    if not n:
        return {"n": 0}
    ll_model = ll_mkt = 0.0
    clv, pnl = [], []
    for mp, r in pairs:
        y = r["result"]
        ll_model += -math.log(max(mp[y], 1e-12))
        ll_mkt += -math.log(max(fair(r["avg"])[y], 1e-12))
        pick = max(range(3), key=lambda i: mp[i])
        if mp[pick] < PICK_MIN:
            continue
        price = best(r)[pick]
        if mp[pick] * price - 1 < EDGE:
            continue
        pnl.append((price - 1) if y == pick else -1.0)
        if r.get("close"):
            clv.append(price * fair(r["close"])[pick] - 1)
    clv_mu, clv_p = _boot(clv)
    roi_mu, roi_p = _boot(pnl)
    return {
        "n": n,
        "logLossModel": round(ll_model / n, 4), "logLossMarket": round(ll_mkt / n, 4),
        "bets": len(pnl), "roi": round(roi_mu, 4), "pRoiNotPositive": round(roi_p, 3),
        "clvBets": len(clv), "clv": round(clv_mu, 4), "pClvNotPositive": round(clv_p, 3),
    }


def model_probs(rows):
    """tune.lambdas meta rows -> {(code, date, home, away): (h, d, a)} with the
    live calibration applied, exactly as the site would have quoted it."""
    import tune
    cal = None
    path = os.path.join(HERE, "calibration.json")
    if os.path.exists(path):
        try:
            cal = json.load(open(path))
        except Exception:
            cal = None
    out = {}
    for lh, la, y, code, d, h, a in rows:
        p = tune.outcome(lh, la, E.RHO)
        t = tune.curve_T(max(p), cal) if cal else E.TEMPERATURE
        if t != 1.0:
            q = [max(x, 1e-12) ** (1.0 / t) for x in p]
            s = sum(q)
            p = tuple(x / s for x in q)
        out[(code, d, h, a)] = p
    return out


def backtest(cache=None, log=None):
    """The report dict. Network-heavy: ~40 small files plus openfootball."""
    import tune
    data = tune.load(cache)
    report = {"generated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
              "source": "football-data.co.uk", "edge": EDGE, "pickMin": PICK_MIN,
              "seasons": {}}
    for split in ("fit", "check"):
        preds = model_probs(tune.lambdas(data, split, meta=True))
        season = None
        for code in DIVS.values():
            if code in E.LEAGUES:
                season = tune.splits(code)[split][0]
                break
        prices = []
        for div, code in DIVS.items():
            if code not in E.LEAGUES:
                continue
            s = tune.splits(code)[split][0]
            if "-" not in s:
                continue
            prices += parse(_get(HIST_URL.format(yy=_yy(s), div=div), log=log))
            time.sleep(1.0)          # one file a second; the site is free
        prices = [r for r in prices if r["result"] is not None]
        fixtures = [((c, d, h, a), c, d, h, a) for (c, d, h, a) in preds]
        joined = match(prices, fixtures)
        pairs = [(preds[k], r) for k, r in joined.items()]
        res = evaluate(pairs)
        res["season"] = season
        res["pricedMatches"] = len(prices)
        report["seasons"][split] = res

    fit, chk = report["seasons"].get("fit", {}), report["seasons"].get("check", {})

    def beats(s):
        return (s.get("clvBets", 0) >= MIN_BETS and s.get("clv", 0) > 0
                and s.get("pClvNotPositive", 1) <= MAX_P_WORSE)

    report["valueGate"] = bool(beats(fit) and beats(chk))
    if report["valueGate"]:
        report["verdict"] = ("The model's value picks beat the closing price on both "
                             "seasons. Value is flagged on the site.")
    elif fit.get("n") and fit.get("logLossModel", 9) > fit.get("logLossMarket", 0):
        report["verdict"] = ("The bookmakers price matches better than the model, and "
                             "its value picks have not beaten the closing price. No value "
                             "is flagged; the market's number is shown beside the model's.")
    else:
        report["verdict"] = ("Not enough evidence that the model's value picks beat the "
                             "closing price. No value is flagged.")
    return report


def load_report():
    try:
        return json.load(open(REPORT))
    except Exception:
        return None


def report_is_stale(rep):
    if not rep or "generated" not in rep:
        return True
    try:
        g = datetime.fromisoformat(rep["generated"])
    except ValueError:
        return True
    if g.tzinfo is None:
        g = g.replace(tzinfo=timezone.utc)
    # a failed run is retried the next day rather than on every build
    days = 1 if rep.get("failed") else REFRESH_DAYS
    return datetime.now(timezone.utc) - g > timedelta(days=days)


def refresh_report(cache=None, log=None):
    """Rerun the backtest if the report is missing or a week old. Never raises:
    a failed refresh keeps the last good report, and no report means no value
    flags, which is the safe way round."""
    rep = load_report()
    if not report_is_stale(rep):
        return rep
    try:
        new = backtest(cache, log=log)
        if new["seasons"].get("fit", {}).get("n"):
            os.makedirs(os.path.dirname(REPORT), exist_ok=True)
            json.dump(new, open(REPORT, "w"), indent=1)
            return new
        why = "no historical prices could be matched"
    except Exception as e:
        why = str(e)
    if log is not None:
        log.append(f"odds backtest did not complete: {why}")
    if rep and not rep.get("failed"):
        return rep                 # keep the last good report
    try:
        os.makedirs(os.path.dirname(REPORT), exist_ok=True)
        json.dump({"generated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                   "failed": True, "reason": why, "valueGate": False, "verdict": None},
                  open(REPORT, "w"), indent=1)
    except Exception:
        pass
    return None


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--live", action="store_true")
    a = ap.parse_args()
    if a.live:
        rows = fetch_live()
        print(f"{len(rows)} priced fixtures")
        for r in rows[:20]:
            print(r["code"], r["date"], r["home"], "v", r["away"], r["avg"], best(r))
    else:
        errs = []
        rep = backtest(log=errs)
        print(json.dumps(rep, indent=1))
        os.makedirs(os.path.dirname(REPORT), exist_ok=True)
        json.dump(rep, open(REPORT, "w"), indent=1)
        for e in errs[:10]:
            print("  ", e, file=sys.stderr)
