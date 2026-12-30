#!/usr/bin/env python3
"""
NFL, MLB, NBA and rugby: one pipeline, one model, tested before it is shown.

    python3 sports.py --history              walk ESPN results into history-sports/ (first run is long)
    python3 sports.py --tune                 fit and test the model per sport, write sports.json
    python3 sports.py --build                price the next few days, write sports-data.js, archive
    python3 sports.py --score                grade the archive, write sports-record.js
    python3 sports.py --daily                --history (top-up only), --build, --score: what CI runs

Separate from football and tennis, which never import it.

The model
---------
Elo, per sport, keyed by ESPN's team id, so there is no name matching to go
wrong. A home side gets HFA points (none at a neutral venue). The update is
scaled by margin of victory where that helps (FiveThirtyEight's form), and a
team returning from an off-season (no game for OFFSEASON_DAYS) is pulled
REGRESS of the way back to 1500, because rosters change.

Every constant is fitted per sport on the season before last (FIT window) and
judged on the most recent one (CHECK window), which it never saw, with the
same paired bootstrap and gates as tune.py. Before any of that, the model has
to beat simply backing the home side, or the sport is not published.

A sport only puts games on the Daily List if its backtest earns it: calls at
its list threshold must have landed 78%+ in both windows, with at least 30
check-window calls. Otherwise the tab shows the sport and the list says why it
is absent. Rugby club, international and Super Rugby teams rate in separate
pools because they almost never meet.

Standard library only.
"""
import argparse, concurrent.futures as cf, json, math, os, random, sys, time, urllib.request
from datetime import date, datetime, timedelta, timezone
from bands import band_rate
import learn
import agree as AG

HERE = os.path.dirname(os.path.abspath(__file__))
HIST_DIR = os.path.join(HERE, "history-sports")
PRED_DIR = os.path.join(HERE, "predictions-sports")
PARAMS = os.path.join(HERE, "sports.json")
DATA_JS = os.path.join(HERE, "sports-data.js")
RECORD = os.path.join(HERE, "sports-record.json")
RECORD_JS = os.path.join(HERE, "sports-record.js")
# 14 Nov 2026 (Douglas: "are we storing every result against our prediction
# so we can learn from it?"): every graded and void pick in full, as
# record-graded.json is for football. sports-record.json keeps 14 days of
# game rows for the page, so a pick older than that could not be looked at
# one by one (October's rugby, NFL and college football list picks). Merged,
# never trimmed: a row stays even if its history file later loses the game.
GRADED = os.path.join(HERE, "sports-graded.json")
GRADED_DROP = ("formH", "formA", "recordH", "recordA", "h2h", "eloH", "eloA", "gamesH", "gamesA", "hfa")

ESPN_HOSTS = ["https://site.api.espn.com", "https://site.web.api.espn.com"]
ESPN_HEADERS = {
    "User-Agent": ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                   "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"),
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "en-GB,en;q=0.9",
    "Referer": "https://www.espn.com/",
    "Origin": "https://www.espn.com",
}

HIST_START = date(2023, 7, 1)
FIT = (date(2024, 7, 1), date(2025, 7, 1))     # the season before last
# The most recent season, which the fit never saw. Capped (25 Oct 2026, bug
# 16) at the first archived sports prediction (predictions-sports/2026-09-27):
# left open-ended, the "never seen" window grew into the live record, and
# every game the site had already called would have been tuned and listed
# on. Rule 1 applies to every sport. sports.json is NOT refitted here: a
# --tune run that writes it is Douglas's by-hand step (rule 5).
ARCHIVE_START = date(2026, 9, 27)
CHECK = (date(2025, 7, 1), ARCHIVE_START)
OFFSEASON_DAYS = 90
MIN_GAMES = 8          # a team needs this many rated games before its number counts
WINDOW_DAYS = 7          # always reaches the coming weekend, when most rugby is played
RESCAN = 3

# Gates, as tune.py.
MIN_HOLDOUT, MAX_P_WORSE, MIN_GAIN = 250, 0.30, 0.0005
# The Daily List takes a sport's games from the lowest confidence at which its
# calls landed LIST_MIN_HIT or better in every test window holding at least
# LIST_MIN_N such calls (and at least one window must). Shared with football
# and tennis: every pick on the list landed four in five or better in testing
# (raised from three in four on 29 Sep 2026, Douglas's call).
LIST_THRESHOLDS = (0.55, 0.60, 0.65, 0.70, 0.75, 0.80, 0.85)
LIST_MIN_HIT, LIST_MIN_N = 0.80, 30
RESERVE_MIN = 0.62   # the list's reserve floor, Firm, as football and tennis
# A sport's bar never sits below its floor here, whatever the cumulative rule
# finds. College football (13 Oct 2026): 70%+ clears 80% cumulatively, but its
# own bands do not: 70-75% landed 71.3% (fit, n=101) and 78.0% (check, n=168),
# 75-80% landed 73.8% (n=84) and 76.9% (n=108); 80-85% landed 87.7% and
# 87.4%. Live List 7-11 Oct: 70-80% won 11 of 17, 80%+ 10 of 12.
# 26 Dec 2026, Douglas: "The daily list has to be near guaranteed winners from
# all sports fixtures", with no bookmaker input. The floor goes to the level
# whose calls landed about nine in ten on both replayed seasons, sport by
# sport (fit 2024-25 / check 2025-26): college basketball 85%+ 91% / 93%, NBA
# 85%+ 89% / 88%, NFL 85%+ 9 of 11 / 12 of 12, rugby 90%+ 92% / 94% (its 85%+
# 88% / 89%). claude/near-certain-2026-12-26.md.
# College football back on the list the same day at 90%+, on its new rating
# (POINTS, below): 90%+ landed 62 of 66 and 90 of 94 on the two replayed
# seasons and 56 of 60 on this one, never used to choose anything; at 85%+ this
# season it lands 119 of 135 (88%), short of the other sports.
LIST_FLOOR = {"cfb": 0.90, "nba": 0.85, "nfl": 0.85, "ncaab": 0.85, "rugby": 0.90}
# Sports kept off the Daily List on their live record (19 Oct 2026), as tennis
# was on 15 Oct: their picks from RESERVE_MIN go to the reserve instead.
# College football's List picks won 30 of 41 against 33.6 expected (27 Sep to
# 18 Oct), and 9 of 12 at the 80% bar since 13 Oct against a mean quote of
# 86.9%; in the Odds groups its legs landed 70.4% against 85.4% quoted.
# Probabilities are unchanged. Add a sport here to take it off.
# 26 Dec 2026: college football is back on, at 90% (LIST_FLOOR): the calls that
# took it off came from a rating it no longer uses.
LIST_OFF = set()


# A college pick away from home, or on a neutral court, is marked Away or
# Neutral on its row (15 Nov 2026, Douglas, after Saturday's reserve). The
# replay, 70%+ picks, Aug-Dec, fit and check seasons: college basketball home
# picks land 88.8% v 83.5% quoted (z +6.5), away 76.0% v 77.3%, neutral 74.9%
# v 78.3% (z -1.3); college football home 84.5% v 81.0%, away 79.9% v 78.0%.
# Live, 70%+: college basketball away 11 of 21 (52% v 79%), neutral 9 of 16;
# college football away 36 of 54 (67% v 78%, z -2.0), home 94 of 117. So an
# away or neutral college pick is one to weigh, not one to drop: probabilities
# are unchanged, nothing is hidden. The record tallies them by side
# (score(), "bySide"); the pre-registered line is below.
WARY_SPORTS = {"ncaab", "cfb"}
WARY_MIN = 0.70
# Tripwire (pre-registered): when a sport's away picks at WARY_MIN reach
# WARY_TRIP_N on the live record and sit WARY_TRIP_Z standard errors or more
# under quote, away picks of that sport leave the reserve (a release, a note).
WARY_TRIP_N, WARY_TRIP_Z = 100, -2.0
# 4 Dec 2026: neutral picks get the same tripwire, read forward only from the
# first UK day after college basketball's neutral-court fix went live (neutral0
# and the early neutral slope, 28 Nov 2026, claude/model-reevaluation-2026-11-28.md).
# Before it, neutral picks at 70%+ landed 55 of 88 v 69 quoted (z -3.7): the
# fault the fix was for, so not counted again. When a sport's neutral picks at
# WARY_MIN published from NEUTRAL_TRIP_FROM reach WARY_TRIP_N and sit
# WARY_TRIP_Z or more under quote, neutral picks of that sport leave the
# reserve (a release, a note). claude/reserve-other-sports-gap-2026-12-04.md
NEUTRAL_TRIP_FROM = "2026-11-29"


def wary(sport, pick_home, neutral):
    """The side mark for a college pick, or None."""
    if sport not in WARY_SPORTS:
        return None
    if neutral:
        return {"kind": "neutral", "label": "Neutral",
                "why": "A college pick on a neutral court: in testing these land under their quote "
                       "(college basketball 75% v 78%) while home picks land above it."}
    if not pick_home:
        return {"kind": "away", "label": "Away",
                "why": "A college pick away from home: in testing these land as quoted while home picks "
                       "land above it; on the live record they have landed under it."}
    return None


def _side_tally(xs):
    """Landed v quoted for a set of graded picks, or None when empty."""
    if not xs:
        return None
    n = len(xs); w = sum(bool(r["ok"]) for r in xs); q = sum(r["confidence"] for r in xs) / n
    z = (w - q * n) / math.sqrt(max(q * (1 - q) * n, 1e-9))
    return {"n": n, "landed": w, "quoted": round(q, 4), "rate": round(w / n, 4), "z": round(z, 2)}


def by_side(graded):
    """Landed v quoted by side for the WARY_SPORTS at WARY_MIN+, with the
    tripwire read. A tally of the record, never a fit."""
    out = {}
    for sport in sorted(WARY_SPORTS):
        rows = [r for r in graded if r["sport"] == sport and r["confidence"] >= WARY_MIN and r.get("ok") is not None]
        sides = {}
        for side in ("home", "away", "neutral"):
            xs = [r for r in rows if (("neutral" if r.get("neutral") else "home" if r["pick"] == r["home"] else "away") == side)]
            if not xs:
                sides[side] = None
                continue
            sides[side] = _side_tally(xs)
        a = sides.get("away")
        fix = [r for r in rows if r.get("neutral") and (r.get("published") or "") >= NEUTRAL_TRIP_FROM]
        nf = _side_tally(fix)
        out[sport] = {**sides, "tripwire": bool(a and a["n"] >= WARY_TRIP_N and a["z"] <= WARY_TRIP_Z),
                      "neutralSinceFix": nf,
                      "neutralTripwire": bool(nf and nf["n"] >= WARY_TRIP_N and nf["z"] <= WARY_TRIP_Z),
                      "rule": {"min": WARY_MIN, "n": WARY_TRIP_N, "z": WARY_TRIP_Z, "neutralFrom": NEUTRAL_TRIP_FROM}}
    return out


# The college basketball tier (23 Nov 2026, Douglas: "I like the idea of
# signaling bankers solid and caution and leave out"): a pick at TIER_MIN+
# read by venue and ESPN's spread for the pick. Graded college basketball,
# 1 to 23 Nov, 70%+: home picks the line favours by 12+ landed 95% v 90%
# quoted (101), home picks with no line 89% v 85% (439), a neutral court or
# a line of 6-12 67% v 81% (57, z -2.8), away or a line under 6 52% v 78%
# (69, z -5.1). Shown on the row, never hidden; the model's number and the
# Daily List are unchanged, as no bookmaker number reaches a model. Mirrored
# by collegeTier in index.html. claude/college-tiers-2026-11-23.md.
TIER_SPORTS = {"ncaab"}
TIER_MIN = 0.70
TIER_BANKER, TIER_CAUTION = 12.0, 6.0   # points the line favours the pick by
TIERS_COLLEGE = ("banker", "solid", "caution", "leave")


def college_tier(g):
    """banker / solid / caution / leave for a college basketball pick at
    TIER_MIN+, else None. A graded row's line is its last pre-start copy's,
    so no line there means ESPN never posted one (mostly small-conference
    mismatches)."""
    if not g or g.get("sport") not in TIER_SPORTS or not (g.get("confidence") or 0) >= TIER_MIN:
        return None
    home = g.get("pick") == g.get("home")
    spread = (g.get("line") or {}).get("spread")
    by = None if spread is None else (-spread if home else spread)
    if not home and not g.get("neutral"):
        return "leave"
    if by is not None and by < TIER_CAUTION:
        return "leave"
    if g.get("neutral") or (by is not None and by < TIER_BANKER):
        return "caution"
    # 30 Dec 2026: no Banker where the bookmakers sit 10+ points under the model (agree.py)
    return "solid" if by is None or g.get("doubt") else "banker"


def by_college_tier(graded):
    """Landed v quoted for each college tier. A tally of the record, never a fit."""
    out = {}
    for t in TIERS_COLLEGE:
        xs = [r for r in graded if r.get("ok") is not None and college_tier(r) == t]
        if not xs:
            out[t] = None
            continue
        n = len(xs); w = sum(bool(r["ok"]) for r in xs); q = sum(r["confidence"] for r in xs) / n
        z = (w - q * n) / math.sqrt(max(q * (1 - q) * n, 1e-9))
        out[t] = {"n": n, "landed": w, "quoted": round(q, 4), "rate": round(w / n, 4), "z": round(z, 2)}
    out["rule"] = {"min": TIER_MIN, "banker": TIER_BANKER, "caution": TIER_CAUTION}
    return out


def list_bar(sport, found):
    """The Daily List bar for a sport: the backtest's threshold, raised to the
    sport's floor. None stays None: a floor never earns a sport a place."""
    if found is None:
        return None
    return max(found, LIST_FLOOR.get(sport, 0.0))


def own_bands_clear(w, t):
    """True when every 5-point band from t up, read on its own (bands.band_rate,
    widened upward to LIST_MIN_N calls), landed LIST_MIN_HIT in this window.
    A band still under LIST_MIN_N calls after widening (the thin top) cannot
    veto."""
    for s in LIST_THRESHOLDS:
        if s < t - 1e-9:
            continue
        br = band_rate(s, w, LIST_MIN_N)
        if br and br["n"] >= LIST_MIN_N and br["hit"] < LIST_MIN_HIT:
            return False
    return True


def list_threshold(windows):
    """Lowest threshold at which calls landed LIST_MIN_HIT cumulatively AND in
    each 5-point band of their own (own-band admission, 20 Oct 2026): a
    cumulative 80% can hide 70-80% calls landing in the low 70s under a
    90%+ tail."""
    for t in LIST_THRESHOLDS:
        ok, big = True, 0
        for w in windows:
            b = next((x for x in w if abs(x["from"] - t) < 1e-9), None)
            if b is None:
                ok = False
                break
            if b["n"] >= LIST_MIN_N:
                big += 1
                ok = ok and b["hit"] >= LIST_MIN_HIT and own_bands_clear(w, t)
        if ok and big:
            return t
    return None


def stored_threshold(sp):
    """The bar from the bands saved in sports.json under the current rule, so
    a rule change reaches the board without rerunning --tune. Falls back to
    the saved listMin when the bands are missing."""
    if sp.get("bandsFit") and sp.get("bandsCheck"):
        return list_threshold([sp["bandsFit"], sp["bandsCheck"]])
    return sp.get("listMin")


DEFAULTS = {"k": 20, "hfa": 50, "regress": 0.33, "mov": 1}
GRID = {"k": (8, 12, 16, 20, 25, 32, 40), "hfa": (0, 25, 50, 75, 100),
        "regress": (0.0, 0.25, 0.5), "mov": (0, 1)}
# Baseball's fit sat on the grid's lowest K (8) on 12 Nov 2026, so its grid is
# widened downwards (claude/mlb-elo-k-2026-11-12.md). Other sports keep GRID.
GRID_SPORT = {"mlb": {"k": (3, 4, 5, 6, 8, 12, 16, 20), "hfa": (0, 15, 25, 50),
                      "regress": (0.0, 0.1, 0.25, 0.5), "mov": (0, 1)},
              # College basketball pinned at the settings the early-season K
              # was tested on (16 Nov 2026, EARLY_K). A free refit with it
              # chose k 25 and no summer regression and lost the season-phase
              # calibration (65%+ gap 0.022 -> 0.028): untested together, so
              # not shipped. Unpin only with a paired test of that set.
              # 30 Nov 2026: regress 0.35 with the pull towards the level of
              # last season's opponents (OPP_MIX), chosen on the fit season
              # with the early K kept (0.25 0.5462, 0.35 0.5461, 0.5 0.5465).
              "ncaab": {"k": (32,), "hfa": (100,), "regress": (0.35,), "mov": (1,)},
              # College football and rugby pinned at their live settings for
              # the 30 Nov 2026 additions (OPP_MIX, EARLY_K, HFA_POOL), each
              # tested on those settings alone. Unpin only with a paired test.
              "cfb": {"k": (32,), "hfa": (50,), "regress": (0.5,), "mov": (1,)},
              "rugby": {"k": (12,), "hfa": (100,), "regress": (0.0,), "mov": (1,)}}

# A feed: an ESPN scoreboard path, the months it plays in, which weekdays to
# walk for history (rugby is almost all Friday to Sunday; asking for every day
# of a club season across six competitions would be thousands of empty calls),
# and the season types to skip (1 is preseason in the US leagues, but rugby
# labels its whole season type 1).
ALL_DAYS = (0, 1, 2, 3, 4, 5, 6)
WEEKEND = (4, 5, 6)
SPORTS = {
    "nfl": {"name": "NFL", "feeds": [
        {"path": "football/nfl", "label": "NFL", "pool": "nfl", "months": (9, 10, 11, 12, 1, 2),
         "days": ALL_DAYS, "skip": (1, 4)}]},
    "mlb": {"name": "Baseball", "feeds": [
        {"path": "baseball/mlb", "label": "MLB", "pool": "mlb", "months": (3, 4, 5, 6, 7, 8, 9, 10, 11),
         "days": ALL_DAYS, "skip": (1,)}]},
    "nba": {"name": "Basketball", "feeds": [
        {"path": "basketball/nba", "label": "NBA", "pool": "nba", "months": (10, 11, 12, 1, 2, 3, 4, 5, 6),
         "days": ALL_DAYS, "skip": (1,)}]},
    "rugby": {"name": "Rugby", "feeds": [
        {"path": "rugby/267979", "label": "Premiership", "pool": "club", "months": (9, 10, 11, 12, 1, 2, 3, 4, 5, 6), "days": WEEKEND, "skip": ()},
        {"path": "rugby/270557", "label": "URC", "pool": "club", "months": (9, 10, 11, 12, 1, 2, 3, 4, 5, 6), "days": WEEKEND, "skip": ()},
        {"path": "rugby/270559", "label": "Top 14", "pool": "club", "months": (8, 9, 10, 11, 12, 1, 2, 3, 4, 5, 6), "days": WEEKEND, "skip": ()},
        {"path": "rugby/271937", "label": "Champions Cup", "pool": "club", "months": (12, 1, 4, 5), "days": WEEKEND, "skip": ()},
        {"path": "rugby/272073", "label": "Challenge Cup", "pool": "club", "months": (12, 1, 4, 5), "days": WEEKEND, "skip": ()},
        {"path": "rugby/180659", "label": "Six Nations", "pool": "intl", "months": (2, 3), "days": WEEKEND, "skip": ()},
        # Dead in 2026: last answered 4 Oct 2025 (30 games on file, 2023-25).
        # The 2026 southern-hemisphere tests came through rugby/289234
        # instead. Left in place: an empty weekend call costs nothing, and
        # it may answer again in 2027.
        {"path": "rugby/244293", "label": "Rugby Championship", "pool": "intl", "months": (7, 8, 9, 10), "days": WEEKEND, "skip": ()},
        {"path": "rugby/289234", "label": "Test match", "pool": "intl", "months": (6, 7, 8, 10, 11), "days": WEEKEND, "skip": ()},
        # RWC 2027 (Australia) runs 1 Oct to 13 Nov, so November is in; 2023
        # was Sep-Oct. Walked every day: pool matches fall midweek.
        {"path": "rugby/164205", "label": "World Cup", "pool": "intl", "months": (9, 10, 11), "days": ALL_DAYS, "skip": ()},
        {"path": "rugby/242041", "label": "Super Rugby", "pool": "sr", "months": (2, 3, 4, 5, 6), "days": WEEKEND, "skip": ()},
    ]},
    # Added 6 Oct 2026 from ESPN's free feeds. Each is tuned and gated like the
    # others: on the board once it beats backing the home side, on the Daily
    # List only once its backtest earns it.
    "nhl": {"name": "Ice hockey", "feeds": [
        {"path": "hockey/nhl", "label": "NHL", "pool": "nhl", "months": (10, 11, 12, 1, 2, 3, 4, 5, 6),
         "days": ALL_DAYS, "skip": (1,)}]},
    "cfb": {"name": "College football", "feeds": [
        {"path": "football/college-football", "label": "NCAA FBS", "pool": "cfb", "months": (8, 9, 10, 11, 12, 1),
         "days": ALL_DAYS, "skip": (1,)}]},
    "ncaab": {"name": "College basketball", "feeds": [
        # groups=50 is all of Division I; without it ESPN returns only a few featured games
        {"path": "basketball/mens-college-basketball", "label": "NCAA", "pool": "ncaab", "q": "&groups=50",
         "months": (11, 12, 1, 2, 3, 4), "days": ALL_DAYS, "skip": (1,)}]},
    # Their own sports, not feeds of the NBA and union rugby: those share one
    # set of fitted constants per sport, and adding games would move them.
    "wnba": {"name": "WNBA", "feeds": [
        {"path": "basketball/wnba", "label": "WNBA", "pool": "wnba", "months": (5, 6, 7, 8, 9, 10),
         "days": ALL_DAYS, "skip": (1,)}]},
    "nrl": {"name": "Rugby league", "feeds": [
        {"path": "rugby-league/3", "label": "NRL", "pool": "nrl", "months": (3, 4, 5, 6, 7, 8, 9, 10),
         "days": ALL_DAYS, "skip": ()}]},
}

TIERS = [(0.70, "Strong"), (0.62, "Firm"), (0.55, "Lean"), (0.0, "No read")]


def tier_of(p):
    for m, name in TIERS:
        if p >= m:
            return name


# ---------------------------------------------------------------------------
# fetch
# ---------------------------------------------------------------------------

def _day(path, d, errs, q="", pause=1.0):
    """One feed, one date. Each host is tried in turn; when every host fails on
    something transient (timeout, reset, 5xx, 429) the round is repeated once
    after a pause, so one blip no longer drops a day of games. A 4xx such as
    404 is an answer and is not retried. None means the day could not be read
    (the callers keep what they had), never an empty day."""
    for rnd in range(2):
        transient = False
        for host in ESPN_HOSTS:
            url = f"{host}/apis/site/v2/sports/{path}/scoreboard?dates={d:%Y%m%d}&limit=400{q}"
            try:
                req = urllib.request.Request(url, headers=ESPN_HEADERS)
                return json.loads(urllib.request.urlopen(req, timeout=25).read()).get("events") or []
            except urllib.error.HTTPError as e:
                errs.append(f"{path} {d}: {type(e).__name__} {e}")
                if e.code >= 500 or e.code == 429:
                    transient = True
            except Exception as e:
                errs.append(f"{path} {d}: {type(e).__name__} {e}")
                transient = True
        if not transient:
            break
        if not rnd:
            time.sleep(pause)
    return None


# A completed flag does not mean the game was played to a result: these carry a
# partial or placeholder score and must never be graded or fed to the Elo.
NOT_PLAYED = ("STATUS_CANCELED", "STATUS_POSTPONED", "STATUS_ABANDONED",
              "STATUS_SUSPENDED", "STATUS_FORFEIT")


def _periods(side):
    """A competitor's points by period (quarter, half, inning, set) from ESPN's
    linescores, or None. 16 Nov 2026: kept so half and quarter bets can be
    settled later (claude/data-capture-2026-11-16.md)."""
    out = []
    for p in side.get("linescores") or []:
        v = p.get("value", p.get("displayValue")) if isinstance(p, dict) else p
        try:
            out.append(int(float(v)))
        except (TypeError, ValueError):
            return None
    return out or None


def _num(v):
    try:
        return float(str(v).replace("+", "")) if v not in (None, "") else None
    except (TypeError, ValueError):
        return None


def line_of(comp):
    """The bookmaker's line ESPN shows on an event (its partner book, often
    DraftKings), or None: the home spread (negative when home is favoured),
    the total and both money lines, closing when shown, else opening. Free
    with the scoreboard call already made. 16 Nov 2026."""
    o = (comp.get("odds") or [None])[0]
    if not isinstance(o, dict):
        return None
    ps, ml, tot = o.get("pointSpread") or {}, o.get("moneyline") or {}, o.get("total") or {}
    pick = lambda blk: (blk.get("close") or blk.get("open") or {}) if isinstance(blk, dict) else {}
    spread = _num(pick(ps.get("home")).get("line")) if ps.get("home") else None
    if spread is None:
        spread = _num(o.get("spread"))
        # ESPN's bare "spread" is signed for the favourite in "details" ("CLE -9.5")
        det = str(o.get("details") or "")
        if spread is not None and det and o.get("homeTeamOdds", {}).get("favorite") is False:
            spread = abs(spread)
        elif spread is not None and det and o.get("homeTeamOdds", {}).get("favorite") is True:
            spread = -abs(spread)
    total = _num(pick(tot.get("over")).get("line", "").lstrip("ou")) if tot.get("over") else None
    if total is None:
        total = _num(o.get("overUnder"))
    out = {"spread": spread, "total": total,
           "mlH": _num(pick(ml.get("home")).get("odds")) if ml.get("home") else _num((o.get("homeTeamOdds") or {}).get("moneyLine")),
           "mlA": _num(pick(ml.get("away")).get("odds")) if ml.get("away") else _num((o.get("awayTeamOdds") or {}).get("moneyLine")),
           "by": (o.get("provider") or {}).get("name")}
    out = {k: v for k, v in out.items() if v is not None}
    return out if set(out) - {"by"} else None


def _game(ev, feed):
    """One ESPN event -> a game dict, or None for anything unusable."""
    if (ev.get("season") or {}).get("type") in feed["skip"]:
        return None
    comp = (ev.get("competitions") or [{}])[0]
    sides = comp.get("competitors") or []
    home = next((c for c in sides if c.get("homeAway") == "home"), None)
    away = next((c for c in sides if c.get("homeAway") == "away"), None)
    if not home or not away:
        return None
    ht, at = home.get("team") or {}, away.get("team") or {}
    if not ht.get("id") or not at.get("id"):
        return None
    st = (comp.get("status") or {}).get("type") or {}
    final = bool(st.get("completed")) and st.get("name") not in NOT_PLAYED
    hs = as_ = None
    if final:
        try:
            hs, as_ = int(float(home.get("score"))), int(float(away.get("score")))
        except (TypeError, ValueError):
            final = False
    g = {"id": ev.get("id"), "when": comp.get("date") or ev.get("date"),
         "feed": feed["path"], "label": feed["label"], "pool": feed["pool"],
         "h": ht["id"], "hn": ht.get("displayName") or ht.get("name"),
         "a": at["id"], "an": at.get("displayName") or at.get("name"),
         "neutral": bool(comp.get("neutralSite")), "state": st.get("state"),
         "final": final, "hs": hs, "as": as_}
    # 16 Nov 2026: points by period for a final game (hp / ap), the line ESPN
    # shows (line). Extra keys: nothing that reads a game needs them.
    if final:
        hp, ap = _periods(home), _periods(away)
        if hp and ap and len(hp) == len(ap):
            g["hp"], g["ap"] = hp, ap
    ln = line_of(comp)
    if ln:
        g["line"] = ln
    return g


def _hist_path(feed):
    return os.path.join(HIST_DIR, feed["path"].replace("/", "_") + ".json")


def load_history(feed):
    try:
        doc = json.load(open(_hist_path(feed)))
    except Exception:
        return {}, None
    return {g["id"]: g for g in doc["games"]}, (date.fromisoformat(doc["through"]) if doc.get("through") else None)


def walk_history(feed, until=None, sleep=0.08, log=None):
    """Completed games from HIST_START (or the last walk, less RESCAN days)."""
    games, through = load_history(feed)
    # 10 Nov 2026: up to today, not yesterday. ESPN files a game under its US
    # Eastern day, so a late tip-off (00:00 ET and after, 05:00 UTC in winter)
    # sits on the day the UK build calls today and was not walked until the
    # next day: on 10 Nov two picks read "Result due" all day after finishing
    # overnight. Only final games are kept, the next walk rescans RESCAN days,
    # and a game is voided only NOT_PLAYED_DAYS after its start, so walking a
    # day still in progress records nothing wrong.
    until = until or date.today()
    d = max(HIST_START, through - timedelta(days=RESCAN)) if through else HIST_START
    asked = 0
    while d <= until:
        if d.month in feed["months"] and d.weekday() in feed["days"]:
            errs = []
            evs = _day(feed["path"], d, errs, feed.get("q", ""))
            asked += 1
            if evs is None:
                if log is not None:
                    log.append(errs[0])
            else:
                for ev in evs:
                    g = _game(ev, feed)
                    if g and g["final"]:
                        games[g["id"]] = g
            time.sleep(sleep)
        d += timedelta(days=1)
    os.makedirs(HIST_DIR, exist_ok=True)
    tmp = _hist_path(feed) + ".tmp"
    json.dump({"through": until.isoformat(),
               "games": sorted(games.values(), key=lambda g: g["when"])},
              open(tmp, "w"), separators=(",", ":"))
    os.replace(tmp, _hist_path(feed))
    return len(games), asked


def all_feeds():
    for sport, cfg in SPORTS.items():
        for f in cfg["feeds"]:
            yield sport, f


def _same_game(g):
    # ESPN sometimes carries one match under two event ids (Racing 92 v
    # Perpignan, 3 Oct 2026). Counted twice it would move both ratings twice.
    # Keyed to the minute, not the day: a baseball doubleheader is the same
    # two teams twice on one date, at different times, and both games count.
    return (g["pool"], g["h"], g["a"], g["when"][:16])


def history_for(sport):
    games = {}
    for f in SPORTS[sport]["feeds"]:
        for g in load_history(f)[0].values():
            games.setdefault(_same_game(g), g)
    return sorted(games.values(), key=lambda g: g["when"])


# ---------------------------------------------------------------------------
# model
# ---------------------------------------------------------------------------

def p_home(eh, ea, hfa, neutral):
    return 1.0 / (1.0 + 10 ** (-((eh - ea) + (0 if neutral else hfa)) / 400.0))


# A faster K early in the season (16 Nov 2026, after UMBC v Iona: UMBC rated
# 81% on last season's team with no starter back). A team's first earlyN games
# after a summer break move its rating earlyK times as far. College basketball,
# replay fit 2024-25, check 2025-26 (5,814 games), each variant with its own
# phase calibration: x1.5 for 6 games -0.0024 log loss, p(worse) 0.00, 65%+ gap
# 0.022 -> 0.020; a heavier summer regression (0.35, 0.5) was worse. Merged into
# the sport's params by tune_sport, so sports.json carries it.
# tools/ncaab_carry_eval.py, claude/ncaab-early-k-2026-11-16.md.
# 30 Nov 2026 (Douglas: "any other suggested improvements to the model"), each
# chosen on the fit season with the sport's other additions in place:
# college football x1.5 for 4 games (alone: check 2025-26 -0.0074 log loss,
# p(worse) 0.00 on 1,032 games) and rugby x2 for 6 games (alone: check -0.0033,
# p(worse) 0.16 on 731). The NBA and NFL were tested and gain nothing.
# claude/model-improvements-2026-11-30.md.
EARLY_K = {"ncaab": {"earlyK": 1.5, "earlyN": 6},
           "cfb": {"earlyK": 1.5, "earlyN": 4},
           "rugby": {"earlyK": 2.0, "earlyN": 6}}

# The summer pull goes towards a team's own level, not towards 1500 (30 Nov
# 2026). `regress` used to pull every team the same way towards the average
# side, which squeezes a strong conference and a weak one together every
# autumn: the favourite in an early cross-conference game was under-rated (the
# +0.31 early-season home term in college basketball's curve is the patch for
# it). With `oppMix` the target is 1500 + oppMix x (the mean rating of the
# sides the team played last season - 1500): its conference's level, near
# enough, with no conference table needed. 1.0 is the whole way. A team with
# fewer than OPP_MIN_GAMES games last season is pulled towards 1500 as before.
# Chosen on the fit season from mix (0.5, 1.0) x regress (0.25, 0.35, 0.5),
# the curve refitted for each (rule 4); against live on games never fitted on:
# college basketball (1.0, regress 0.35) check 2025-26 0.5463 -> 0.5433
# (p(worse) 0.00, 5,814 games), this season 0.4920 -> 0.4830 (0.00, 1,339);
# college football (1.0, regress 0.5, with its early K) check 0.5396 -> 0.5253
# (0.00, 1,032 games; picked the winner 72.8% -> 73.6%), this season 0.5697 ->
# 0.5629 (0.07, 778). The NBA gains nothing (no conferences of unequal
# strength): left out. tools/elo_extras_eval.py,
# claude/model-improvements-2026-11-30.md.
OPP_MIX = {"ncaab": 1.0, "cfb": 1.0}
OPP_MIN_GAMES = 5

# Home advantage by pool (30 Nov 2026). Rugby's three pools never meet and do
# not share a home advantage: club sides win 71% at home, internationals 57%.
# One number (100, on the old grid's top edge) under-rated every club home
# side: on the check season 80%+ picks landed 90.7% v 86.2% quoted. A pool
# takes its own number only with HFA_POOL_MIN_N decided games in the fit
# season to choose it on (club 517; internationals 67 and Super Rugby 82 keep
# the sport's 100). Club at 150, with the early K: check 2025-26 0.5609 ->
# 0.5487 (p(worse) 0.01, 731 games; picked the winner 71.8% -> 74.0%), this
# season 0.5582 -> 0.5394 (140 games; 68.6% -> 70.7%). The fit season's best
# was 175 by 0.0019 (0.5412 v 0.5431, noise on 666 games); 150 is the smaller
# step, taken because 175 over-quoted the top on later games (check 80%+
# 84.1% v 87.7%, this season's 65%+ five points over) and 150 does not
# (85.6% v 87.2%; one point). Rule 9: under-quote before over-quote.
HFA_POOL = {"rugby": {"club": 150}}
HFA_POOL_MIN_N = 250


# An attack and a defence rating in points beside the Elo (26 Dec 2026, Douglas:
# "work within the variables of each sport to determine an accurate rating").
# The Elo knows who won and by how much; this knows how a side scores and what
# it concedes, each against what the opponent's own numbers said to expect.
# `lr` is how far one game moves it, `regress` the summer pull, `sd` the
# sport's typical winning margin (an error past 2 x sd counts as 2 x sd) and
# `elo` and `w` the weights of the Elo's log-odds and of the expected margin (in
# sds). The two overlap, so the Elo's share comes down: added on top at full
# weight, college football's 80%+ picks landed well under their quote.
# Chosen on 2024-25, then judged on games never fitted on, the curve refitted:
# college football check 2025-26 0.5253 -> 0.5175 log loss (p(worse) 0.00,
# 1,032 games), this season to 25 Dec 0.5631 -> 0.5549 (0.00, 810), 80%+ picks
# on or above their quote in both. Failed and left out: the NBA (check -0.0007,
# p(worse) 0.39; this season +0.0041), rugby (check -0.0043, this season
# +0.0030), the NFL and college basketball (under the gate). Rest days,
# back-to-backs and last-five form failed in all five sports.
# tools/points_rating_eval.py, claude/near-certain-2026-12-26.md.
POINTS = {"cfb": {"lr": 0.15, "regress": 0.15, "sd": 23.7, "elo": 0.72, "w": 0.69}}
POINTS_DRIFT = 0.01    # how fast the pool's scoring level and home edge follow the games


def sport_extras(sport):
    """The per-sport additions to the Elo parameters, as sports.json carries
    them: the early K, the summer pull's target and a home advantage by pool."""
    out = dict(EARLY_K.get(sport, {}))
    if sport in OPP_MIX:
        out["oppMix"] = OPP_MIX[sport]
    if sport in HFA_POOL:
        out["hfaPool"] = dict(HFA_POOL[sport])
    if sport in POINTS:
        out["points"] = dict(POINTS[sport])
    return out


class Points:
    """Attack and defence in points, walked one game at a time (POINTS)."""

    def __init__(self, p):
        self.p = p
        self.t = {}       # (pool, team id) -> [attack, defence, last date]
        self.level = {}   # pool -> [points a side a game, home edge]

    def get(self, pool, team, when):
        e = self.t.setdefault((pool, team), [0.0, 0.0, when])
        if (datetime.fromisoformat(when[:10]) - datetime.fromisoformat(e[2][:10])).days > OFFSEASON_DAYS:
            e[0] *= 1 - self.p["regress"]
            e[1] *= 1 - self.p["regress"]
            e[2] = when     # once per break, as Elo.get
        return e

    def expect(self, g):
        """(home points, away points) the ratings expect. Defence is points
        conceded above the level, so it adds to the other side's score."""
        h, a = self.get(g["pool"], g["h"], g["when"]), self.get(g["pool"], g["a"], g["when"])
        mu, edge = self.level.get(g["pool"], (0.0, 0.0))
        half = 0.0 if g["neutral"] else edge / 2
        return mu + half + h[0] + a[1], mu - half + a[0] + h[1]

    def shift(self, g):
        """What the expected margin adds to the Elo's log-odds of a home win."""
        eh, ea = self.expect(g)
        return self.p["w"] * (eh - ea) / self.p["sd"]

    def update(self, g):
        lv = self.level.setdefault(g["pool"], [(g["hs"] + g["as"]) / 2, 0.0])
        eh, ea = self.expect(g)
        cap, lr = 2 * self.p["sd"], self.p["lr"]
        xh = max(-cap, min(cap, g["hs"] - eh))
        xa = max(-cap, min(cap, g["as"] - ea))
        h, a = self.t[(g["pool"], g["h"])], self.t[(g["pool"], g["a"])]
        h[0] += lr * xh
        a[1] += lr * xh
        a[0] += lr * xa
        h[1] += lr * xa
        h[2] = a[2] = g["when"]
        lv[0] += POINTS_DRIFT * ((g["hs"] + g["as"]) / 2 - lv[0])
        if not g["neutral"]:
            lv[1] += POINTS_DRIFT * ((g["hs"] - g["as"]) - (eh - ea))


def hfa_of(p, pool):
    """The home advantage for a pool: its own when the parameters carry one."""
    return (p.get("hfaPool") or {}).get(pool, p["hfa"])


class Elo:
    def __init__(self, p):
        self.p = p
        self.r = {}       # (pool, team id) -> [elo, last date, games]
        self.season = {}  # (pool, team id) -> games since the last summer break
        self.opp = {}     # (pool, team id) -> [sum of opponents' ratings, games] since the break (oppMix)
        self.points = Points(p["points"]) if p.get("points") else None

    def get(self, pool, team, when):
        k = (pool, team)
        e = self.r.get(k)
        if e is None:
            e = self.r[k] = [1500.0, when, 0]
            self.season[k] = 0
        elif (datetime.fromisoformat(when[:10]) - datetime.fromisoformat(e[1][:10])).days > OFFSEASON_DAYS:
            mix, (s, n) = self.p.get("oppMix"), self.opp.get(k, (0.0, 0))
            if mix and n >= OPP_MIN_GAMES:
                # towards the level of the sides it played last season (OPP_MIX)
                target = 1500.0 + mix * (s / n - 1500.0)
                e[0] = e[0] + self.p["regress"] * (target - e[0])
            else:
                e[0] = 1500 + (e[0] - 1500) * (1 - self.p["regress"])
            e[1] = when   # regress once per break: predict() is called again for later games
            self.season[k] = 0
            self.opp[k] = [0.0, 0]
        return e

    def elo_only(self, g):
        eh = self.get(g["pool"], g["h"], g["when"])
        ea = self.get(g["pool"], g["a"], g["when"])
        return p_home(eh[0], ea[0], hfa_of(self.p, g["pool"]), g["neutral"]), eh, ea

    def predict(self, g):
        """(chance of a home win, home entry, away entry): the Elo's number,
        moved by the points rating where the sport carries one."""
        ph, eh, ea = self.elo_only(g)
        if self.points:
            z = self.points.p["elo"] * _logit(ph) + self.points.shift(g)
            ph = 1 / (1 + math.exp(-max(min(z, 30), -30)))
        return ph, eh, ea

    def update(self, g):
        said = self.predict(g)[0]
        ph, eh, ea = self.elo_only(g)     # the Elo learns from its own number
        if self.p.get("oppMix"):
            # each side's rating before the game, for the other's summer target
            for t, r in (((g["pool"], g["h"]), ea[0]), ((g["pool"], g["a"]), eh[0])):
                o = self.opp.setdefault(t, [0.0, 0])
                o[0] += r
                o[1] += 1
        s = 1.0 if g["hs"] > g["as"] else (0.0 if g["hs"] < g["as"] else 0.5)
        m = 1.0
        if self.p["mov"] and g["hs"] != g["as"]:
            margin = abs(g["hs"] - g["as"])
            diff = (eh[0] - ea[0]) if s == 1.0 else (ea[0] - eh[0])
            m = math.log(margin + 1) * 2.2 / (max(diff, -400) * 0.001 + 2.2)
        early = 1.0
        if self.p.get("earlyN") and min(self.season.get((g["pool"], g["h"]), 0),
                                       self.season.get((g["pool"], g["a"]), 0)) < self.p["earlyN"]:
            early = self.p.get("earlyK", 1.0)
        delta = self.p["k"] * early * m * (s - ph)
        eh[0] += delta
        ea[0] -= delta
        for e in (eh, ea):
            e[1] = g["when"]
            e[2] += 1
        for t in ((g["pool"], g["h"]), (g["pool"], g["a"])):
            self.season[t] = self.season.get(t, 0) + 1
        if self.points:
            self.points.update(g)
        return said


def replay(games, p):
    """Walk every game in order. Returns (elo, [(game, p_home, warm)])."""
    elo = Elo(p)
    out = []
    for g in games:
        eh = elo.r.get((g["pool"], g["h"]))
        ea = elo.r.get((g["pool"], g["a"]))
        warm = bool(eh and ea and eh[2] >= MIN_GAMES and ea[2] >= MIN_GAMES)
        ph = elo.update(g)
        out.append((g, ph, warm))
    return elo, out


def in_window(g, win):
    d = date.fromisoformat(g["when"][:10])
    return win[0] <= d and (win[1] is None or d < win[1])


def _logit(p):
    p = min(max(p, 1e-6), 1 - 1e-6)
    return math.log(p / (1 - p))


# Sports whose calls land differently early in the season (5 Nov 2026). College
# basketball, both seasons on file: November-December calls at 70%+ landed
# 84.5% / 88.5% against 81.4% / 83.2% quoted (early non-conference games are
# mismatches the ratings under-price), January-April 82.0% / 78.0% against
# 82.1% / 82.2%. Such a sport carries a second curve for those months.
# See claude/ncaab-season-phase-2026-11-05.md.
PHASE_MONTHS = {"ncaab": (11, 12)}

# A neutral court takes the curve without its intercept (27 Nov 2026). The
# curve's "a" is a home-side term: the early-season one is +0.31 in log-odds
# for college basketball, and it was handed to whichever side ESPN lists first
# on a neutral court. A sport here fits its curve on venue games only and
# applies "b" alone at a neutral site (the cal carries "neutral0"). Evidence,
# the live early-K replay, curve fitted on 2024-25: check 2025-26 +0.0009 log
# loss, p(worse) 0.03 on 5,814 games, 65%+ gap 0.020 unchanged; the 2026-27
# games to 27 Nov +0.0024, p(worse) 0.11 on 1,175. Live neutral picks at 70%+
# had landed 48 of 76 v 79% quoted. Inert until a --tune run wrote the flag
# into sports.json (rule 5): live since 28 Nov 2026, the refit run at Douglas's
# request for a re-evaluation of every sport's confidence (by then the listed
# first side at a neutral court had landed 64 of 120 at 60%+ v 72.8% quoted,
# z -4.9, the listed second side 35 of 51 v 69.4%). tools/ncaab_neutral_eval.py,
# claude/ncaab-neutral-intercept-2026-11-27.md,
# claude/model-reevaluation-2026-11-28.md.
NEUTRAL0 = {"ncaab"}

# A flatter slope at a neutral court in the early months (28 Nov 2026, the
# owner's call, not a gate pass). November and December neutral-court games
# are tournament games between sides from different conferences the ratings
# have never seen meet, and the ratings' gap is worth less there. A sport here
# also fits one slope, no intercept, on its early-season neutral games in the
# fit window (the phase curve's "early" carries it as "nb") and a neutral game
# in those months takes that slope in place of "b". College basketball, fitted
# on 2024-25's 376 such games: 0.71 against 1.01 (standard error 0.135).
# Against the neutral0 curve: check 2025-26 +0.0003 log loss over all 5,814
# games, under rule 3's 0.0005 bar, which is why a session rejected it that
# morning (claude/ncaab-neutral-slope-2026-11-28.md). On the games it touches:
# check 349 games 0.6374 -> 0.6328 (p(worse) 0.26), this season 252 games
# 0.6909 -> 0.6744 (0.01), both 601 games 0.6598 -> 0.6503 (0.02); 60-80%
# neutral picks 58.7% landed v 68.5% quoted -> 64.0% v 67.2%. Douglas, shown
# that: "Yes and push". It only ever lowers a quote. Review after next
# November's games (tools/ncaab_neutral_slope_eval.py); an empty set here and
# a --tune run takes it off. claude/model-reevaluation-2026-11-28.md.
NEUTRAL_EARLY_B = {"ncaab"}
NEUTRAL_B_MIN_N = 200   # fewer early neutral games in the fit window: no slope


def calibrate(p, cal, when=None, neutral=False):
    """Raw Elo probability -> calibrated. cal = {"a", "b"}: logistic in the
    log-odds, two parameters, as football's temperature line. None = as is.
    A cal with "early" and "months" uses that curve for games in those months
    (needs `when`, an ISO date string). A cal with "neutral0" drops the
    intercept for a game at a neutral site, and there the early curve's "nb",
    when it has one, is the slope in place of "b"."""
    if not cal:
        return p
    drop = bool(neutral and cal.get("neutral0"))
    if when and cal.get("early") and int(when[5:7]) in cal.get("months", ()):
        cal = cal["early"]
    b = cal["nb"] if drop and cal.get("nb") is not None else cal["b"]
    z = (0.0 if drop else cal["a"]) + b * _logit(p)
    return 1 / (1 + math.exp(-max(min(z, 30), -30)))


def fit_calibration(preds, win):
    """Newton's method for (a, b) on home-win, warm decided games in a window."""
    xs = [(_logit(ph), 1 if g["hs"] > g["as"] else 0) for g, ph, warm in preds
          if warm and in_window(g, win) and g["hs"] != g["as"]]
    a, b = 0.0, 1.0
    for _ in range(30):
        ga = gb = haa = hab = hbb = 0.0
        for x, y in xs:
            p = 1 / (1 + math.exp(-max(min(a + b * x, 30), -30)))
            e, v = p - y, p * (1 - p)
            ga += e; gb += e * x
            haa += v; hab += v * x; hbb += v * x * x
        det = haa * hbb - hab * hab
        if not det:
            break
        da, db = (hbb * ga - hab * gb) / det, (haa * gb - hab * ga) / det
        a, b = a - da, b - db
        if abs(da) + abs(db) < 1e-9:
            break
    return {"a": round(a, 4), "b": round(b, 4)}


def fit_slope(preds, win):
    """One slope, no intercept, on home-win for warm decided games in a
    window: (slope, games). Newton's method, as fit_calibration."""
    xs = [(_logit(ph), 1 if g["hs"] > g["as"] else 0) for g, ph, warm in preds
          if warm and in_window(g, win) and g["hs"] != g["as"]]
    b = 1.0
    for _ in range(50):
        gb = hbb = 0.0
        for x, y in xs:
            p = 1 / (1 + math.exp(-max(min(b * x, 30), -30)))
            gb += (p - y) * x
            hbb += p * (1 - p) * x * x
        if not hbb:
            break
        db = gb / hbb
        b -= db
        if abs(db) < 1e-9:
            break
    return round(b, 4), len(xs)


def fit_phase_calibration(preds, win, months, neutral0=False, neutral_b=False):
    """The late-season curve as the base ("a", "b") and the early one under
    "early", each fitted on the window only. neutral0: fitted on games at a
    venue only, and the cal says so (`calibrate` then drops "a" at a neutral
    site). neutral_b (with neutral0): the early curve also carries "nb", one
    slope fitted on the window's early-season neutral games, when there are
    NEUTRAL_B_MIN_N of them."""
    neutral_early = [x for x in preds if x[0].get("neutral") and int(x[0]["when"][5:7]) in months]
    if neutral0:
        preds = [x for x in preds if not x[0].get("neutral")]
    early = [x for x in preds if int(x[0]["when"][5:7]) in months]
    late = [x for x in preds if int(x[0]["when"][5:7]) not in months]
    out = {**fit_calibration(late, win), "early": fit_calibration(early, win),
           "months": list(months)}
    if neutral0:
        out["neutral0"] = True
        if neutral_b:
            nb, n = fit_slope(neutral_early, win)
            if n >= NEUTRAL_B_MIN_N:
                out["early"]["nb"] = nb
    return out


def losses(preds, win, cal=None):
    """Per-game binary log loss on home-win, and pick hits, for warm games
    in a window. Draws are excluded from the loss and count as misses."""
    ll, rows = [], []
    for g, ph, warm in preds:
        if not warm or not in_window(g, win):
            continue
        ph = calibrate(ph, cal, g["when"], g.get("neutral"))
        y = 1 if g["hs"] > g["as"] else (0 if g["hs"] < g["as"] else None)
        conf = max(ph, 1 - ph)
        pick_home = ph >= 0.5
        hit = y is not None and (y == 1) == pick_home
        rows.append((conf, hit, g))
        if y is not None:
            ll.append(-math.log(max(ph if y else 1 - ph, 1e-12)))
    return ll, rows


def paired(a, b, reps=1500, seed=17):
    rng = random.Random(seed)
    diff = [x - y for x, y in zip(a, b)]
    n = len(diff)
    means = [sum(diff[rng.randrange(n)] for _ in range(n)) / n for _ in range(reps)]
    mu = sum(diff) / n
    sd = math.sqrt(sum((m - mu) ** 2 for m in means) / len(means))
    return mu, sd, sum(1 for m in means if m > 0) / len(means)


def bands(rows):
    out = []
    for t in (0.55, 0.60, 0.65, 0.70, 0.75, 0.80, 0.85):
        g = [r for r in rows if r[0] >= t]
        if g:
            out.append({"from": t, "n": len(g), "hit": round(sum(r[1] for r in g) / len(g), 4),
                        "quoted": round(sum(r[0] for r in g) / len(g), 4)})
    return out


def tune_sport(sport, verbose=True, fit=None, check=None):
    """Fit and test one sport. `fit` and `check` are the two windows (the
    fixed FIT and CHECK when not given: the by-hand --tune; the weekly refit
    passes the last completed season and the one being played)."""
    fit_w, check_w = fit or FIT, check or CHECK
    games = [g for g in history_for(sport) if g["final"]]
    if not games:
        return None
    say = print if verbose else (lambda *a, **k: None)
    say(f"\n{SPORTS[sport]['name']}: {len(games)} games on file")

    def score(p, win):
        return losses(replay(games, p)[1], win)

    best = None
    grid = {**GRID, **GRID_SPORT.get(sport, {})}
    for k in grid["k"]:
        for hfa in grid["hfa"]:
            for reg in grid["regress"]:
                for mov in grid["mov"]:
                    p = {"k": k, "hfa": hfa, "regress": reg, "mov": mov, **sport_extras(sport)}
                    ll, _ = score(p, fit_w)
                    if ll and (best is None or sum(ll) / len(ll) < best[0]):
                        best = (sum(ll) / len(ll), p)
    fitted = best[1]
    ll_fit_c, rows_fit = score(fitted, fit_w)
    ll_new, rows_chk = score(fitted, check_w)
    defaults = {**DEFAULTS, **sport_extras(sport)}
    ll_def, _ = score(defaults, check_w)
    n = len(ll_new)

    # 1. does the model beat backing the home side at the fit window's home rate?
    fit_y = [1 if g["hs"] > g["as"] else 0 for (_, _, g) in rows_fit if g["hs"] != g["as"]]
    hr = sum(fit_y) / max(len(fit_y), 1)
    chk_y = [1 if g["hs"] > g["as"] else 0 for (_, _, g) in rows_chk if g["hs"] != g["as"]]
    base = [-math.log(hr if y else 1 - hr) for y in chk_y]
    m_b, sd_b, pw_b = paired(ll_new, base) if n else (0, 0, 1)
    beats_home = n >= MIN_HOLDOUT and pw_b <= MAX_P_WORSE and -m_b >= MIN_GAIN

    # 2. is the fitted set worth shipping over the defaults?
    m_d, sd_d, pw_d = paired(ll_new, ll_def) if n else (0, 0, 1)
    use_fitted = n >= MIN_HOLDOUT and pw_d <= MAX_P_WORSE and -m_d >= MIN_GAIN
    params = fitted if use_fitted else defaults
    if not use_fitted:
        _, rows_fit = score(params, fit_w)
        ll_new, rows_chk = score(params, check_w)

    # 3. calibration: does a two-parameter curve, fitted on the fit window,
    # make the quoted numbers truer on the check window? Same gates.
    preds = replay(games, params)[1]
    cal = fit_calibration(preds, fit_w)
    ll_cal, rows_chk_cal = losses(preds, check_w, cal)
    m_c, sd_c, pw_c = paired(ll_cal, ll_new) if n else (0, 0, 1)

    # Honesty guard: a better log loss overall is not enough if the strongest
    # calls end up quoted above what they land (rugby, Sep 2026: 85% quoted,
    # 81% landed). The quoted-minus-landed gap at 65%+ may not widen by more
    # than a point.
    def top_gap(rows):
        g = [r for r in rows if r[0] >= 0.65]
        return abs(sum(r[0] for r in g) / len(g) - sum(r[1] for r in g) / len(g)) if g else 0.0
    if sport in PHASE_MONTHS:
        # season-phase curve instead of the single one, same gates
        cal = fit_phase_calibration(preds, fit_w, PHASE_MONTHS[sport], neutral0=sport in NEUTRAL0,
                                    neutral_b=sport in NEUTRAL_EARLY_B)
        ll_cal, rows_chk_cal = losses(preds, check_w, cal)
        m_c, sd_c, pw_c = paired(ll_cal, ll_new) if n else (0, 0, 1)
    gap_raw, gap_cal = top_gap(rows_chk), top_gap(rows_chk_cal)
    use_cal = (n >= MIN_HOLDOUT and pw_c <= MAX_P_WORSE and -m_c >= MIN_GAIN
               and gap_cal <= gap_raw + 0.01)
    if use_cal:
        ll_new, rows_chk = ll_cal, rows_chk_cal
        rows_fit = losses(preds, fit_w, cal)[1]
    say(f"  calibration a={cal['a']} b={cal['b']}: {m_c:+.4f}, p(worse) {pw_c:.2f}, "
        f"65%+ gap {gap_raw:.3f} -> {gap_cal:.3f} -> {'applied' if use_cal else 'not applied'}")

    b_fit, b_chk = bands(rows_fit), bands(rows_chk)
    list_min = list_bar(sport, list_threshold([b_fit, b_chk]))

    acc = sum(r[1] for r in rows_chk) / max(len(rows_chk), 1)
    say(f"  fitted {fitted} (fit window log loss {best[0]:.4f})")
    say(f"  check window: {n} games, log loss {sum(ll_new)/max(n,1):.4f}, picked the winner {acc:.1%}")
    say(f"  vs backing home ({hr:.1%}): {m_b:+.4f}, p(worse) {pw_b:.2f} -> {'PASS' if beats_home else 'FAIL'}")
    say(f"  fitted vs defaults: {m_d:+.4f}, p(worse) {pw_d:.2f} -> {'fitted' if use_fitted else 'defaults'} shipped")
    for b in b_chk:
        say(f"    {b['from']:.0%}+  n={b['n']:4}  landed {b['hit']:.1%}  quoted {b['quoted']:.1%}")
    say(f"  Daily List threshold: {f'{list_min:.0%}' if list_min else 'none, backtest does not earn a place'}")
    return {"params": params, "fittedParams": fitted, "usedFitted": use_fitted,
            "games": len(games), "check": {"n": n, "logLoss": round(sum(ll_new) / max(n, 1), 4),
                                           "accuracy": round(acc, 4), "homeRate": round(hr, 4),
                                           "vsHome": round(m_b, 4), "pWorseVsHome": round(pw_b, 3)},
            "publish": beats_home, "listMin": list_min,
            "cal": cal if use_cal else None, "calTested": {"a": cal["a"], "b": cal["b"], **({"early": cal["early"]} if "early" in cal else {}),
                                                           **({"neutral0": True} if cal.get("neutral0") else {}),
                                                           "delta": round(m_c, 4), "pWorse": round(pw_c, 3),
                                                           "topGapRaw": round(gap_raw, 4), "topGapCal": round(gap_cal, 4)},
            "bandsFit": b_fit, "bandsCheck": b_chk,
            "windows": {"fit": [fit_w[0].isoformat(), fit_w[1].isoformat()],
                        "check": [check_w[0].isoformat(), check_w[1].isoformat() if check_w[1] else None]}}


# ---------------------------------------------------------------------------
# the weekly refit (9 Dec 2026)
# ---------------------------------------------------------------------------
# Douglas, 9 Dec 2026: "I need this platform to be able to learn from itself
# continuously and iteratively improve the accuracy of predictions", then
# "Build all". Until now sports.json moved only when someone ran --tune by
# hand, on two windows that never move (FIT, CHECK), so a rerun learnt
# nothing new. `--refit` is football's Monday rule (rule 3) for these sports:
# every constant fitted on the last completed season, and the candidate
# judged against the LIVE entry on the season being played, game for game,
# with the same gates and the same honesty guard at 65%+. A candidate that
# passes on two runs in a row (rule 5's two passes, REFIT_PENDING) replaces
# the sport's entry; anything else leaves sports.json alone.
#
# The check window is this season's games replayed, as football's is: the
# model's walk-forward numbers on real results, not the published record.
# That is Douglas's exception to the 25 Oct cap above (CHECK stops at
# ARCHIVE_START so a by-hand --tune never reads the live season); --tune and
# its windows are unchanged. tune.yml runs it on Mondays.
REFIT_PENDING = os.path.join(HERE, "sports-pending.json")
REFIT_PASSES = 2
REFIT_DAYS = 5         # a second pass counts only this many days after the first: a re-run is not a second week
REFIT_GAP = 0.01       # at 65%+, quoted minus landed may not widen by more than a point


def season_windows(today):
    """(fit, check) for the weekly refit: the last completed season and the
    one being played, on the 1 July boundary FIT and CHECK use."""
    y = today.year if today >= date(today.year, 7, 1) else today.year - 1
    return (date(y - 1, 7, 1), date(y, 7, 1)), (date(y, 7, 1), today + timedelta(days=1))


def _top_gap(rows):
    g = [r for r in rows if r[0] >= 0.65]
    return abs(sum(r[0] for r in g) / len(g) - sum(r[1] for r in g) / len(g)) if g else 0.0


def refit_verdict(ll_cand, ll_live, rows_cand, rows_live, publish=True):
    """The gate, pure: per-game losses of the candidate and the live entry on
    the same games in the same order, and their pick rows."""
    n = len(ll_cand)
    if not n or n != len(ll_live):
        return {"n": n, "gain": None, "pWorse": None, "pass": False,
                "why": "no games to judge" if not n else "the two replays judged different games"}
    m, _, pw = paired(ll_cand, ll_live)
    gap_live, gap_cand = _top_gap(rows_live), _top_gap(rows_cand)
    why = ("the candidate does not beat backing the home side" if not publish else
           f"{n} games, under {MIN_HOLDOUT}" if n < MIN_HOLDOUT else
           f"gain {-m:+.4f}, under {MIN_GAIN}" if -m < MIN_GAIN else
           f"p(worse) {pw:.2f}, over {MAX_P_WORSE}" if pw > MAX_P_WORSE else
           f"65%+ gap widens {gap_live:.3f} to {gap_cand:.3f}" if gap_cand > gap_live + REFIT_GAP else None)
    return {"n": n, "gain": round(-m, 4), "pWorse": round(pw, 3), "gapLive": round(gap_live, 4),
            "gapCand": round(gap_cand, 4), "pass": why is None, "why": why}


def refit_sport(sport, live, today=None):
    """One sport's weekly read: (candidate entry, verdict), or (None, None)
    when there is nothing on file to fit or nothing live to beat."""
    today = today or date.today()
    games = [g for g in history_for(sport) if g["final"]]
    if not games or not live or not live.get("params"):
        return None, None
    fit, check = season_windows(today)
    cand = tune_sport(sport, verbose=False, fit=fit, check=check)
    if not cand:
        return None, None
    if cand["params"] == live["params"] and cand.get("cal") == live.get("cal"):
        return cand, {"n": 0, "gain": 0.0, "pWorse": None, "pass": False, "why": "the fit is what is live"}
    ll_live, rows_live = losses(replay(games, live["params"])[1], check, live.get("cal"))
    ll_cand, rows_cand = losses(replay(games, cand["params"])[1], check, cand.get("cal"))
    v = refit_verdict(ll_cand, ll_live, rows_cand, rows_live, cand.get("publish"))
    # The gate judges the numbers; the Daily List bar is a product decision.
    # A candidate whose own backtest would move the sport's bar (or take the
    # sport off the list) is reported and left to a by-hand --tune.
    if v["pass"] and cand.get("listMin") != live.get("listMin"):
        v = dict(v, **{"pass": False, "why": f"the Daily List bar would move {live.get('listMin')} to {cand.get('listMin')}: left to --tune"})
    return cand, v


def consecutive_passes(key, candidate, passed, pending, today):
    """Rule 5's two passes, pure (tune.consecutive_passes, kept apart so this
    file never imports football): (apply, new state)."""
    state = dict(pending or {})
    if not passed:
        state.pop(key, None)
        return False, state
    prev = state.get(key) or {}
    same = prev.get("candidate") == candidate
    if same and prev.get("last"):
        try:
            if (date.fromisoformat(today) - date.fromisoformat(prev["last"])).days < REFIT_DAYS:
                return False, state      # the same week read again: the run neither grows nor resets
        except ValueError:
            pass
    run = (prev.get("passes") or 0) + 1 if same else 1
    if run >= REFIT_PASSES:
        state.pop(key, None)
        return True, state
    state[key] = {"candidate": candidate, "passes": run,
                  "since": prev.get("since", today) if run > 1 else today, "last": today}
    return False, state


def refit(today=None, write=True):
    """Every published sport's weekly read. Writes sports.json only for a
    sport whose candidate has now passed twice running, and the pending runs
    to REFIT_PENDING. Returns the lines it printed."""
    today = today or date.today()
    P = load_params()
    try:
        with open(REFIT_PENDING) as f: pending = json.load(f)
    except Exception:
        pending = {}
    out, changed = [], False
    for sport in SPORTS:
        if not (P.get(sport) or {}).get("publish"):
            # a sport the site does not publish stays a by-hand decision: a
            # refit never opens a new tab
            out.append(f"refit {sport}: not published, left to --tune")
            continue
        cand, v = refit_sport(sport, P.get(sport), today)
        if not v:
            out.append(f"refit {sport}: nothing to fit or nothing live to beat")
            continue
        key = {"params": cand["params"], "cal": cand.get("cal")}
        apply, pending = consecutive_passes(sport, key, v["pass"], pending, today.isoformat())
        if apply:
            P[sport] = {**cand, "refit": {"date": today.isoformat(), "gain": v["gain"], "pWorse": v["pWorse"], "n": v["n"]}}
            changed = True
        run = (pending.get(sport) or {}).get("passes", 0)
        out.append(f"refit {sport}: " + (
            f"{v['n']} games this season, {v['gain']:+.4f} v live, p(worse) {v['pWorse']:.2f}, "
            f"65%+ gap {v['gapLive']:.3f} -> {v['gapCand']:.3f}: "
            + ("APPLIED, second pass running" if apply else f"pass {run} of {REFIT_PASSES}, waits for the next run")
            if v["pass"] else f"no change ({v['why']})"))
    for line in out:
        print(line, file=sys.stderr)
    if write:
        with open(REFIT_PENDING, "w") as f:
            json.dump(pending, f, indent=1, sort_keys=True)
        if changed:
            P["generated"] = today.isoformat()
            with open(PARAMS, "w") as f:
                json.dump(P, f, indent=1)
    return out


# ---------------------------------------------------------------------------
# build, archive, score
# ---------------------------------------------------------------------------

def load_params():
    try:
        return json.load(open(PARAMS))
    except Exception:
        return {}


def upcoming(sport, start, days):
    out, errs = [], []
    for f in SPORTS[sport]["feeds"]:
        seen = set()
        for i in range(days):
            d = start + timedelta(days=i)
            if d.month not in f["months"]:
                continue
            for ev in _day(f["path"], d, errs, f.get("q", "")) or []:
                g = _game(ev, f)
                if g and g["state"] == "pre" and g["id"] not in seen and _same_game(g) not in seen:
                    seen.update((g["id"], _same_game(g)))
                    out.append(g)
    return out


def accuracy_for(conf, bands_chk):
    """How calls at this level did on games the model never saw: its own
    band, not every call above it (bands.band_rate, 6 Oct 2026)."""
    return band_rate(conf, bands_chk)


def _result(g, team):
    mine, theirs = (g["hs"], g["as"]) if g["h"] == team else (g["as"], g["hs"])
    return "W" if mine > theirs else ("L" if mine < theirs else "D"), mine, theirs


def form(games, team, n=5):
    """The last n results, newest first."""
    out = []
    for g in reversed(games[-n:]):
        r, mine, theirs = _result(g, team)
        home = g["h"] == team
        out.append({"r": r, "score": f"{mine}-{theirs}", "opp": g["an"] if home else g["hn"],
                    "home": home, "date": g["when"][:10]})
    return out


def record(games, team):
    """Won-lost(-drawn) since the team's last off-season break."""
    cur = []
    for g in games:
        if cur and (datetime.fromisoformat(g["when"][:10])
                    - datetime.fromisoformat(cur[-1]["when"][:10])).days > OFFSEASON_DAYS:
            cur = []
        cur.append(g)
    w = sum(1 for g in cur if _result(g, team)[0] == "W")
    l = sum(1 for g in cur if _result(g, team)[0] == "L")
    d = len(cur) - w - l
    return {"w": w, "l": l, "d": d}


def head_to_head(games, team, opp, n=3):
    out = []
    for g in reversed(games):
        if opp in (g["h"], g["a"]):
            out.append({"date": g["when"][:10], "home": g["hn"], "away": g["an"],
                        "score": f"{g['hs']}-{g['as']}"})
            if len(out) == n:
                break
    return out


def rated(sport, pm, g, L):
    """The rating a game is published at: (chance of a home win, row fields).
    `pm` is the model's own number. Since 9 Dec 2026 the learning loop
    (learn.py, learning.json) may re-rate it: a live correction the sport's
    own record has earned, and the bookmakers' fair chance from ESPN's two
    money lines where the record shows that is the better forecast. When it
    does, the row keeps the model's own call under "model" and says what
    moved it under "rated"; when it does not, the row is exactly as before."""
    ph, how = learn.rate(sport, pm, learn.fair_home(g.get("line")), L)
    if not how:
        return pm, {}
    return ph, {"model": {"pHome": round(pm, 4), "pick": g["hn"] if pm >= 0.5 else g["an"],
                          "confidence": round(max(pm, 1 - pm), 4)},
                "rated": {k: v for k, v in how.items() if k != "model"}}


def build(start=None):
    P = load_params()
    L = learn.load()
    start = start or date.today()
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    payload = {"generated": now, "from": start.isoformat(), "sports": {}}
    agree_prices = AG.prices(HERE)
    archive = []
    for sport, cfg in SPORTS.items():
        sp = P.get(sport)
        entry = {"name": cfg["name"], "published": bool(sp and sp.get("publish")),
                 "listMin": list_bar(sport, stored_threshold(sp)) if sp else None,
                 "listOff": sport in LIST_OFF,
                 "check": sp.get("check") if sp else None,
                 "bands": sp.get("bandsCheck") if sp else None, "games": []}
        payload["sports"][sport] = entry
        if not entry["published"]:
            continue
        played = [g for g in history_for(sport) if g["final"]]
        elo, _ = replay(played, sp["params"])
        by_team = {}
        for g in played:
            by_team.setdefault((g["pool"], g["h"]), []).append(g)
            by_team.setdefault((g["pool"], g["a"]), []).append(g)
        for g in upcoming(sport, start, WINDOW_DAYS):
            eh = elo.r.get((g["pool"], g["h"]))
            ea = elo.r.get((g["pool"], g["a"]))
            if not eh or not ea or eh[2] < MIN_GAMES or ea[2] < MIN_GAMES:
                continue   # a team without enough history is not priced, as football
            raw, eh, ea = elo.predict(g)
            ph, learnt = rated(sport, calibrate(raw, sp.get("cal"), g["when"], g["neutral"]), g, L)
            conf = max(ph, 1 - ph)
            row = {"id": g["id"], "sport": sport, "label": g["label"], "feed": g["feed"], "when": g["when"],
                   "home": g["hn"], "away": g["an"], "neutral": g["neutral"],
                   "pHome": round(ph, 4), "pick": g["hn"] if ph >= 0.5 else g["an"],
                   "confidence": round(conf, 4), "tier": tier_of(conf),
                   "eloH": round(eh[0]), "eloA": round(ea[0]), "gamesH": eh[2], "gamesA": ea[2],
                   "hfa": 0 if g["neutral"] else hfa_of(sp["params"], g["pool"]),
                   # 16 Nov 2026: the rating gap the pick rests on, home's side,
                   # home advantage included (a margin in points is read from it
                   # later against history), and the line ESPN showed at the time
                   "eloDiff": round(eh[0] - ea[0] + (0 if g["neutral"] else hfa_of(sp["params"], g["pool"])), 1),
                   **({"line": g["line"]} if g.get("line") else {}),
                   **learnt,
                   "wary": wary(sport, ph >= 0.5, g["neutral"]),
                   "accuracy": accuracy_for(conf, sp.get("bandsCheck")),
                   "formH": form(by_team.get((g["pool"], g["h"]), []), g["h"]),
                   "formA": form(by_team.get((g["pool"], g["a"]), []), g["a"]),
                   "recordH": record(by_team.get((g["pool"], g["h"]), []), g["h"]),
                   "recordA": record(by_team.get((g["pool"], g["a"]), []), g["a"]),
                   "h2h": head_to_head(by_team.get((g["pool"], g["h"]), []), g["h"], g["a"]),
                   "list": bool(entry["listMin"] and not entry["listOff"] and conf >= entry["listMin"]),
                   # the list's reserve: a sport with a list place, below its
                   # bar, Firm or better (build.RESERVE_MIN); every Firm+ pick
                   # of a sport kept off the list (LIST_OFF)
                   "reserve": bool(entry["listMin"] and RESERVE_MIN <= conf
                                   and (entry["listOff"] or conf < entry["listMin"])),
                   # 30 Dec 2026: the model's half of the list's rule (agree.py)
                   "own": bool(entry["listMin"] and not entry["listOff"] and conf >= AG.MODEL_MIN)}
            AG.sport(row, agree_prices)
            entry["games"].append(row)
            archive.append({**row, "published": now})
        entry["games"].sort(key=lambda r: r["when"])

    with open(DATA_JS, "w") as f:
        f.write("window.__SPORTS_DATA__=" + json.dumps(payload, separators=(",", ":")) + ";")
    if archive:
        os.makedirs(PRED_DIR, exist_ok=True)
        path = os.path.join(PRED_DIR, f"{now[:10]}.json")
        try:
            old = {r["id"]: r for r in json.load(open(path))}
        except Exception:
            old = {}
        for r in archive:
            old[r["id"]] = r
        json.dump(list(old.values()), open(path, "w"), separators=(",", ":"))
    n = sum(len(e["games"]) for e in payload["sports"].values())
    moved = [r for e in payload["sports"].values() for r in e["games"] if r.get("rated")]
    if moved:
        flips = sum(1 for r in moved if r["model"]["pick"] != r["pick"])
        print(f"sports: {len(moved)} games rated by the learning loop "
              f"({sum(1 for r in moved if r['rated'].get('w'))} with the bookmakers' line, "
              f"{flips} with the pick turned round)", file=sys.stderr)
    print(f"sports: {n} games priced, " + ", ".join(
        f"{e['name']} {len(e['games'])}{'' if e['published'] else ' (not published)'}"
        for e in payload["sports"].values()), file=sys.stderr)


def settle(r, g):
    """The graded row for archived pick r against final game g, or None for a tie.

    A tie is void: the pick is a two-way call (pHome) and neither side can be
    right. Counting it a miss understated accuracy (2 of 52 graded on 5 Oct 2026)."""
    if g["hs"] == g["as"]:
        return None
    winner = g["hn"] if g["hs"] > g["as"] else g["an"]
    score = [g["hs"], g["as"]]
    # At a neutral site ESPN can list the sides the other way round from the
    # archive; the score is shown home-away as priced, so follow the names
    # (9 Nov 2026 audit: 4 of 631 recent games showed the loser's points as the
    # winner's). The winner was always right, it comes from the result's own sides.
    if g["hn"] == r.get("away") and g["an"] == r.get("home") and g["hn"] != g["an"]:
        score.reverse()
    return {**r, "score": score, "winner": winner, "ok": winner == r["pick"]}


# An archived game with no final result this long after its start was never
# played: MLB and WNBA list every "if necessary" game of a series and ESPN
# drops or cancels the ones the series does not reach. Until 25 Oct 2026
# they sat pending forever (16 on that day). A cancelled or postponed status
# never reaches history-sports/ (_game marks it not final), so absence from
# the history after this long is the signal.
NOT_PLAYED_DAYS = 7


def not_played(r, results, walked, today):
    """True when archived pick r is void for want of a game: no final result
    on file NOT_PLAYED_DAYS after its start, and its feed's history has been
    walked past that point, so a stalled walk cannot void a real result."""
    g = results.get(r["id"])
    if g and g["final"]:
        return False
    due = date.fromisoformat(r["when"][:10]) + timedelta(days=NOT_PLAYED_DAYS)
    through = walked.get(r.get("feed") or _feed_of(r))
    return due <= today and through is not None and through >= due


def _feed_of(r):
    """The feed path of an archived row (older rows carry label, not path)."""
    for sport, f in all_feeds():
        if f["label"] == r.get("label") and sport == r.get("sport"):
            return f["path"]
    return None


def graded_games(today=None):
    """Archived picks graded against results already walked into
    history-sports/: (graded rows, void picks). Only the latest price
    published before the game started counts. A void row carries "void":
    True and a "reason": "tie", or "not played" (NOT_PLAYED_DAYS)."""
    today = today or date.today()
    results, walked = {}, {}
    for _, f in all_feeds():
        games, through = load_history(f)
        results.update(games)
        walked[f["path"]] = through
    best = {}
    if os.path.isdir(PRED_DIR):
        for name in sorted(os.listdir(PRED_DIR)):
            for r in json.load(open(os.path.join(PRED_DIR, name))):
                if r["published"][:16] >= r["when"][:16]:
                    continue   # published after the start: proves nothing
                if r["id"] not in best or r["published"] > best[r["id"]]["published"]:
                    best[r["id"]] = r
    graded, void = [], []
    for gid, r in best.items():
        g = results.get(gid)
        if not g or not g["final"]:
            if not_played(r, results, walked, today):
                void.append({**r, "score": None, "void": True, "reason": "not played"})
            continue
        row = settle(r, g)
        if row is None:
            void.append({**r, "score": [g["hs"], g["as"]], "void": True, "reason": "tie"})
            continue
        graded.append(row)
    return graded, void


def score():
    """Grade archived picks, write sports-record.js."""
    graded, voids = graded_games()
    void = len(voids)
    unplayed = sum(1 for v in voids if v.get("reason") == "not played")

    def summ(rows):
        if not rows:
            return None
        return {"n": len(rows), "correct": sum(x["ok"] for x in rows),
                "accuracy": round(sum(x["ok"] for x in rows) / len(rows), 4),
                "expected": round(sum(x["confidence"] for x in rows) / len(rows), 4)}

    by_date = {}
    for r in graded:
        by_date.setdefault(r["when"][:10], []).append(r)
    out = {"generated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
           "void": void, "voidNotPlayed": unplayed,
           "overall": summ(graded),
           "bySport": {s: summ([r for r in graded if r["sport"] == s]) for s in SPORTS},
           "list": summ([r for r in graded if r["list"]]),
           "reserve": summ([r for r in graded if r.get("reserve")]),
           "reserveTiers": {t: summ([r for r in graded if r.get("reserve") and r["tier"] == t])
                            for t in ("Strong", "Firm")},
           "bySide": by_side(graded),
           "collegeTiers": by_college_tier(graded),
           "days": [{"date": d, **summ(by_date[d]),
                     "games": sorted(by_date[d], key=lambda r: -r["confidence"])}
                    for d in sorted(by_date, reverse=True)[:14]]}
    json.dump(out, open(RECORD, "w"), separators=(",", ":"))
    with open(RECORD_JS, "w") as f:
        f.write("window.__SPORTS_RECORD__=" + json.dumps(out, separators=(",", ":")) + ";")
    write_graded(graded, voids, out["generated"])
    o = out["overall"]
    print(f"sports: {o['n'] if o else 0} graded, {void} void ({void - unplayed} tied, "
          f"{unplayed} never played)", file=sys.stderr)


def graded_row(r):
    """A graded or void pick as kept in GRADED: the pick, its price and its
    result, without the form and rating detail the page shows."""
    return {k: v for k, v in r.items() if k not in GRADED_DROP}


def merge_graded(old, graded, voids):
    """Every row in `old` kept, each id this run graded replaced by the new
    grading (a late correction to a score wins). Sorted by start then id."""
    rows = {str(r.get("id")): r for r in old or [] if r.get("id") is not None}
    for r in list(graded) + list(voids):
        if r.get("id") is None: continue
        rows[str(r["id"])] = graded_row(r)
    return sorted(rows.values(), key=lambda r: (r.get("when") or "", str(r.get("id"))))


def write_graded(graded, voids, generated, path=GRADED):
    try:
        with open(path) as f: old = json.load(f).get("graded") or []
    except Exception:
        old = []
    rows = merge_graded(old, graded, voids)
    with open(path, "w") as f:
        json.dump({"generated": generated, "graded": rows}, f, separators=(",", ":"), ensure_ascii=False)
    return rows


def history(workers=6):
    log = []

    def one(item):
        sport, f = item
        n, asked = walk_history(f, log=log)
        return f"{sport}/{f['label']}: {n} games on file ({asked} days asked)"

    with cf.ThreadPoolExecutor(workers) as ex:
        for line in ex.map(one, list(all_feeds())):
            print("  " + line, file=sys.stderr)
    for line in log[:8]:
        print(f"    espn {line}", file=sys.stderr)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--history", action="store_true")
    ap.add_argument("--tune", action="store_true")
    ap.add_argument("--refit", action="store_true",
                    help="the weekly gated refit: writes sports.json only on a second pass running")
    ap.add_argument("--dry-run", action="store_true", help="with --refit: print the read, write nothing")
    ap.add_argument("--build", action="store_true")
    ap.add_argument("--score", action="store_true")
    ap.add_argument("--daily", action="store_true")
    ap.add_argument("--only", help="comma-separated sports")
    args = ap.parse_args()
    if args.only:
        keep = set(args.only.split(","))
        for s in list(SPORTS):
            if s not in keep:
                SPORTS.pop(s)
    if args.history or args.daily:
        history()
    if args.tune:
        P = load_params()
        for s in SPORTS:
            v = tune_sport(s)
            if v:
                P[s] = v
        P["generated"] = date.today().isoformat()
        json.dump(P, open(PARAMS, "w"), indent=1)
    if args.refit:
        refit(write=not args.dry_run)
    if args.build or args.daily:
        build()
    if args.score or args.daily:
        score()
    if not any((args.history, args.tune, args.refit, args.build, args.score, args.daily)):
        ap.error("nothing to do")


if __name__ == "__main__":
    main()
