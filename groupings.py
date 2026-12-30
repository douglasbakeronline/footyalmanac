#!/usr/bin/env python3
"""
Groupings: the Odds tab. Five-leg groups built from the model's picks, each
with a spread of bookmaker prices. Douglas's request, 4 Oct 2026.

    python3 groupings.py            build groupings.json / groupings-data.js from the build's output
    python3 groupings.py --probe    count what the price sources return, write nothing
    python3 groupings.py --grade    regrade the archive only (no price calls)

The record
----------
The first build of each UK day archives that day's groups to
groupings-archive/<date>.json (never overwritten, so the record is of groups
published before their games). Each build grades every archived group from
the site's own graded records (record.json, tennis-record.json,
sports-record.json): a leg is Won, Lost, Void or Pending; a group is Lost as
soon as one leg loses, Won when every leg has won or been voided (a void leg
drops out of the price), Pending otherwise. groupings-record.json holds the
totals, the return per 1 unit staked on every settled group, and each day.

Nothing here feeds back into any model. The probabilities are the model's own
tested numbers; bookmaker prices are only used to say what a group pays and
to keep out legs the market rates lower than the model does. The Daily List is
untouched.

Which probability a leg carries
-------------------------------
Every pick on the site already says how often calls at its level landed in
testing ("86% landed"). A leg's chance is the lowest of that tested rate, the
model's own number and the bookmaker's fair chance (1 / price, less the
book's margin; see honest()):

    p_leg = min(hit, p_model, fair)

What a leg must be (21 Oct 2026, Douglas: groups built to land, nothing risky)
------------------------------------------------------------------------------
  - football or rugby (GROUP_SPORTS), a win pick, priced by a bookmaker
  - tested rate of at least LEG_MIN over at least MIN_N tested games
  - the model's number AND the bookmaker's fair chance both LEG_MIN or more
  - the model no more than MAX_ABOVE_BOOK above the bookmaker: where the model
    rated a leg 5+ points above the market it landed 70% (53 football legs,
    4-21 Oct) against 82% where it sat at or below the market
  - football: nothing the Daily List would exclude for blindness. Celtic's
    Law, unrated, thin history, new competition, unreplayed cup, step 3 and
    under-21 games are all out; only "on the list" or "under the list bar"
    remain (CLEAN_WHY). Flagged 65-70% calls landed 64% live against 70%.

Where the prices come from
--------------------------
  football        API-Football /odds (Match Winner, every bookmaker on the
                  fixture; average and best), matched to our games by date,
                  kick-off within 90 minutes, and both team names
  NFL, MLB, NBA   ESPN scoreboards (DraftKings moneyline), matched by ESPN id
  tennis, rugby,  The Odds API (the-odds-api.com, UK bookmakers, match odds),
  anything else   only when the ODDS_API_KEY secret is set and only for legs
                  the sources above did not price; free plan of 500 credits a
                  month, so capped at ODDS_API_DAY credits a UK day and
                  ODDS_API_MONTH a month, each sport's odds cached for
                  ODDS_API_TTL (see price_odds_api)
  UK books        9 Nov 2026: a leg priced by one non-UK source (DraftKings,
                  Pinnacle) that could reach a card (books_wanted) then takes
                  every UK bookmaker's price (bookOdds) from API-Sports (NBA,
                  rugby) or The Odds API (tennis, rugby), inside the same daily
                  caps; its average, margin and fair chance stay as they were,
                  so the Card rule reads the same price (display only)
  otherwise       no bookmaker price: the leg is shown with the model's fair
                  price (1 / p), marked as an estimate, and never used in a
                  group (19 Oct 2026)

How a group is chosen (21 Oct 2026)
-----------------------------------
Two kinds only, built in this order each day:
  Double  two legs, combined chance at least 60%
  Treble  three legs, combined chance at least 50%
In each, the legs with the highest joint chance (a small nudge toward legs on
the Daily List), one leg per game, no more than two from one competition.
Then a second ("alternative") Double and Treble from the legs left, each held
to the same floor. When nothing clears a floor there is no group: sitting a
day out is the rule, not a fault. No game used twice in a day.

Days ahead and the re-check (21 Oct 2026, Douglas)
--------------------------------------------------
Groups are built for today and the next DAYS_AHEAD (3) UK days. Every build
(six a day, deploy.yml) first reads the groups the last build published
(previous(): the local groupings.json or the published copy, the newer) and
re-checks each one against this build's board and prices (recheck()):

  holding      every leg is still a clean pick on the same side, priced, and
               passes safe_leg at today's price; the group still clears its
               floor and odds range. It keeps its place, so a group someone
               has placed does not reshuffle under them, even if a slightly
               stronger one has appeared.
  replacement  it failed. The reasons go in the day's "log" in plain words
               (leg_fault()) and the slot is rebuilt from the legs left.
  new          the slot was empty last build, or this is its first.
  underway     a leg has kicked off; kept as published, never re-priced.

Each leg carries firstOdds, its price when the group was first published, so
the page can show the drift, and pricedAt (26 Oct 2026), when its price was
read: the cache file's time for a price served from disk, else the build's. The record is unchanged: it is still the first
build of each UK day (archive()), whatever was shown in the days before.
Prices for games three days out are thinner (fewer bookmakers have opened
them), so far days fill in as the week goes on.

The five-leg Steady, Balanced and Stretch groups (4-20 Oct) and the 1.5-2.5
Banker (19-20 Oct) are retired. Their rule forced a 1.30-1.60 leg and, above
Steady, a 1.60+ leg into every group; those legs landed 61-70% and 47%, and
the groups landed 11 of 58 (19%). They stay in the record under their names.

Standard library only.
"""
import gzip, itertools, json, math, os, re, sys, time, unicodedata, urllib.error, urllib.request
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from difflib import SequenceMatcher
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
AF_BASE = "https://v3.football.api-sports.io"
ESPN = "https://site.api.espn.com/apis/site/v2/sports"
ESPN_PATH = {"nfl": "football/nfl", "mlb": "baseball/mlb", "nba": "basketball/nba",
             "nhl": "hockey/nhl", "cfb": "football/college-football",
             "ncaab": "basketball/mens-college-basketball", "wnba": "basketball/wnba"}
ESPN_Q = {"ncaab": "&groups=50"}   # all of Division I, as sports.py
# 21 Oct 2026, Douglas: groups that land, not groups that pay. Name, legs,
# lowest combined chance, and combined odds range (a sanity range only: legs
# at LEG_MIN or better cannot pay much). Built in this order.
GROUP_KINDS = [("Double", 2, 0.60, 1.10, 3.0), ("Treble", 3, 0.40, 1.20, 3.5)]
# 22 Oct 2026, Douglas: "make all groups return at least double the stake".
# Every group's combined price must be MIN_RETURN or more. Two strict legs
# (75%+ on every read) pay about 1.6 at most, so a strict Double cannot
# reach it; a strict Treble can (three ~78% legs pay about 2.0), so its
# floor drops from 50% to 40%. At 2.00 the bookmakers' own chance is under
# 50% before their margin, so no group can honestly be quoted above that.
MIN_RETURN = 2.0
BANDS = [(n, lo, hi) for n, _, _, lo, hi in GROUP_KINDS]
LEGS_IN = {n: k for n, k, _, _, _ in GROUP_KINDS}
MIN_CHANCE = {n: f for n, _, f, _, _ in GROUP_KINDS}
RISK = {"Double": "Lowest risk", "Treble": "Low risk", "Wider Double": "Higher risk", "Wider Treble": "Higher risk",
        "Wider Fourfold": "Higher risk"}
# Retired kinds, kept so the record still tallies them under their own names.
RETIRED = ["Banker", "Steady", "Balanced", "Stretch"]
LEG_MIN = 0.75          # tested rate, model and bookmaker's fair chance, each
MAX_ABOVE_BOOK = 0.05   # the model may sit at most this far above the market
CLEAN_WHY = (None, "below", "doubt", "unpriced")   # football: on the Daily List, or off it only for the bar or the bookmakers' half of the rule (agree.py)
LIST_NUDGE = 0.02       # per leg on the Daily List: 78% landed v 69% off it, 4-21 Oct
# Sports whose tested rates have held up on live legs (19 Oct 2026, 234
# settled legs, 5-18 Oct): football landed 75.5% against 77.5% quoted.
# Tennis (68.5% v 83.4%, n=54), college football (70.4% v 85.4%, n=27) and
# NFL (55.6% v 72.2%, n=9) landed far under, and since 12 Oct worse still
# (61.8%, 53.8%, 40.0%), so they stay out. Rugby's held (5 of 5, and 16 of 17
# on the Daily List). Tennis re-tested the same day on every main-draw match
# since 1 Sep (1,096, walk-forward): its 75%+ calls landed about 85%, and the
# live prices match that replay, so the model is sound and the fortnight was a
# bad run; it stays out on caution, as it is off the Daily List (15 Oct).
GROUP_SPORTS = {"football", "rugby"}
MIN_N, MIN_HIT = 30, 0.75   # 0.65 until 21 Oct 2026
# 21 Oct 2026, Douglas: groups for today and the next three UK days, each
# re-checked on every build. Until then today and tomorrow only.
DAYS_AHEAD = 3
# 22 Oct 2026, Douglas: at least three groups every day. When the strict
# Double and Treble cannot make three, "Wider" groups fill the gap from legs
# one step down: tested rate, model and bookmaker all 65%+, the model no more
# than WIDE_ABOVE_BOOK above the market; failing that, Daily List picks with
# no bookmaker price (an estimated price, marked). Labelled "Higher risk",
# graded under their own names, never mixed into the strict record.
# 25 Oct 2026, Douglas: "only show what qualifies". The weekend's losses came
# from forced, weaker picks, so Wider groups no longer fill a day to three:
# a day with no qualifying group shows none. Wider kinds stay defined so the
# record keeps grading the ones already published.
MIN_GROUPS = 0
WIDE_KINDS = [("Wider Double", 2, 0.40, 1.10, 3.5), ("Wider Treble", 3, 0.30, 1.20, 4.5),
              # 22 Oct 2026: at 2.00+ the strongest picks (80%+) are too short to
              # group in threes (three pay ~1.69), so four of them make one: ~2.0,
              # landing ~41%, as often as a Treble of 75% picks.
              ("Wider Fourfold", 4, 0.30, 1.20, 6.0)]
WIDE_MIN = 0.65
WIDE_ABOVE_BOOK = 0.08
WIDE_EST_MIN = 0.75     # an unpriced leg: Daily List, tested rate and model 75%+
WIDE_BANDS = [(n, lo, hi) for n, _, _, lo, hi in WIDE_KINDS]
# 24 Oct 2026, Douglas: "a way of surfacing predictions that have the best
# odds of multiplying a stake ... still some level of confidence". The
# Multipliers: for a target return (3x, 5x), the 2-4 legs with the highest
# combined chance whose combined price reaches it. Evidence, 909 archived
# football picks with a pre-kick-off market price (11 Sep - 24 Oct):
#  - the market's chance beats the model's on log loss (0.979 v 1.013), and
#    where the model sat 5+ points above the market its picks landed at the
#    market's rate, not the model's (47% at +5-10, 42% at +10)
#  - clean legs priced 1.30-1.85 with the model no more than 5 points above
#    the market (n=191) landed 65.4% against 58.5% fair; profit per unit
#    +3.1%, 90% interval -5.9% to +12.6% (no proven edge)
# So a Multiplier leg's chance is the bookmakers' fair chance (1/price less
# the margin), the model is a veto, and a leg is priced 1.30-1.90 (the range
# the evidence covers) with the market giving it 45%+. Shorter legs (1/20) are left out: they add almost
# nothing to the price and still carry the margin. Fewer, longer legs beat
# many short ones for the same return, because each leg adds the margin
# again; the chooser maximises combined chance, so it finds that by itself.
# All sports since the evening of 24 Oct 2026 (Douglas). Only football was tested
# at these prices; the chance quoted is the bookmakers' own, so it holds for any
# sport, but the archive evidence above is football only.
# 24 Oct 2026 evening, Douglas: "at least 2-3 groups per day, at least 3
# teams in each group ... all picks must be likely to come in". So up to
# MULT_PER_DAY Multipliers a day, each three or four picks the bookmakers
# rate 60%+ (MULT_FAIR_MIN), paying MULT_KINDS' lowest price or more. On the
# archive, legs at 60%+ fair in this range landed 76.1% (n=67, fair 64.8%).
# Three such picks pay about 3x and land about one time in four.
# (name, lowest combined price, highest, lowest combined chance)
MULT_KINDS = [("Multiplier", 2.8, 5.0, 0.20)]
MULT_PER_DAY = 3
MULT_LEGS = (3, 4)
MULT_SPORTS = None        # every sport (Douglas, 24 Oct 2026 evening); a set limits it
MULT_ODDS = (1.30, 1.90)   # a leg's own price range: the range the evidence covers
MULT_FAIR_MIN = 0.60       # the bookmakers' fair chance on the pick: likely to come in
MULT_MODEL_MIN = 0.40      # the model must not think the pick unlikely
MULT_ABOVE_BOOK = 0.05     # and must not sit more than this above the market
MULT_POOL = 24
MULT_RULE = 2      # 2: three a day, 3-4 picks, 60%+ each (24 Oct 2026 evening)
RISK.update({n: "Higher return" for n, _, _, _ in MULT_KINDS})
MIN_CHANCE.update({n: f for n, _, _, f in MULT_KINDS})
MULT_RANGE = {n: (lo, hi) for n, lo, hi, _ in MULT_KINDS}
# Admission to the leg pool: a tested band with MIN_N games behind it. The
# strict and Wider gates (safe_leg, wide_leg) still require their own tested
# rate (pTested, which is min(tested rate, model)), so lowering this changes
# nothing for them; it lets the Multipliers see mid-priced picks.
ADMIT_MIN = 0.0
LEGS_IN.update({n: k for n, k, _, _, _ in WIDE_KINDS})
MIN_CHANCE.update({n: f for n, _, f, _, _ in WIDE_KINDS})
RANGE = {n: (lo, hi) for n, lo, hi in BANDS + WIDE_BANDS}
# Where the last build's groups are read from, so this build can re-check
# them. The CI workspace starts clean, so the published copy is the one that
# exists there; a local run also has its own groupings.json. The newer wins.
PUBLISHED = "https://sportsalmanac.bet/groupings.json"
LOG_KEEP = 12           # replacement notes kept per day
UA ={"User-Agent": "Mozilla/5.0 (footyalmanac groupings)"}

# 3 Dec 2026: letters NFKD leaves whole, so the ASCII step dropped them
# ("Brøndby" became "brndby" and missed API-Football's "Brondby"). Folded
# first, as sources._base already does for the build's own matching.
_NFKD_KEEPS = str.maketrans({"ø": "o", "Ø": "O", "æ": "ae", "Æ": "Ae", "œ": "oe", "Œ": "Oe",
                             "ß": "ss", "ł": "l", "Ł": "L", "đ": "d", "Đ": "D", "ð": "d",
                             "Ð": "D", "þ": "th", "Þ": "Th", "ı": "i", "ħ": "h"})


def norm(s):
    s = unicodedata.normalize("NFKD", (s or "").translate(_NFKD_KEEPS)).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"[^a-z0-9 ]", " ", s)
    s = re.sub(r"\b(fc|afc|cf|sc|ac|fk|sk|club|the|de|cd|ud|sd)\b", " ", s)
    return re.sub(r"\s+", " ", s).strip()

def same(a, b):
    a, b = norm(a), norm(b)
    if not a or not b: return False
    return a == b or a in b or b in a or SequenceMatcher(None, a, b).ratio() >= 0.8

GET_TRIES = 3            # one read plus two retries on a transient failure
GET_DOWN_AFTER = 4       # consecutive calls that failed every try: stop retrying this run
_GET_DOWN = {"run": 0}


def get(url, headers=None, timeout=40, tries=None, pause=1.5):
    """One JSON read. A timeout, reset, 5xx or 429 is retried with backoff
    (a blip used to leave a game unpriced for the whole build); a 4xx is an
    answer and raised at once. After GET_DOWN_AFTER calls in a row that failed
    every try the source is treated as down and each call gets one try, so an
    outage costs seconds, not a build. The last error is always raised, never
    swallowed: callers keep yesterday's data (Rule 9)."""
    tries = GET_TRIES if tries is None else tries
    if _GET_DOWN["run"] >= GET_DOWN_AFTER:
        tries = 1
    req = urllib.request.Request(url, headers=dict(UA, **(headers or {})))
    err = None
    for attempt in range(max(1, tries)):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                out = json.loads(r.read())
            _GET_DOWN["run"] = 0
            return out
        except urllib.error.HTTPError as e:
            if 400 <= e.code < 500 and e.code != 429:
                _GET_DOWN["run"] = 0     # the host answered
                raise
            err = e
        except (OSError, ValueError) as e:      # timeouts, resets, a cut-off body
            err = e
        if attempt + 1 < tries:
            time.sleep(pause * (2 ** attempt))
    _GET_DOWN["run"] += 1
    print(f"  groupings: {url.split('?')[0]} failed after {max(1, tries)} tries ({err})", file=sys.stderr)
    raise err

def read_js(name):
    path = os.path.join(HERE, name)
    if not os.path.exists(path): return None
    t = open(path).read()
    return json.loads(t[t.index("=") + 1:].rstrip().rstrip(";"))

def iso(dt): return dt.strftime("%Y-%m-%dT%H:%M:%SZ")
def read_at(path=None):
    """When a price was read (26 Oct 2026): the cache file's write time when
    the price came off disk, else now. Every priced leg carries it as
    pricedAt, so the page can say "read 06:12" and mark an old read stale."""
    try:
        if path: return iso(datetime.fromtimestamp(os.path.getmtime(path), timezone.utc))
    except OSError: pass
    return iso(datetime.now(timezone.utc))
def parse(s):
    if not s: return None
    s = s.replace("Z", "+00:00")
    if re.match(r".*T\d\d:\d\d\+", s): s = s.replace("+", ":00+", 1)
    try: return datetime.fromisoformat(s).astimezone(timezone.utc)
    except ValueError: return None

def leg_p(p, acc, min_hit=None):
    """A leg's chance: its band's tested rate, never above the model's own
    number. Until 19 Oct 2026 it was the tested rate pulled toward the
    model's number, which is the side that runs high at the top end (a 90%
    pick with a 77% tested rate was quoted 83%); legs landed 73.1% against
    79.8% quoted, 5-18 Oct."""
    if not acc or not acc.get("n") or acc.get("hit") is None: return None
    if acc["n"] < MIN_N or acc["hit"] < (MIN_HIT if min_hit is None else min_hit): return None
    return min(acc["hit"], p)

# ---------- the board ----------
def tennis_placeholder(when):
    """ESPN's stand-in time for a match with no order of play yet: exactly
    midnight in New York."""
    t = parse(when)
    if not t: return False
    ny = t.astimezone(ZoneInfo("America/New_York"))
    return ny.hour == 0 and ny.minute == 0

def tennis_starts(days=21):
    """Each tournament's usual first start (UTC "HH:MM"): the earliest real
    time it has used over the last `days` days in history-tennis/, ignoring
    ESPN's placeholders. Tournaments with no timed match are left out."""
    out = {}
    cut = (datetime.now(timezone.utc) - timedelta(days=days)).date().isoformat()
    for tour in ("atp", "wta"):
        try:
            rows = json.load(open(os.path.join(HERE, "history-tennis", f"{tour}.json"))).get("matches") or []
        except (OSError, ValueError):
            continue
        times = {}
        for m in rows:
            if m.get("date", "") < cut or not m.get("time") or not m.get("tournament"): continue
            if tennis_placeholder(f"{m['date']}T{m['time']}:00Z"): continue
            times.setdefault(m["tournament"], []).append(m["time"])
        for k, v in times.items():
            out[k] = min(v)
    return out

def context_only(base, **kw):
    """10 Dec 2026: a list or reserve pick legs() leaves out because its band
    has no tested rate yet (a European tie, a cup: `accuracy` empty or under
    MIN_N), kept for the context check alone. It never joins the pool, so no
    card, slip or group can take it; the check and the desk read it as they
    read any other list or reserve pick, and its verdict reaches the page's
    `contexts` (Bournemouth v Viktoria Plzen, Europa League, 79% on the
    reserve: read by the desk on 10 Dec and never applied)."""
    return dict(base, cxOnly=True, multOnly=True, p=None, **kw)

def legs(dates, extra=None):
    """Every pick the pool takes. `extra`, a list, collects the list and
    reserve picks left out only for want of a tested rate (context_only)."""
    out = []
    data = json.load(open(os.path.join(HERE, "data.json"))) if os.path.exists(os.path.join(HERE, "data.json")) else {}
    for day in data.get("days") or []:
        if day["date"] not in dates: continue
        for g in day.get("games", []):
            p = g.get("p") or {}
            if not p or g.get("unrated"): continue
            # 21 Oct 2026: nothing the Daily List keeps out for blindness
            if g.get("celtic") or g.get("why") not in CLEAN_WHY: continue
            side = max(p, key=p.get)
            if side == "d": continue
            pl = leg_p(p[side], g.get("accuracy"), ADMIT_MIN)
            h, a = g["home"]["name"], g["away"]["name"]
            if pl is None and extra is not None and (g.get("list") or g.get("reserve")) and p[side] >= MULT_MODEL_MIN:
                # the board's own average price for the pick, so cx_wanted can ask the API for a priced pick
                avg = ((g.get("market") or {}).get("avg") or [None, None, None])
                odds = avg[0 if side == "h" else 2] if len(avg) == 3 else None
                extra.append(context_only({"sport": "football", "event": f"{h} v {a}", "home": h, "away": a, "side": side,
                                           "pick": h if side == "h" else a, "code": g.get("league"), "comp": g.get("leagueName"),
                                           "when": g.get("kickoff"), "date": day["date"], "pModel": round(model_p(g) if g.get("model") else p[side], 4), **rated_bits(g),
                                           "list": bool(g.get("list")), "reserve": bool(g.get("reserve"))},
                                          **({"odds": odds} if odds else {})))
            # 24 Oct 2026: mid-priced picks join the pool for the Multipliers
            # only (multOnly); they are priced from the bulk day prices and
            # never cost a per-fixture call (price_football, price_espn_soccer).
            if pl is None or p[side] < MULT_MODEL_MIN: continue
            out.append({"sport": "football", "event": f"{h} v {a}", "home": h, "away": a, "side": side,
                        "pick": h if side == "h" else a, "code": g.get("league"), "comp": g.get("leagueName"), "country": g.get("country"),
                        "when": g.get("kickoff"), "date": day["date"], "pModel": round(model_p(g) if g.get("model") else p[side], 4), "p": round(pl, 4), **rated_bits(g),
                        # 26 Oct 2026: the row as the board showed it, frozen with the leg,
                        # so the group still carries its full fixture row after kick-off
                        # when the live files no longer list the game (Douglas).
                        "fx": g,
                        "hit": g["accuracy"].get("cumHit", g["accuracy"]["hit"]), "n": g["accuracy"].get("cumN", g["accuracy"]["n"]), "list": bool(g.get("list")), "reserve": bool(g.get("reserve")), **own_of(g),
                        "pDraw": round(p.get("d", 0), 4), "multOnly": pl < WIDE_MIN})
    # 24 Oct 2026, Douglas: "Multipliers should be across all sports". Every
    # published sport's picks now enter the pool; those outside GROUP_SPORTS,
    # or under the Wider tested rate, are multOnly: the Multipliers can use
    # them, the groups built to land cannot (safe_leg, wide_leg).
    td = read_js("tennis-data.js") or {}
    starts = tennis_starts()
    for m in td.get("matches") or []:
        when = f"{m['date']}T{m['time']}:00Z" if m.get("time") else None
        # 25 Oct 2026: before the order of play is out ESPN dates a match at
        # midnight US Eastern (04:00 or 05:00 UTC), which put Vienna and Basel
        # in the Overnight window. Such a match takes its tournament's usual
        # first start from history-tennis/ instead (timeEst), or no time.
        time_est = False
        if when and tennis_placeholder(when):
            first = starts.get(m.get("tournament"))
            when, time_est = (f"{m['date']}T{first}:00Z" if first else None), True
        d = m.get("date")
        if d not in dates or "qualif" in (m.get("round") or "").lower(): continue
        pl = leg_p(m.get("confidence") or 0, m.get("accuracy"), ADMIT_MIN)
        if pl is None and extra is not None and (m.get("list") or m.get("reserve")) and (m.get("confidence") or 0) >= MULT_MODEL_MIN:
            extra.append(context_only({"sport": "tennis", "event": f"{m['playerA']} v {m['playerB']}", "pick": m["pick"],
                                       "players": [m.get("playerA"), m.get("playerB")], "when": when, "date": d,
                                       "pModel": round(m["confidence"], 4), "list": bool(m.get("list")), "reserve": bool(m.get("reserve"))}))
        if pl is None or (m.get("confidence") or 0) < MULT_MODEL_MIN: continue
        out.append({"sport": "tennis", "event": f"{m['playerA']} v {m['playerB']}", "pick": m["pick"], "tour": m.get("tour"), "tournament": m.get("tournament"),
                    "players": [m.get("playerA"), m.get("playerB")],
                    "comp": f"{m.get('tournament')} {m.get('round') or ''}".strip(), "when": when, "timeEst": time_est, "date": d, "id": m.get("id"), "fx": m,
                    "pModel": round(m["confidence"], 4), "p": round(pl, 4), "hit": m["accuracy"].get("cumHit", m["accuracy"]["hit"]), "n": m["accuracy"].get("cumN", m["accuracy"]["n"]),
                    "list": bool(m.get("list")), "reserve": bool(m.get("reserve")), **own_of(m), "multOnly": "tennis" not in GROUP_SPORTS or pl < WIDE_MIN,
                    # 25 Oct 2026, Douglas: tennis back on the Card. It stays off the
                    # Daily List (build_tennis.LIST_ON) until its live record holds;
                    # on the Card a tennis pick still needs a bookmaker price, the
                    # bookmakers at 60%+ and the model within 5 points of them.
                    "listOff": False, "tennisListOff": bool((td.get("list") or {}).get("off"))})
    sd = read_js("sports-data.js") or {}
    for key, sp in (sd.get("sports") or {}).items():
        if not sp.get("published"): continue
        for g in sp.get("games") or []:
            t = parse(g.get("when"))
            if not t or t.date().isoformat() not in dates: continue
            pl = leg_p(g.get("confidence") or 0, g.get("accuracy"), ADMIT_MIN)
            if pl is None and extra is not None and (g.get("list") or g.get("reserve")) and (g.get("confidence") or 0) >= MULT_MODEL_MIN:
                extra.append(context_only({"sport": key, "event": f"{g['home']} v {g['away']}", "home": g["home"], "away": g["away"],
                                           "pick": g["pick"], "when": g.get("when"), "date": t.date().isoformat(), "id": g.get("id"),
                                           "pModel": round(model_p(g), 4), **rated_bits(g),
                                           "list": bool(g.get("list")), "reserve": bool(g.get("reserve"))}))
            if pl is None or (g.get("confidence") or 0) < MULT_MODEL_MIN: continue
            out.append({"sport": key, "event": f"{g['home']} v {g['away']}", "home": g["home"], "away": g["away"],
                        "pick": g["pick"], "comp": g.get("label") or sp.get("name"), "when": g.get("when"), "date": t.date().isoformat(),
                        "id": g.get("id"), "pModel": round(model_p(g), 4), "p": round(pl, 4),
                        **rated_bits(g),
                        "hit": g["accuracy"].get("cumHit", g["accuracy"]["hit"]), "n": g["accuracy"].get("cumN", g["accuracy"]["n"]), "list": bool(g.get("list")), "reserve": bool(g.get("reserve")), **own_of(g),
                        "multOnly": key not in GROUP_SPORTS or pl < WIDE_MIN, "listOff": bool(sp.get("listOff")), "fx": g})
    return out

def own_of(g):
    """The model's half of the list's rule (agree.py), where the row carries it."""
    return {**({"own": bool(g["own"])} if "own" in g else {}), **({"clean": True} if g.get("clean") else {})}

def settle_legs(L):
    """30 Dec 2026: the legs' list and reserve flags at the prices this build
    just read, so the List card takes the day's list as the page shows it."""
    import agree
    for l in L:
        if "own" not in l: continue
        fx, odds = l.get("fx"), None if l.get("est") else l.get("odds")
        if not odds and l.get("sport") == "football":
            odds = (((fx or {}).get("market") or {}).get("avg") or [None] * 3)[0 if l.get("side") == "h" else 2]
        agree.settle(l, odds, l.get("when") or l.get("date"), rated_p(l))
        if isinstance(fx, dict): fx.update({k: l[k] for k in ("list", "reserve") if k in l})
    return L

def rated_bits(g):
    """What a leg carries when the learning loop re-rated its row: the
    published rating (pRated: what the page, the briefing and the context
    desk show and filter on) and whether the model's own pick is the other
    side (turned). A leg is always the PUBLISHED pick, so its price and its
    place on the list are the page's; a turned leg is one the model does not
    back, and no card takes it."""
    if not g.get("rated") or not g.get("model"): return {}
    out = {"pRated": round(g.get("confidence") or 0, 4)}
    pick = g.get("pick") or (max(g["p"], key=g["p"].get) if g.get("p") else None)      # a football row carries no pick
    if g["model"].get("pick") and g["model"]["pick"] != pick: out["turned"] = True
    return out

def model_p(g):
    """The MODEL's own chance for a sports row's pick. Since 9 Dec 2026 a row's
    published confidence may be the learning loop's rating (learn.py: the
    bookmakers' line where the record shows it is the better forecast), and
    the row then keeps the model's call under "model". Every card here is the
    model's picks and its rules weigh the model against the bookmakers, so a
    leg's pModel stays the model's number: fed the rating, the value demand
    would compare the bookmakers with themselves."""
    if (g.get("model") or {}).get("p"):       # a football league game (agree.rate_football)
        p = g["p"]
        return g["model"]["p"][max(p, key=p.get)]
    mp = (g.get("model") or {}).get("pHome")
    if mp is None: return g["confidence"]
    return mp if g.get("pick") == g.get("home") else 1 - mp

# ---------- prices ----------
def af(path, key):
    return get(AF_BASE + path, {"x-apisports-key": key})

ODDS_TTL = 90 * 60     # a fixture's prices are re-read at most every 90 minutes
# 2 Dec 2026: while API-Football's Pro plan is lapsed (100 calls a day, all
# spent by the first build of the UTC day), a fixture priced at 00:50 lost its
# price at the 02:20 build and every build after: past ODDS_TTL the re-read
# was refused and the leg went back to noOdds. The day prices
# (odds.af_odds_day) already keep their last copy when the feed answers
# nothing; a one-fixture copy now does the same, up to ODDS_CARRY_MAX old,
# still stamped with its own read time (pricedAt), so the page marks it stale
# and tools/price_timing.py tells it from a late price (`is_carried`).
# claude/af-free-reserve-2026-12-02.md
ODDS_CARRY_MAX = 36 * 3600


def _odds_for(fid, key, cache_dir):
    """Match Winner prices for one fixture, cached on disk for ODDS_TTL.
    Returns (response items, calls made).

    25 Oct 2026 (review bug 8): this used to call API-Football directly, past
    sources._af_get's spent marker, so once the day's allowance was gone every
    fixture cost a call and its empty answer was cached 90 minutes as "no
    prices". Now the call goes through _af_get (paced, retried, stops for the
    run once the allowance is spent) and only a genuine answer is cached:
    _af_get keeps a path in its own cache only on a 200 with no errors, so a
    quota refusal, a bad reply or a network failure is never written to disk."""
    path = os.path.join(cache_dir, f"odds-{fid}.json")
    try:
        age = time.time() - os.path.getmtime(path)
    except OSError:
        age = None
    if age is not None and age < ODDS_TTL:
        try:
            with open(path) as f:
                return json.load(f), 0
        except (OSError, ValueError):
            pass
    sys.path.insert(0, HERE)
    import sources as S
    q = f"/odds?fixture={fid}&bet=1"
    before = S.AF_USAGE["calls"]
    items = S._af_get(q) or []
    calls = S.AF_USAGE["calls"] - before
    if q in S._AF_CACHE:       # a real answer, empty or not
        os.makedirs(cache_dir, exist_ok=True)
        with open(path, "w") as f:
            json.dump(items, f)
    elif age is not None and age < ODDS_CARRY_MAX:
        # no answer (allowance spent, reserve, network): the last copy, as read
        try:
            with open(path) as f:
                return json.load(f), calls
        except (OSError, ValueError):
            pass
    return items, calls


FB_CALLS_MULT = 150   # per build, for legs the bulk day prices missed
NOFIXTURE_KEEP = 12   # noFixture legs named in the report and the build log (19 Nov 2026)

# 19 Nov 2026: the first named noFixture read (the 03:21 UTC build) showed
# board names API-Football spells another way, each beside its fixture in
# `near`: AGF / Aarhus (Superliga), Inverness Caledonian Thistle / Inverness CT
# (Scottish Championship), STVV / St. Truiden (Pro League), Dux Logroño / Edf
# Logrono W (Liga F, the club's old name). same() cannot see these. Board name
# -> API-Football's spelling, read only when matching a football leg to an
# API-Football fixture; both names and the kick-off must still agree.
AF_SPELLINGS = {
    "AGF": "Aarhus",
    "Inverness Caledonian Thistle": "Inverness CT",
    "STVV": "St. Truiden",
    "Dux Logroño": "Edf Logrono",
    # 19 Nov 2026, the second named read (07:13 UTC build): six more, each
    # beside its fixture in `near`, in leagues the Card admits.
    "Royale Union Saint-Gilloise": "Union St. Gilloise",   # Pro League
    "Hertha Berlin": "Hertha BSC",                         # 2. Bundesliga
    "Universidad Católica": "U. Catolica",                 # Chile
    "Liga de Quito": "LDU de Quito",                       # Ecuador
    "Montevideo City Torque": "Atletico Torque",           # Uruguay
    "West Ham United": "West Ham",                         # WSL "West Ham W"
    # 20 Nov 2026 (03:08 UTC build): OL Lyonnes v Strasbourg, D1 Arkema, 74%,
    # a Card-reachable leg named under noFixture beside "Lyon W v Strasbourg W".
    "OL Lyonnes": "Lyon W",                                # D1 Arkema
    # 21 Nov 2026 (16:05 UTC build): Washington Spirit v Kansas City Current,
    # NWSL, noFixture beside "Washington Spirit W v Kansas City W".
    "Kansas City Current": "Kansas City W",                # NWSL
    # 25 Nov 2026 (16:05 UTC build): GV San José v Real Potosí, Bolivia's
    # División Profesional, noFixture beside "Gualberto Villarroel SJ v Real
    # Potosí" (claude/kickoff-board-right-2026-11-25.md).
    "GV San José": "Gualberto Villarroel SJ",              # Bolivia
    # 26 Nov 2026 (00:14 UTC build): four noFixture legs on 29 Nov, each
    # beside its fixture in `near`; every pool row of these clubs since 30 Oct
    # was archived as an estimate.
    "WSG Tirol": "WSG Wattens",                            # Austria
    "Stade Rennais FC 1901": "Rennes",                     # Ligue 1
    "LAFC": "Los Angeles FC",                              # MLS
    "Dinamo Moscow": "Dynamo",                             # Russia
    # 27 Nov 2026 (six builds 22:15 to 04:13 UTC): Real Oviedo v RC Celta
    # Fortuna, LaLiga 2, 30 Nov, noFixture beside "Oviedo v Celta de Vigo II".
    "RC Celta Fortuna": "Celta de Vigo II",                # LaLiga 2
    # 10 Dec 2026 (08:27 UTC build): Viking FK v Hamarkameratene, 13 Dec,
    # noFixture beside "Viking v Ham-Kam" (the club's own short name).
    "Hamarkameratene": "Ham-Kam",                          # Eliteserien
    # 18 Dec 2026 (every build 12:55 to 16:13 UTC): football-data's Liga I
    # short forms (Romania reaches the board from football-data alone,
    # sources.FDX, since the 14 Dec next-round fix) noFixture beside
    # API-Football's full names: Univ. Craiova v Otelul (21 Dec, 78%,
    # Card-reachable) and UTA Arad v U. Cluj. The build's bulk match prices
    # both on its fuzzy score; the Card's exact match did not.
    "Univ. Craiova": "Universitatea Craiova",              # Liga I
    "U. Cluj": "Universitatea Cluj",                       # Liga I
}


def af_same(af_name, board_name):
    """same(), or the board name's API-Football spelling (AF_SPELLINGS)."""
    if same(af_name, board_name): return True
    alt = AF_SPELLINGS.get(board_name)
    if alt and same(af_name, alt): return True
    # 21 Nov 2026 (03:11 UTC build): Norwich City v Queens Park Rangers, a
    # Championship leg, noFixture beside "Norwich v QPR". API-Football's short
    # forms are football-data's (QPR, Wolves, Sheffield Weds...), which
    # odds.ALIASES already spells out for the bulk match; the one-fixture
    # fallback now reads them too. Exact key only, and the other name and the
    # kick-off must still agree.
    import odds as O
    full = O.ALIASES.get((af_name or "").strip())
    if full and same(full, board_name): return True
    # 23 Nov 2026 (02:41 UTC build): CA Mineiro v SC Corinthians Paulista,
    # Brazil's Serie A, noFixture beside "Atletico-MG v Corinthians". The
    # build's own club normaliser (sources._norm, aliases then cities) already
    # reduces both to "mineiro", as it does CA Paranaense and Athletico-PR, and
    # the bulk match (odds.name_sim) reads it; the one-fixture fallback now
    # does too. Exact equality of the normalised form only, never a fuzzy
    # score, and a name that reduces to a bare city never counts.
    import sources as S
    na, nb = S._norm(af_name or ""), S._norm(board_name or "")
    if bool(na) and na == nb and not S._bare_place(na): return True
    # 16 Dec 2026 (03:14 UTC build): Brighton & Hove Albion v Chelsea, Women's
    # Super League, noFixture beside "Brighton W v Chelsea W". API-Football
    # marks a women's side with a trailing " W"; "Chelsea W" already read as
    # Chelsea (one name inside the other), "Brighton W" and "Tottenham W" did
    # not. The suffix is dropped and the same reads asked again; the other
    # name and the kick-off must still agree, as before.
    base = _women_base(af_name)
    return bool(base) and af_same(base, board_name)


def _women_base(name):
    """API-Football's women's spelling without its " W" ("Brighton W" ->
    "Brighton"), else None. Only the exact trailing token, never a W inside
    a name."""
    n = (name or "").strip()
    if n.endswith(" W") and len(n) > 2:
        return n[:-2].strip() or None
    return None

def _next_day(d):
    from datetime import date as _date
    return (_date.fromisoformat(d) + timedelta(days=1)).isoformat()


NEAR_KEEP = 3


def nofix_near(l, teams):
    """The day's API-Football fixtures sharing one of a noFixture leg's names,
    closest spelling first, NEAR_KEEP of them, each with its kick-off.
    9 Dec 2026: the list had been sorted by name and cut at three, so
    Saint Johnstone v Rangers showed "Bo'ness United v Berwick Rangers",
    "Ordino v Ranger's" and "Sirens v Zebbug Rangers" (same() reads a name
    inside a longer one) and a fixture of Rangers itself would have sorted
    out of sight. Ranked by the better of the two names' likeness to the
    board's (norm(), SequenceMatcher), then by name."""
    def like(x, y):
        x, y = norm(x), norm(y)
        return SequenceMatcher(None, x, y).ratio() if x and y else 0.0
    found = []
    for h, a, ft in teams.values():
        if af_same(h, l["home"]) or af_same(a, l["away"]):
            score = max(like(h, l["home"]) if af_same(h, l["home"]) else 0.0,
                        like(a, l["away"]) if af_same(a, l["away"]) else 0.0)
            found.append((-score, f"{h} v {a}" + (f" {ft.strftime('%H:%M')}" if ft else "")))
    return [n for _, n in sorted(found)[:NEAR_KEEP]]


def card_reach(l):
    """True when a football leg could reach the Card once priced: the model
    at CARD_FAIR_MIN or over, in a league the Card takes, clean of the Daily
    List's blind spots. A price test only, so it decides nothing on the Card
    (card_fault and model_fault still do)."""
    # 20 Nov 2026: the league test is the live Card's own (card_fault's), so
    # under CARD_CORE_ONLY (rule 14) a wider-league leg no longer takes a
    # capped call ahead of a list pick the Card could never use.
    league = core_league if CARD_CORE_ONLY else card_league
    return (l.get("sport") == "football" and (l.get("pModel") or 0) >= CARD_FAIR_MIN
            and league(l.get("code")) and l.get("why", None) in CLEAN_WHY)

def call_order(l):
    """The order price_football spends its capped per-fixture calls in
    (19 Nov 2026): Card-reachable legs, then list and reserve picks, then the
    rest; within each, the nearest day, then the strongest pick."""
    tier = 0 if card_reach(l) else 1 if (l.get("list") or l.get("reserve")) else 2
    return (tier, l.get("date") or "", -(l.get("pModel") or 0))

def comp_label(l):
    """A football leg's competition for the price reports, with its country
    (20 Nov 2026): "Premier League" is the name of a dozen leagues (England,
    Russia, Kuwait, Uganda, Hong Kong...), and the 19 Nov builds' "noOdds
    (Premier League 12)" read as England's when only 5 were, none a Card leg."""
    c = l.get("comp") or l.get("code") or "?"
    return f"{c} ({l['country']})" if l.get("country") else c


# 23 Nov 2026: a Card-reachable leg still unpriced this close to its start
# is one a missing price can cost the Card; further out, API-Football has
# usually not opened the market yet (claude/card-unpriced-near-2026-11-23.md).
CARD_UNPRICED_NEAR_H = 24


def _hours_to(l, now):
    """Hours from `now` to a leg's start, None without a start time."""
    try:
        w = datetime.fromisoformat(str(l["when"]).replace("Z", "+00:00"))
    except (KeyError, TypeError, ValueError):
        return None
    if w.tzinfo is None: w = w.replace(tzinfo=timezone.utc)
    return (w - now).total_seconds() / 3600


def card_unpriced(L, keep=None, now=None):
    """Football legs the Card could take once priced (card_reach) that no
    source priced this build, nearest first (20 Nov 2026). The one price
    gap that can cost the Card a group; the rest of "football unpriced" is
    legs it would never take. With `now`, each named leg carries its hours
    to the start (23 Nov 2026)."""
    keep = NOFIXTURE_KEEP if keep is None else keep
    out = [l for l in L if card_reach(l) and not l.get("odds")]
    out.sort(key=lambda l: (l.get("date") or "", -(l.get("pModel") or 0)))
    named = []
    for l in out[:keep]:
        m = {"date": l.get("date"), "comp": comp_label(l), "home": l.get("home"), "away": l.get("away"),
             "pModel": round(l.get("pModel") or 0, 3)}
        h = _hours_to(l, now) if now else None
        if h is not None: m["hours"] = round(h, 1)
        named.append(m)
    return len(out), named


def card_unpriced_near(L, now, hours=None):
    """Card-reachable football legs no source priced that start within
    `hours` (CARD_UNPRICED_NEAR_H) and have not started (23 Nov 2026). The
    20 Nov note's trigger for building a second football price source reads
    this count: the week to 23 Nov named core legs two and three days out on
    every build, and each was priced by API-Football before its start."""
    hours = CARD_UNPRICED_NEAR_H if hours is None else hours
    n = 0
    for l in L:
        if card_reach(l) and not l.get("odds"):
            h = _hours_to(l, now)
            if h is not None and 0 <= h <= hours: n += 1
    return n


def card_reach_other(l):
    """True when a leg of a sport other than football could reach the Card
    once priced (3 Dec 2026): a sport the Card takes (not CARD_SPORTS_OFF),
    the model at that sport's floor (CARD_SPORT_MIN, else CARD_FAIR_MIN). A
    price test only, as card_reach is for football; model_fault decides."""
    s = l.get("sport")
    if not s or s == "football" or s in CARD_SPORTS_OFF: return False
    return (l.get("pModel") or 0) >= CARD_SPORT_MIN.get(s, CARD_FAIR_MIN)


def card_unpriced_other(L, now, keep=None, hours=None):
    """The other sports' Card-reachable legs no source priced, after every
    source (3 Dec 2026): tennis and rugby went to estimates on a third of
    their 75%+ / 60%+ legs from 19 Nov to 3 Dec (Top 14, URC and Premiership
    weekends among them) and the build log said nothing, as "football Card
    unpriced" counts football alone. Started legs are left out. Each named
    leg says whether The Odds API's UK slate was read for it (`uk`: listed
    nowhere there) or never asked (no key mapped, or the day's cap spent)."""
    keep = NOFIXTURE_KEEP if keep is None else keep
    hours = CARD_UNPRICED_NEAR_H if hours is None else hours
    out = []
    for l in L:
        if l.get("odds") or not card_reach_other(l): continue
        h = _hours_to(l, now)
        if h is not None and h < 0: continue
        out.append((l, h))
    out.sort(key=lambda x: (x[0].get("when") or x[0].get("date") or "9", -(x[0].get("pModel") or 0)))
    by = Counter(l["sport"] for l, _ in out)
    named = []
    for l, h in out[:keep]:
        names = l.get("players") or [l.get("home"), l.get("away")]
        m = {"sport": l["sport"], "comp": l.get("comp") or l.get("tournament") or "?",
             "event": " v ".join(str(n) for n in names if n), "pModel": round(l.get("pModel") or 0, 3),
             "uk": bool(l.get("ukChecked"))}
        if l.get("ukSlate"): m["ukSlate"] = l["ukSlate"]   # 20 Dec 2026: listed / noPrice / notListed
        if h is not None: m["hours"] = round(h, 1)
        named.append(m)
    return {"cardUnpriced": len(out), "near": sum(1 for _, h in out if h is not None and h <= hours),
            "bySport": dict(sorted(by.items())), "legs": named}


def price_football(L, dates, report):
    """API-Football prices for the football legs.

    Until 6 Oct 2026 this paged through /odds?date= for every date, ten
    fixtures a page and up to 60 pages, to price twenty-odd legs. Now the legs
    are matched to fixtures first, from the day pool the build already holds
    (sources._af_day, no call when cached), and only those fixtures are
    priced, one call each, cached for ODDS_TTL."""
    key = os.environ.get("API_FOOTBALL_KEY")
    fb = [l for l in L if l["sport"] == "football"]
    if not key or not fb:
        report["football"] = "no key" if not key else "no legs"; return
    sys.path.insert(0, HERE)
    import sources as S
    from datetime import date as _date
    S.af_priority()   # the free tier's reserve is for these calls (2 Dec 2026)
    calls, matched = 0, 0
    miss = Counter()      # 14 Nov 2026: why a football leg stayed unpriced
    miss_comps = defaultdict(Counter)
    # 19 Nov 2026: the 18 Nov builds counted noFixture 11 (Serie A 5) with no
    # names, so a spelling for LIVE_NAMES could not be told from a fixture
    # API-Football does not list without the paid feed. Each noFixture leg is
    # now named with the day's fixtures sharing one of its names (`near`).
    nofix, moved_legs, timed, kick = [], [], [], []
    beyond = {}           # API-Football's day after the window, read only for a noFixture leg on its last day
    def _miss(l, why):
        miss[why] += 1
        miss_comps[why][comp_label(l)] += 1
    # 22 Oct 2026: the build now reads every API-Football price by date
    # (odds.af_odds_day, cached); a leg found there costs no call. The
    # one-fixture call stays as the fallback for anything it missed.
    import odds as O
    try:
        bulk = O.af_prices({_date.fromisoformat(d) for d in dates})
    except Exception as e:
        bulk = {}
        report.setdefault("errors", []).append(f"bulk odds: {type(e).__name__}")
    pools, tbd = {}, set()
    for d in sorted(dates):
        try:
            fx = S._af_day(_date.fromisoformat(d))
        except Exception as e:
            report.setdefault("errors", []).append(f"fixtures {d}: {type(e).__name__}"); continue
        pools[d] = {f["fixture"]["id"]: (f["teams"]["home"]["name"], f["teams"]["away"]["name"], parse(f["fixture"]["date"]))
                    for f in fx}
        # API-Football's "TBD" (time to be defined) fixtures carry a stand-in time
        tbd.update(f["fixture"]["id"] for f in fx if ((f["fixture"].get("status") or {}).get("short")) == "TBD")
    # 19 Nov 2026: the per-fixture calls for mid-priced legs stop at
    # FB_CALLS_MULT a build, and until now went in board order, so a 62%
    # Premier League pick the Card could take was "capped" behind 45% picks in
    # the Oberliga (the 11:05 UTC build: capped 97, Premier League 5). Legs the
    # Card can reach go first, then list and reserve picks, then the rest, each
    # nearest day first and strongest first (`call_order`). Same calls, same
    # cap; only who gets them changes.
    for l in sorted((l for l in fb if l["date"] in pools), key=call_order):
        d = l["date"]
        teams = pools[d]
        if l.get("odds"): continue
        t = parse(l["when"])
        fid = next((fid for fid, (h, a, ft) in teams.items()
                    if not (t and ft and abs((t - ft).total_seconds()) > 5400)
                    and af_same(h, l["home"]) and af_same(a, l["away"])), None)
        if fid is None:
            # both names found but the kick-offs 90+ minutes apart (a moved
            # fixture) reads differently from a name API-Football spells
            # another way or a fixture it does not list at all
            named = any(af_same(h, l["home"]) and af_same(a, l["away"]) for h, a, _ in teams.values())
            # 19 Nov 2026: the first named read had Liverpool v Manchester
            # United and Brazil's Serie A under noFixture with no fixture
            # near on the board's date: API-Football lists them on another
            # day in the window (a fixture the board's source dates wrong).
            # Counted as `moved`, never priced: the board's date is wrong.
            moved = None if named else next(
                (od for od in sorted(pools) if od != d
                 and any(af_same(h, l["home"]) and af_same(a, l["away"]) for h, a, _ in pools[od].values())), None)
            # 9 Dec 2026: Saint Johnstone v Rangers (Premiership, 12 Dec, the
            # window's last day) read noFixture with no fixture of either club
            # in `near`: a weekend game moved a day by TV picks past the
            # window's end can only be `moved` if the day after is read too.
            # Read once a build, only for such a leg, from the cached day file.
            if not named and not moved and d == max(pools):
                od = _next_day(d)
                if od not in beyond:
                    try:
                        fx_ = S._af_day(_date.fromisoformat(od))
                        beyond[od] = {f["fixture"]["id"]: (f["teams"]["home"]["name"], f["teams"]["away"]["name"],
                                                           parse(f["fixture"]["date"])) for f in fx_}
                    except Exception as e:
                        beyond[od] = {}
                        report.setdefault("errors", []).append(f"fixtures {od}: {type(e).__name__}")
                if any(af_same(h, l["home"]) and af_same(a, l["away"]) for h, a, _ in beyond[od].values()):
                    moved = od
            _miss(l, "kickoff" if named else "moved" if moved else "noFixture")
            # 20 Nov 2026: `kickoff` legs named with both times, as noFixture
            # legs are, so a league whose board times are nominal (as the
            # Premier League's were, sources.AF_RETIME) shows by name.
            if named and len(kick) < NOFIXTURE_KEEP:
                kick.append({"date": d, "comp": comp_label(l), "home": l["home"], "away": l["away"],
                             "board": (l.get("when") or "")[11:16] or None,
                             "af": sorted({iso(ft)[11:16] for h, a, ft in teams.values()
                                           if ft and af_same(h, l["home"]) and af_same(a, l["away"])}),
                             "card": card_reach(l)})
            if moved and len(moved_legs) < NOFIXTURE_KEEP:
                moved_legs.append({"date": d, "afDate": moved, "comp": l.get("comp") or l.get("code"),
                                   "home": l["home"], "away": l["away"]})
            if not named and not moved and len(nofix) < NOFIXTURE_KEEP:
                nofix.append({"date": d, "comp": l.get("comp") or l.get("code"), "home": l["home"], "away": l["away"],
                              "near": nofix_near(l, teams)})
            continue
        # 19 Nov 2026: La Liga, the Süper Lig and Brazil's Serie A reach the
        # board with no kick-off time (openfootball's round dates), and a leg
        # with no `when` never counts as started, so a Card group holding one
        # stayed open, and the leg in the pool, past its real start. A leg
        # matched here on both names and the board's date takes API-Football's
        # kick-off. The board row itself is not changed.
        if not l.get("when") and teams[fid][2] and fid not in tbd:
            l["when"], l["whenSrc"] = iso(teams[fid][2]), "API-Football"
            timed.append(f"{l['home']} v {l['away']}")
        row = bulk.get(str(fid))
        if row:
            i = 0 if l["side"] == "h" else 2
            l.update(odds=round(row["avg"][i], 2), best=round(row["max"][i], 2), books=row["books"],
                     opp=round(row["avg"][2 - i], 2), draw=round(row["avg"][1], 2),
                     bestBook=(row.get("maxBook") or [None, None, None])[i],
                     bookOdds=(row.get("ukBooks") or [{}, {}, {}])[i],
                     margin=margin_of(row["avg"]), pricedAt=read_at(O._af_odds_path(_date.fromisoformat(d))),
                     src="API-Football, average of " + (f"{row['books']} bookmakers" if row["books"] != 1 else "1 bookmaker"))
            matched += 1; continue
        # 11 Nov 2026 (Douglas: "odds for all games"): a mid-priced leg the
        # bulk day prices missed now gets its own call too, up to
        # FB_CALLS_MULT a build (API-Football Pro: 7,500 a day, about 3,300
        # left after the build on 11 Nov). Before, it stayed an estimate.
        if l.get("multOnly") and calls >= FB_CALLS_MULT:
            _miss(l, "capped"); continue
        try:
            items, n = _odds_for(fid, key, S.AF_CACHE_DIR); calls += n
        except Exception as e:
            report.setdefault("errors", []).append(f"odds {fid}: {type(e).__name__}")
            _miss(l, "error"); continue
        prices = {"Home": [], "Away": [], "Draw": []}
        books = set(); top = {}    # best price per side among UK-licensed books (odds.UK_BOOKS)
        uk_px = {"Home": {}, "Away": {}, "Draw": {}}   # 29 Oct 2026: every UK book's price, by side
        for item in items:
            for b in item.get("bookmakers") or []:
                uk = O.uk_book(b.get("name"))
                for bet in b.get("bets") or []:
                    if bet.get("id") != 1: continue
                    for v in bet.get("values") or []:
                        try:
                            o = float(v["odd"]); prices[v["value"]].append(o); books.add(b.get("name"))
                            if uk and o > top.get(v["value"], (0, None))[0]: top[v["value"]] = (o, b.get("name"))
                            if uk: uk_px[v["value"]][O.uk_name(b.get("name"))] = round(o, 2)
                        except (KeyError, ValueError): pass
        books = sorted(books)
        side = prices["Home" if l["side"] == "h" else "Away"]
        if side:
            avg = [sum(v) / len(v) for v in prices.values() if v]
            mean = sum(side) / len(side)
            uk_top = top.get("Home" if l["side"] == "h" else "Away", (0, None))
            other = prices["Away" if l["side"] == "h" else "Home"]
            l.update(odds=round(mean, 2), best=round(uk_top[0] if uk_top[1] else mean, 2), books=len(books),
                     opp=round(sum(other) / len(other), 2) if other else None,
                     draw=round(sum(prices["Draw"]) / len(prices["Draw"]), 2) if prices["Draw"] else None,
                     bestBook=uk_top[1], bookOdds=uk_px["Home" if l["side"] == "h" else "Away"], pricedAt=read_at(os.path.join(S.AF_CACHE_DIR, f"odds-{fid}.json")),
                     margin=margin_of(avg) if len(avg) == 3 else None,
                     src="API-Football, average of " + (f"{len(books)} bookmakers" if len(books) != 1 else books[0]))
            matched += 1
        else:
            _miss(l, "noOdds")
    report["football"] = {"calls": calls, "matched": matched, "legs": len(fb)}
    if miss:
        report["football"]["miss"] = dict(miss)
        report["football"]["missComps"] = {w: c.most_common(5) for w, c in miss_comps.items()}
    if nofix:
        report["football"]["noFixture"] = nofix
    if moved_legs:
        report["football"]["moved"] = moved_legs
    if kick:
        report["football"]["kickoff"] = kick
    if timed:
        report["football"]["timed"] = len(timed)

def american(x):
    try: x = float(str(x).replace("+", ""))
    except ValueError: return None
    return round(1 + (x / 100 if x > 0 else 100 / -x), 2) if x else None

def price_espn(L, dates, report):
    out = {}
    for sport, path in ESPN_PATH.items():
        want = {str(l.get("id")): l for l in L if l["sport"] == sport}
        if not want: continue
        n = 0
        for d in sorted(dates):
            try: sb = get(f"{ESPN}/{path}/scoreboard?dates={d.replace('-', '')}&limit=400{ESPN_Q.get(sport, '')}")
            except Exception as e:
                report.setdefault("errors", []).append(f"espn {sport} {d}: {type(e).__name__}"); continue
            for ev in sb.get("events") or []:
                l = want.get(str(ev.get("id")))
                if not l or l.get("odds"): continue
                comp = (ev.get("competitions") or [{}])[0]
                o = (comp.get("odds") or [None])[0]
                if not o: continue
                home = next((c["team"]["displayName"] for c in comp.get("competitors", []) if c.get("homeAway") == "home"), "")
                side = "home" if same(home, l["pick"]) else "away"
                ml = (o.get("moneyline") or {}).get(side) or {}
                dec = american((ml.get("close") or ml.get("open") or {}).get("odds") or (o.get(f"{side}TeamOdds") or {}).get("moneyLine"))
                if dec and dec > 1:
                    l.update(odds=dec, margin=margin_of([espn_ml(o, "home"), espn_ml(o, "away")]),
                             opp=espn_ml(o, "away" if side == "home" else "home"),
                             src=f"ESPN, {o.get('provider', {}).get('name', 'bookmaker')} moneyline"); n += 1
        out[sport] = {"matched": n, "legs": len(want)}
    report["espn"] = out

def margin_of(decs):
    """A book's margin from every outcome's decimal price (1.05 = 5%), or None."""
    decs = [d for d in decs if d and d > 1]
    return round(sum(1 / d for d in decs), 4) if len(decs) >= 2 else None

def espn_ml(o, side):
    """Decimal price for 'home' or 'away' from an ESPN odds block, or None."""
    ml = (o.get("moneyline") or {}).get(side) or {}
    return american((ml.get("close") or ml.get("open") or {}).get("odds") or (o.get(f"{side}TeamOdds") or {}).get("moneyLine"))

def price_espn_soccer(L, dates, report):
    """Second football source: ESPN soccer scoreboards (DraftKings three-way
    moneyline), for legs API-Football did not price. ESPN's dates= is a US
    Eastern day, so each UK date also asks for the day before. Matched on the
    competition's ESPN slug, kick-off within 90 minutes and both team names."""
    from sources import ESPN_SLUGS
    want = [l for l in L if l["sport"] == "football" and not l.get("odds") and l.get("code") in ESPN_SLUGS
            and not l.get("multOnly")]
    if not want:
        report["espn_soccer"] = {"matched": 0, "legs": 0}; return
    calls, matched = 0, 0
    for slug in sorted({s for l in want for s in ESPN_SLUGS[l["code"]]}):
        mine = [l for l in want if slug in ESPN_SLUGS[l["code"]]]
        days = set()
        for l in mine:
            d = datetime.fromisoformat(l["date"])
            days |= {d, d - timedelta(days=1)}
        for d in sorted(days):
            try:
                sb = get(f"{ESPN}/soccer/{slug}/scoreboard?dates={d.strftime('%Y%m%d')}"); calls += 1
            except Exception as e:
                report.setdefault("errors", []).append(f"espn soccer {slug} {d.date()}: {type(e).__name__}"); continue
            for ev in sb.get("events") or []:
                comp = (ev.get("competitions") or [{}])[0]
                o = (comp.get("odds") or [None])[0]
                if not o: continue
                cs = {c.get("homeAway"): c.get("team", {}).get("displayName", "") for c in comp.get("competitors", [])}
                ft = parse(ev.get("date"))
                for l in mine:
                    if l.get("odds"): continue
                    t = parse(l["when"])
                    if t and ft and abs((t - ft).total_seconds()) > 5400: continue
                    if not (same(cs.get("home"), l["home"]) and same(cs.get("away"), l["away"])): continue
                    dec = espn_ml(o, "home" if l["side"] == "h" else "away")
                    if dec and dec > 1:
                        draw = american(((o.get("drawOdds") or {}).get("moneyLine")))
                        l.update(odds=dec, margin=margin_of([espn_ml(o, "home"), espn_ml(o, "away"), draw]) if draw else None,
                                 opp=espn_ml(o, "away" if l["side"] == "h" else "home"), draw=draw,
                                 src=f"ESPN, {o.get('provider', {}).get('name', 'bookmaker')} moneyline"); matched += 1
    report["espn_soccer"] = {"calls": calls, "matched": matched, "legs": len(want)}

# ---------- The Odds API (optional, last) ----------
ODDS_API = "https://api.the-odds-api.com/v4/sports"
ODDS_API_DAY = 15      # credits a UK day: 15 x 31 = 465, inside the free 500
ODDS_API_MONTH = 480   # and never past this in a calendar month (UTC)
ODDS_API_FLOOR = 20    # stop when the API says fewer than this are left
# 11 Nov 2026, Douglas: "We need to get a grip on odds for all games". The
# caps above suit the free 500 a month. When the API reports more credits left
# than the free plan could hold (a paid plan), the day's allowance becomes an
# even share of what is left over the days left in the month, so an upgrade
# needs no code change. `odds_api_caps` is the one place that decides.
ODDS_API_FREE = 500
def odds_api_caps(led, now, list_books=False):
    """(day cap, month cap) for this build from the ledger's last `left`."""
    import calendar
    left = led.get("left")
    if left is None or left <= ODDS_API_FREE:
        return (LIST_BOOK_DAY if list_books else ODDS_API_DAY), ODDS_API_MONTH
    days_left = calendar.monthrange(now.year, now.month)[1] - now.day + 1
    share = max(ODDS_API_DAY, int((left - ODDS_API_FLOOR) / max(1, days_left)))
    used = led.get("days", {}).get(now.astimezone(ZoneInfo("Europe/London")).date().isoformat(), 0)
    return (share * 3 // 5 if list_books else share), used + left
ODDS_API_TTL = 4 * 3600   # a sport's odds are re-read at most every 4 hours
ODDS_RUGBY = {"Premiership": ("premiership",), "URC": ("united rugby", "urc"), "Top 14": ("top 14",),
              "Test match": ("international", "test", "autumn nations", "rugby championship", "six nations")}
# 10 Nov 2026 (Douglas: "I search for a lot of those games and they are not on
# William Hill"). Daily List picks are mostly 1.01-1.15 favourites that no
# card rule wants priced, and college basketball (most of the list on a busy
# night) comes only from ESPN, whose DraftKings line carries no UK book and is
# missing for big mismatches. So every list pick is sent to The Odds API's UK
# region for its books alone (`price_odds_api(list_books=True)`), display only:
# the list never sees a price (standing decision) and nothing about the leg's
# own price, fair chance or the Card changes. One credit prices a whole sport's
# slate, so the US sports cost a few credits a day, and the list pass only
# spends while the day's ledger is under LIST_BOOK_DAY, leaving the rest of
# ODDS_API_DAY to the Card's own passes on later builds.
LIST_BOOK_KEYS = {"nba": "basketball_nba", "ncaab": "basketball_ncaab", "wnba": "basketball_wnba",
                  "nfl": "americanfootball_nfl", "cfb": "americanfootball_ncaaf",
                  "nhl": "icehockey_nhl", "mlb": "baseball_mlb"}
LIST_BOOK_SPORTS = {"tennis", "rugby", "nrl"} | set(LIST_BOOK_KEYS)
LIST_BOOK_DAY = 9          # of ODDS_API_DAY (15): the list pass stops here
LIST_BOOK_TTL = 8 * 3600   # a US slate is re-read for the list at most every 8 hours
LIST_BOOK_FROM = "2026-11-10"   # the at-the-book record starts with the pass
LIST_BOOK_DAYS = 21        # days of per-pick marks kept for the page
# 1 Dec 2026: The Odds API's soccer keys for the Card's core leagues, the
# football fallback built when API-Football's plan lapsed (30 Nov) and the
# 23 Nov trigger read a core leg unpriced within 24h of its start
# (claude/odds-api-football-fallback-2026-12-01.md). Only legs card_reach
# admits, still unpriced after every other source, starting within
# CARD_UNPRICED_NEAR_H (`football_odds_wanted`); one credit a league slate,
# inside the same ledger and caps. A key the free /sports list does not show
# as active is never called, and an event is matched on both names and the
# kick-off, so a wrong key prices nothing. Prices never feed a model.
ODDS_API_FOOTBALL = {
    "en.1": "soccer_epl", "en.2": "soccer_efl_champ", "en.3": "soccer_england_league1",
    "en.4": "soccer_england_league2", "sco.1": "soccer_spl",
    "es.1": "soccer_spain_la_liga", "es.2": "soccer_spain_segunda_division",
    "de.1": "soccer_germany_bundesliga", "de.2": "soccer_germany_bundesliga2", "de.3": "soccer_germany_liga3",
    "it.1": "soccer_italy_serie_a", "it.2": "soccer_italy_serie_b",
    "fr.1": "soccer_france_ligue_one", "fr.2": "soccer_france_ligue_two",
    "nl.1": "soccer_netherlands_eredivisie", "pt.1": "soccer_portugal_primeira_liga",
    "be.1": "soccer_belgium_first_div", "tr.1": "soccer_turkey_super_league",
    "at.1": "soccer_austria_bundesliga", "gr.1": "soccer_greece_super_league",
    "ch.1": "soccer_switzerland_superleague", "dnk.1": "soccer_denmark_superliga",
    "nor.1": "soccer_norway_eliteserien", "swe.1": "soccer_sweden_allsvenskan",
    "pol.1": "soccer_poland_ekstraklasa", "fin.1": "soccer_finland_veikkausliiga",
    "irl.1": "soccer_league_of_ireland", "ru.1": "soccer_russia_premier_league",
    "br.1": "soccer_brazil_campeonato", "br.2": "soccer_brazil_serie_b",
    "ar.1": "soccer_argentina_primera_division", "cl.1": "soccer_chile_campeonato",
    "mx.1": "soccer_mexico_ligamx", "us.1": "soccer_usa_mls",
    "jp.1": "soccer_japan_j_league", "kr.1": "soccer_korea_kleague1", "cn.1": "soccer_china_superleague",
    "au.1": "soccer_australia_aleague", "sa.1": "soccer_saudi_arabia_pro_league",
}


# 1 Dec 2026 (evening): La Liga, the Süper Lig and Brazil's Serie A reach the
# board with no kick-off (sources.AF_UNTIMED) and took API-Football's; once its
# cached day files run out during a lapse, such a leg had no start time, so the
# fallback never asked for it and the Card refused it. An untimed leg dated
# from yesterday to UNTIMED_NEAR_DAYS ahead (UK) is asked for, matched on both
# names with a kick-off within UNTIMED_MATCH_DAYS of the board's date (a round
# date can be days off the real one, daylist.ROUND_DAYS), not under way, and
# takes The Odds API's kick-off (whenSrc), as the API-Football path does.
UNTIMED_NEAR_DAYS = 2
UNTIMED_MATCH_DAYS = 3


def football_odds_wanted(l, now):
    """A football leg the Odds API fallback may spend on: one the Card could
    take once priced (card_reach), unpriced, starting within
    CARD_UNPRICED_NEAR_H and not started (the 23 Nov trigger's own count),
    or with no kick-off at all and dated near today (UNTIMED_NEAR_DAYS),
    priced or not: a priced one takes only the kick-off."""
    if l.get("sport") != "football" or not card_reach(l): return False
    if not l.get("when"):
        try: d = datetime.fromisoformat(str(l.get("date"))).date()
        except ValueError: return False
        return -1 <= (d - now.astimezone(UK).date()).days <= UNTIMED_NEAR_DAYS
    if l.get("odds"): return False
    h = _hours_to(l, now)
    return h is not None and 0 <= h <= CARD_UNPRICED_NEAR_H


ODDS_STOP = {"atp", "wta", "open", "tennis", "the", "de", "di", "cup", "tournament", "international", "championships"}


def _words(s):
    return {w for w in norm(s).split() if len(w) > 2 and w not in ODDS_STOP}


def _odds_get(url):
    """(json, credits left or None)."""
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=40) as r:
        left = r.headers.get("x-requests-remaining")
        return json.loads(r.read()), (int(float(left)) if left not in (None, "") else None)


# 1 Dec 2026 (night): 70 of the 109 core leagues have no ODDS_API_FOOTBALL key,
# so while API-Football is lapsed their Card legs stay bare (the 16:48 build:
# Always Ready v Blooming, Bolivia, 65%, 26h out). Which of them The Odds API
# carries is not on file, so an unmapped league tries the active soccer keys
# that start with its country's slug and that no league here maps to: never
# a cup, an outright or (for a men's league) a women's key. One credit a key,
# inside the same caps; the event is still matched on both names and the
# kick-off, so a key for another division of the country prices nothing.
# The build log names every unmapped key (soccerKeys) so a session can map
# the ones that price.
ODDS_COUNTRY_SLUG = {"Czechia": ("czech",), "USA": ("usa",), "UAE": ("uae",),
                     "Bosnia": ("bosnia",), "Faroe Islands": ("faroe",),
                     "North Macedonia": ("north_macedonia", "macedonia")}
ODDS_KEY_SKIP = ("cup", "copa", "pokal", "coupe", "coppa", "taca", "beker", "winner", "playoff", "friendl", "super_cup")


def _country_keys(l, active):
    code = str(l.get("code") or "")
    if code in ODDS_API_FOOTBALL or not core_league(code): return []
    country = l.get("country")
    if not country:
        try:
            import engine as E
            country = (E.LEAGUES.get(code) or {}).get("country")
        except Exception:
            country = None
    if not country: return []
    slugs = ODDS_COUNTRY_SLUG.get(country) or (re.sub(r"[^a-z0-9]+", "_", country.lower()).strip("_"),)
    women = code.split(".")[-1].startswith("w")
    mapped = set(ODDS_API_FOOTBALL.values())
    out = []
    for sp in active:
        k = str(sp.get("key", ""))
        if k in mapped or sp.get("has_outrights") or any(w in k for w in ODDS_KEY_SKIP): continue
        if ("women" in k) != women: continue
        if any(k.startswith(f"soccer_{sl}_") for sl in slugs): out.append(k)
    return out


def _odds_keys(l, active, guess=True):
    """The Odds API sport keys that could price leg l, from the free /sports
    list. guess=False (10 Dec 2026) leaves out the fallbacks below (a core
    league's country keys, every union key), which are guesses: the keys a
    title or a mapping names for the leg's own competition."""
    out = []
    for sp in active:
        k, title = sp.get("key", ""), f"{sp.get('title', '')} {sp.get('description', '')}"
        if l["sport"] == "tennis":
            title += " " + k.replace("_", " ")   # the key often names the event when the title is only the tour
            tour = (l.get("tour") or "").lower()
            if tour and k.startswith(f"tennis_{tour}") and _words(l.get("tournament")) & _words(title):
                out.append(k)
        elif l["sport"] == "rugby":
            if k.startswith("rugbyunion") and any(w in title.lower() for w in ODDS_RUGBY.get(l.get("comp"), (norm(l.get("comp") or ""),))):
                out.append(k)
        elif l["sport"] == "nrl":
            if k == "rugbyleague_nrl": out.append(k)
        elif l["sport"] in LIST_BOOK_KEYS:
            if k == LIST_BOOK_KEYS[l["sport"]]: out.append(k)
        elif l["sport"] == "football":
            if k == ODDS_API_FOOTBALL.get(l.get("code")): out.append(k)
    # 1 Dec 2026 (night): a core league with no key of its own tries any
    # unmapped soccer key named for its country (_country_keys)
    if not guess: return out
    if l["sport"] == "football" and not out: out = _country_keys(l, active)
    # 21 Oct 2026: five URC and Top 14 legs (81-91%) went unpriced because no
    # key's title named their competition. When none does, try every active
    # union key: the event is still matched on both team names and kick-off,
    # so a wrong key prices nothing, and credits stay inside the day's cap.
    if l["sport"] == "rugby" and not out:
        out = [sp["key"] for sp in active if str(sp.get("key", "")).startswith("rugbyunion")]
    return out


# 20 Dec 2026: how an unpriced leg stood on the Odds API slate read for it
UK_SLATE_WORDS = {"noPrice": ": listed, no price yet", "notListed": ": not listed",
                  "listed": ": listed, priced at no UK book"}


def odds_api_slate(events):
    """What one Odds API slate held (20 Dec 2026): its games, those with an
    h2h price at any bookmaker, and the first and last start among the priced
    ones, so a slate that lists tomorrow's games before any UK book prices
    them can be told from one that does not list them."""
    priced = []
    for ev in events or []:
        if any(o.get("price") for b in ev.get("bookmakers") or [] for m in b.get("markets") or []
               if m.get("key") == "h2h" for o in m.get("outcomes") or []):
            ct = parse(ev.get("commence_time"))
            if ct: priced.append(ct)
    out = {"games": len(events or []), "priced": len(priced)}
    if priced:
        out["pricedFrom"], out["pricedTo"] = iso(min(priced)), iso(max(priced))
    return out


def odds_api_slate_line(rep, keys=None):
    """The build log's "Odds API slates:" line: each slate read this build,
    games and priced games, with the last priced start (None when nothing was
    read). `keys` limits it to those slates."""
    sl = (rep or {}).get("slates") if isinstance(rep, dict) else None
    if not sl: return None
    bits = []
    for k, s in sorted(sl.items()):
        if keys is not None and k not in keys: continue
        b = f"{k} {s['priced']} of {s['games']} priced"
        if s.get("pricedTo"): b += f" to {s['pricedTo'][5:16].replace('T', ' ')}"
        bits.append(b)
    return ("  Odds API slates: " + "; ".join(bits))[:1500] if bits else None


def list_books_wanted(l):
    """A Daily List pick with no UK bookmaker's price yet, in a sport The Odds
    API's UK region carries (10 Nov 2026). Priced or estimated alike: a 98%
    favourite is usually an estimate because the US line skips it, and that is
    exactly the pick whose UK availability is in question."""
    return bool(l.get("list") and not l.get("bookOdds") and l.get("sport") in LIST_BOOK_SPORTS
                and (l.get("players") or (l.get("home") and l.get("away"))))


OAF_MISS_KEEP = 12


OAF_ONE_NAME_H = 6


def _oaf_same_slot(l, t, ct):
    """True when an event sharing one of leg `l`'s names starts where the
    leg's game would (13 Dec 2026): within OAF_ONE_NAME_H hours of a timed
    leg, or UNTIMED_MATCH_DAYS days of an untimed leg's date. The 13 Dec
    builds named Celtic v Hibernian "oneName" beside Hibernian v St
    Johnstone on the 19th, the club's next fixture, which no spelling can
    fix; such an event is still listed under `near`, the leg read
    "notListed". Without a start on either side it counts, as before."""
    if ct is None: return True
    if t is not None: return abs((t - ct).total_seconds()) <= OAF_ONE_NAME_H * 3600
    try: bd = datetime.strptime(str(l.get("date"))[:10], "%Y-%m-%d").date()
    except ValueError: return True
    return abs((ct.astimezone(UK).date() - bd).days) <= UNTIMED_MATCH_DAYS


def _oaf_miss(l, events, t, key, hit):
    """Why The Odds API's football slate `key`, read for Card leg `l`, left it
    unpriced (12 Dec 2026): "noPrice" when the game was matched but no book
    priced the pick (the pick's name not among the outcomes, or no h2h
    market), "kickoff" when both names matched an event more than 6 hours
    from the board's start (or outside UNTIMED_MATCH_DAYS for an untimed leg),
    "oneName" when an event at the leg's slot shares only one of its names
    (a spelling; _oaf_same_slot, 13 Dec 2026), else
    "notListed". Up to four events beside it, those sharing a name first,
    then those starting within the hour, as "Home v Away DD HH:MM"."""
    named_, timed_, why = [], [], "notListed"
    for ev in events or []:
        h, a = ev.get("home_team", ""), ev.get("away_team", "")
        ct = parse(ev.get("commence_time"))
        both = as_same(h, l["home"]) and as_same(a, l["away"]) or as_same(h, l["away"]) and as_same(a, l["home"])
        one = any(as_same(x, y) for x in (h, a) for y in (l["home"], l["away"]))
        txt = f"{h} v {a}" + (f" {ct.strftime('%d %H:%M')}" if ct else "")
        if both and why == "notListed": why = "kickoff"
        elif one and why == "notListed" and _oaf_same_slot(l, t, ct): why = "oneName"
        if one: named_.append(txt)
        elif t and ct and abs((t - ct).total_seconds()) <= 3600: timed_.append(txt)
    if hit: why = "noPrice"
    return {"comp": comp_label(l), "event": f"{l['home']} v {l['away']}", "when": l.get("when") or l.get("date"),
            "pModel": round(l.get("pModel") or 0, 3), "key": key, "why": why, "events": len(events or []),
            "near": (named_ + timed_)[:4]}


def oaf_miss_line(r):
    """The build log's "Odds API football noGame:" line, or None."""
    if not isinstance(r, dict) or not r.get("noGame"): return None
    return ("  Odds API football noGame: " + "; ".join(
        f"{m['comp']}: {m['event']} ({round(m['pModel'] * 100)}%, {m['key']} {m['events']} event(s), {m['why']}"
        + (f"; near: {', '.join(m['near'])}" if m["near"] else "") + ")" for m in r["noGame"]))[:2000]


def price_odds_api(L, dates, report, cache_dir=None, now=None, fetch=None, books_only=False, list_books=False,
                   football=False):
    import odds as _O
    """UK bookmaker match odds from The Odds API for legs nothing else priced.

    Only with ODDS_API_KEY. The /sports list is free; each sport key's odds
    (regions=uk, markets=h2h) cost one credit, so a key is fetched only when an
    unpriced leg needs it, cached on disk for ODDS_API_TTL (.afcache, kept
    between builds), most-needed first, inside a ledger of ODDS_API_DAY credits
    a UK day and ODDS_API_MONTH a month, and never once the API reports fewer
    than ODDS_API_FLOOR left. Prices never feed a model."""
    key = os.environ.get("ODDS_API_KEY")
    # 9 Nov 2026 (Douglas: spend the allowance on the right legs): a tennis
    # match is priced only when it could reach the Card (model at
    # CARD_SPORT_MIN) or is on the Daily List; the rest never needed a price.
    # 11 Nov 2026 (Douglas: "odds for all games"): a sport key's slate costs
    # one credit however many of its games are wanted, so every unpriced tennis
    # match and every US game nothing else priced (ESPN skips big mismatches)
    # is now asked for, Daily List and Card-grade legs first.
    want = [l for l in L if not l.get("odds") and (l["sport"] in ("tennis", "rugby", "nrl") or l["sport"] in LIST_BOOK_KEYS)]
    # 9 Nov 2026: books_only adds every UK book's price (bookOdds) to tennis
    # and rugby legs priced by Pinnacle alone, nothing else (books_wanted)
    if books_only: want = [l for l in L if books_wanted(l, {"tennis", "rugby", "nrl"})]
    # 10 Nov 2026: list_books adds bookOdds (display only) to Daily List picks
    if list_books: books_only = True; want = [l for l in L if list_books_wanted(l)]
    now = now or datetime.now(timezone.utc)
    # 1 Dec 2026: football alone, the fallback for Card legs (ODDS_API_FOOTBALL)
    if football: want = [l for l in L if football_odds_wanted(l, now)]
    ttl = LIST_BOOK_TTL if list_books else ODDS_API_TTL
    rkey = "oddsApiList" if list_books else "oddsApiBooks" if books_only else "oddsApiFootball" if football else "oddsApi"
    if not key or not want:
        report[rkey] = "no key" if not key else "no legs"; return
    fetch = fetch or _odds_get
    if cache_dir is None:
        sys.path.insert(0, HERE)
        import sources as S
        cache_dir = S.AF_CACHE_DIR
    os.makedirs(cache_dir, exist_ok=True)
    led_path = os.path.join(cache_dir, "oddsapi-ledger.json")
    try: led = json.load(open(led_path))
    except (OSError, ValueError): led = {}
    day = now.astimezone(ZoneInfo("Europe/London")).date().isoformat(); month = now.strftime("%Y-%m")
    if led.get("month") != month: led = {"month": month, "used": 0, "days": {}, "left": led.get("left") if (led.get("left") or 0) > ODDS_API_FREE else None}
    day_cap, month_cap = odds_api_caps(led, now, list_books)
    rep = {"calls": 0, "cached": 0, "matched": 0, "legs": len(want), "skipped": []}

    def cached(name, ttl):
        path = os.path.join(cache_dir, f"oddsapi-{name}.json")
        try:
            if time.time() - os.path.getmtime(path) < ttl: return json.load(open(path))
        except (OSError, ValueError): pass
        return None

    def keep(name, data):
        with open(os.path.join(cache_dir, f"oddsapi-{name}.json"), "w") as f: json.dump(data, f)

    # 10 Dec 2026: the Champions Cup and Challenge Cup have no key, so every
    # unpriced rugby leg fell back to every active union key, in December the
    # Six Nations alone, and one credit a key every ODDS_API_TTL was spent on
    # a slate that could not list the game (the 10 Dec 16:52 UTC build: 12 of
    # the day's 15 credits used, the list's UK-books pass starved at its cap
    # of 9). A key reached only by a guess is now first read from its event
    # list, which costs no credit, and bought only when one of its events
    # names both sides of one of its legs. An event list that cannot be read
    # leaves the old behaviour (the credit is spent).
    def _guess_listed(k, legs):
        evs = cached(f"events-{k}", ttl)
        if evs is None:
            try:
                evs, left_ = fetch(f"{ODDS_API}/{k}/events?apiKey={key}")
            except Exception as e:
                report.setdefault("errors", []).append(f"odds api {k} events: {type(e).__name__}"); return True
            if not isinstance(evs, list): return True
            keep(f"events-{k}", evs); rep["eventCalls"] = rep.get("eventCalls", 0) + 1
            if left_ is not None: led["left"] = left_
        for l in legs:
            names = [x for x in (l.get("players") or [l.get("home"), l.get("away")]) if x]
            for ev in evs:
                h, a = ev.get("home_team", ""), ev.get("away_team", "")
                if any(as_same(h, x) for x in names) and any(as_same(a, x) for x in names): return True
        return False

    sports = cached("sports", 12 * 3600)
    if sports is None:
        try: sports, _ = fetch(f"{ODDS_API}?apiKey={key}"); keep("sports", sports)
        except Exception as e:
            report[rkey] = dict(rep, error=type(e).__name__); return
    active = [s for s in sports if s.get("active")]
    need, guessed = {}, {}
    for l in want:
        own = set(_odds_keys(l, active, guess=False))
        for k in _odds_keys(l, active):
            need.setdefault(k, []).append(l)
            if k not in own: guessed.setdefault(k, []).append(l)
    # Why a tennis tournament finds no key (19 Oct: Almaty, European Open, Japan Open): the
    # free /sports list is logged so --probe shows what the API carries and what matched nothing.
    rep["tennisKeys"] = sorted(f"{s.get('key')} | {s.get('title')}" for s in active if str(s.get("key", "")).startswith("tennis"))
    rep["rugbyKeys"] = sorted(f"{s.get('key')} | {s.get('title')}" for s in active if str(s.get("key", "")).startswith("rugby"))
    if football:
        mapped = set(ODDS_API_FOOTBALL.values())
        rep["soccerKeys"] = sorted(str(sp.get("key")) for sp in active if str(sp.get("key", "")).startswith("soccer_")
                                   and sp.get("key") not in mapped and not sp.get("has_outrights"))
        rep["countryKeys"] = sorted({f"{l.get('code')} {k}" for l in want for k in _country_keys(l, active)})
    rep["noKey"] = sorted({f"{l.get('tour')} {l.get('tournament')}" for l in want
                           if l["sport"] == "tennis" and not _odds_keys(l, active)} |
                          {f"rugby {l.get('comp')}" for l in want if l["sport"] == "rugby" and not _odds_keys(l, active)} |
                          {f"football {comp_label(l)}" for l in want if l["sport"] == "football" and not _odds_keys(l, active)})
    # Keys the groups built to land need come first; Multiplier-only legs
    # (multOnly, 24 Oct 2026) ride on the same keys and spend what is left.
    for k in sorted(need, key=lambda k: (-sum(1 for l in need[k] if l.get("list")), -sum(1 for l in need[k] if not l.get("multOnly")), -len(need[k]))):
        events = cached(k, ttl)
        if events is None and len(guessed.get(k, ())) == len(need[k]) and not _guess_listed(k, need[k]):
            # 10 Dec 2026: a guessed key whose free event list holds none of
            # its legs is not bought (the slate would price nothing); its
            # legs are not listed by The Odds API, so the UK slate counts as read
            for l in need[k]:
                l["ukChecked"] = True
                if not l.get("odds"): l.setdefault("ukSlate", "notListed")
            rep.setdefault("guessNotListed", []).append(k); continue
        if events is None:
            spent = led["days"].get(day, 0)
            left = led.get("left")
            if spent >= day_cap or led["used"] >= month_cap or (left is not None and left < ODDS_API_FLOOR):
                rep["skipped"].append(k); continue
            try: events, left = fetch(f"{ODDS_API}/{k}/odds?apiKey={key}&regions=uk&markets=h2h&oddsFormat=decimal")
            except Exception as e:
                report.setdefault("errors", []).append(f"odds api {k}: {type(e).__name__}"); continue
            keep(k, events); rep["calls"] += 1
            led["used"] += 1; led["days"][day] = spent + 1
            if left is not None: led["left"] = left
        else:
            rep["cached"] += 1
        # 20 Dec 2026: what the slate held (odds_api_slate), so "UK slate read"
        # on an unpriced Card leg tells a game the slate lists with no price
        # from one it does not list: the 20 Dec 01:05 UTC build left 15
        # Card-reachable NBA legs unpriced, every one "UK slate read", and The
        # Odds API had first priced 16 NBA pool legs from 10 Nov v 541 college
        if not football: rep.setdefault("slates", {})[k] = odds_api_slate(events)
        for l in need[k]:
            # 10 Nov 2026: this UK slate was read for the leg, so a leg it does
            # not list was not found at a UK book (as against never looked up)
            l["ukChecked"] = True
            t = parse(l.get("when"))
            time_only = football and not t and bool(l.get("odds"))
            if (l.get("odds") if not books_only else l.get("bookOdds")) and not time_only: continue
            names = l.get("players") or [l.get("home"), l.get("away")]
            hit = False
            for ev in events:
                h, a = ev.get("home_team", ""), ev.get("away_team", "")
                # 5 Dec 2026: the board's club renames (AS_SPELLINGS) count here too
                if not (any(as_same(h, x) for x in names if x) and any(as_same(a, x) for x in names if x)): continue
                ct = parse(ev.get("commence_time"))
                if t and ct and abs((t - ct).total_seconds()) > 6 * 3600: continue
                untimed = football and not t
                if untimed:
                    try: bd = datetime.fromisoformat(str(l.get("date"))).date()
                    except ValueError: continue
                    if not ct or ct <= now or abs((ct.astimezone(UK).date() - bd).days) > UNTIMED_MATCH_DAYS: continue
                hit = True
                prices, books, margins, top, uk_px = [], set(), [], (0, None), {}
                opp_px, draw_px = [], []
                for b in ev.get("bookmakers") or []:
                    for m in b.get("markets") or []:
                        if m.get("key") != "h2h": continue
                        mg = margin_of([o.get("price") for o in m.get("outcomes") or []])
                        if mg: margins.append(mg)
                        for o in m.get("outcomes") or []:
                            if not as_same(o.get("name", ""), l["pick"]):
                                try: (draw_px if o.get("name") == "Draw" else opp_px).append(float(o["price"]))
                                except (KeyError, ValueError, TypeError): pass
                            else:
                                try:
                                    pr = float(o["price"]); prices.append(pr); books.add(b.get("title") or b.get("key"))
                                    if pr > top[0]: top = (pr, b.get("title") or b.get("key"))
                                    if _O.uk_book(b.get("title")): uk_px[_O.uk_name(b.get("title"))] = round(pr, 2)
                                except (KeyError, ValueError): pass
                # 20 Dec 2026: listed on the slate; "noPrice" until a price is read
                if not l.get("odds"): l["ukSlate"] = "listed" if prices else "noPrice"
                if books_only:
                    if uk_px: l["bookOdds"] = uk_px; rep["matched"] += 1
                    break
                if untimed:
                    l["when"], l["whenSrc"] = iso(ct.astimezone(timezone.utc)), "The Odds API"
                    rep.setdefault("timed", []).append(f"{l['home']} v {l['away']}")
                if time_only: break
                if prices:
                    l.update(odds=round(sum(prices) / len(prices), 2), best=round(max(prices), 2), books=len(books), bestBook=top[1],
                             bookOdds=uk_px, opp=round(sum(opp_px) / len(opp_px), 2) if opp_px else None,
                             draw=round(sum(draw_px) / len(draw_px), 2) if draw_px else None,
                             margin=round(sum(margins) / len(margins), 4) if margins else None,
                             pricedAt=read_at(os.path.join(cache_dir, f"oddsapi-{k}.json")),
                             src="The Odds API, UK average of " + (f"{len(books)} bookmakers" if len(books) != 1 else next(iter(books))))
                    rep["matched"] += 1
                break
            if not hit and not l.get("odds") and not l.get("ukSlate"): l["ukSlate"] = "notListed"
            # 12 Dec 2026: a Card leg a bought football slate left unpriced is
            # named with why (_oaf_miss), as Pinnacle's and API-Sports' are:
            # the 12 Dec 16:05 UTC build bought soccer_spl for Celtic v
            # Hibernian (74%, 23h out) and printed only "matched 0"
            if football and not time_only and not l.get("odds"):
                m = _oaf_miss(l, events, t, k, hit)
                if m and len(rep.setdefault("noGame", [])) < OAF_MISS_KEEP: rep["noGame"].append(m)
    with open(led_path, "w") as f: json.dump(led, f)
    rep.update(usedToday=led["days"].get(day, 0), usedMonth=led["used"], left=led.get("left"), dayCap=day_cap)
    report[rkey] = rep


# ---------- API-Sports, other sports (25 Oct 2026) ----------
# The API-Football account carries a free plan on each of API-Sports' other
# products (tools/odds_probe.py, 25 Oct 2026: rugby, basketball, hockey,
# baseball, american-football all answer, "Free", 100 calls a day each).
# Odds come per game (/odds?game=), not by date, so each build reads the
# day's games once per sport and date (cached), then prices only the legs
# that still need one, inside AS_DAY calls a UK day per product.
AS_HOST = {"rugby": "v1.rugby.api-sports.io", "nba": "v1.basketball.api-sports.io",
           "wnba": "v1.basketball.api-sports.io", "ncaab": "v1.basketball.api-sports.io",
           "nhl": "v1.hockey.api-sports.io", "mlb": "v1.baseball.api-sports.io",
           "nfl": "v1.american-football.api-sports.io", "cfb": "v1.american-football.api-sports.io"}
AS_DAY = 85            # of the free 100 a day per product, leaving room for a probe
# 9 Nov 2026: college sports are off the Card and share the basketball and
# American-football allowances with the NBA and NFL; ESPN prices them free.
AS_SKIP = {"ncaab", "cfb"}
AS_GAMES_TTL = 4 * 3600
AS_ODDS_TTL = 90 * 60
# 4 Dec 2026 (evening): eleven 5 Dec rugby games re-read their odds every 90
# minutes on every build from the morning, and the rugby allowance (AS_DAY)
# was spent by the 19:41 UTC build. A game more than AS_FAR_H hours from
# its start re-reads every AS_ODDS_TTL_FAR; nearer, every AS_ODDS_TTL.
AS_ODDS_TTL_FAR = 4 * 3600
AS_FAR_H = 12
AS_GAP = 6.5           # seconds between calls to one product (free plan: 10 a minute)
AS_AHEAD = 1           # the free plan only serves yesterday to tomorrow
AS_BETS = ("Home/Away", "Match Winner", "3Way Result", "Moneyline", "Winner")


def _as_side(item, pick_home):
    """(average price for the pick, best price, best book, books, margin) from
    one /odds item, using the first match-winner bet found per bookmaker. The
    best price is among UK-licensed books only (odds.UK_BOOKS; API-Sports
    shares API-Football's bookmaker list); none pricing it leaves best at the
    average and the book None."""
    import odds as O
    side, books, margins, top = [], set(), [], (0.0, None)
    for bk in item.get("bookmakers") or []:
        bets = {b.get("name"): b for b in bk.get("bets") or []}
        bet = next((bets[n] for n in AS_BETS if n in bets), None)
        if not bet: continue
        vals = {}
        for v in bet.get("values") or []:
            try: vals[str(v.get("value"))] = float(v.get("odd"))
            except (TypeError, ValueError): pass
        o = vals.get("Home" if pick_home else "Away")
        if not o or o <= 1: continue
        side.append(o); books.add(bk.get("name"))
        if O.uk_book(bk.get("name")) and o > top[0]: top = (o, bk.get("name"))
        mg = margin_of(list(vals.values()))
        if mg: margins.append(mg)
    if not side: return None
    mean = sum(side) / len(side)
    return (round(mean, 2), round(top[0] if top[1] else mean, 2), top[1], len(books),
            round(sum(margins) / len(margins), 4) if margins else None)


def _as_uk_books(item, pick_home):
    """{UK book: price} for the pick from one API-Sports /odds item (9 Nov
    2026), every UK-licensed book that prices it, as the football legs carry."""
    import odds as O
    out = {}
    for bk in item.get("bookmakers") or []:
        if not O.uk_book(bk.get("name")): continue
        bets = {b.get("name"): b for b in bk.get("bets") or []}
        bet = next((bets[n] for n in AS_BETS if n in bets), None)
        for v in (bet or {}).get("values") or []:
            if str(v.get("value")) != ("Home" if pick_home else "Away"): continue
            try:
                o = float(v.get("odd"))
                if o > 1: out[O.uk_name(bk.get("name"))] = round(o, 2)
            except (TypeError, ValueError): pass
    return out


def books_wanted(l, sports):
    """9 Nov 2026 (Douglas: "make sure all odds are being displayed across all
    cards"): a leg priced from one non-UK source (ESPN's DraftKings line for
    the NBA, Pinnacle for tennis) carries no UK bookmaker's price, so the card
    could show no William Hill price for most of its picks. Such a leg is sent
    to a UK source for its books only when it could reach a card: a sport the
    Card takes, a real price inside the wider Card range, the model 55%+."""
    lo, hi = min(CARD_ODDS[0], CARD_WIDE_ODDS[0]), max(CARD_ODDS[1], CARD_WIDE_ODDS[1])
    return (l.get("odds") and not l.get("est") and not l.get("bookOdds") and l["sport"] in sports
            and l["sport"] not in CARD_SPORTS_OFF and lo <= l["odds"] <= hi
            and (l.get("pModel") or 0) >= BOOKS_SPORT_MIN.get(l["sport"], CARD_WIDE_FAIR_MIN))


def price_api_sports(L, dates, report, cache_dir=None, now=None, fetch=None, books_only=False):
    """Average, best UK price and every UK book's price for legs no earlier
    source priced. books_only=True (9 Nov 2026) instead adds `bookOdds` alone
    to legs already priced elsewhere (books_wanted), leaving the price the
    Card rule reads (odds, margin, fair) as it was."""
    key = os.environ.get("API_FOOTBALL_KEY")
    if books_only:
        want = [l for l in L if books_wanted(l, set(AS_HOST) - AS_SKIP) and l.get("home") and l.get("away")]
    else:
        want = [l for l in L if not l.get("odds") and l["sport"] in AS_HOST and l["sport"] not in AS_SKIP and l.get("home") and l.get("away")]
    if not key or not want:
        report["apiSportsBooks" if books_only else "apiSports"] = "no key" if not key else "no legs"; return
    stub = fetch is not None
    fetch = fetch or (lambda url: get(url, {"x-apisports-key": key}))
    now = now or datetime.now(timezone.utc)
    if cache_dir is None:
        sys.path.insert(0, HERE)
        import sources as S
        cache_dir = S.AF_CACHE_DIR
    os.makedirs(cache_dir, exist_ok=True)
    day = now.astimezone(ZoneInfo("Europe/London")).date().isoformat()
    led_path = os.path.join(cache_dir, "apisports-ledger.json")
    try: led = json.load(open(led_path))
    except (OSError, ValueError): led = {}
    if led.get("day") != day: led = {"day": day, "used": {}}
    rep = {"legs": len(want), "matched": 0, "calls": 0, "cached": 0, "skipped": 0}

    def cached(name, ttl):
        path = os.path.join(cache_dir, f"apisports2-{name}.json")
        try:
            if time.time() - os.path.getmtime(path) < ttl: return json.load(open(path))
        except (OSError, ValueError): pass
        return None

    last = {}
    # 19 Dec 2026: names read fresh this build, and names a spent allowance
    # (AS_DAY) kept unread, so a "no bookmaker lists it yet" miss can say how
    # old its copy is (_as_copy_age)
    fresh, spent = set(), set()
    def stale(name):
        # 4 Dec 2026 (evening): with the allowance spent every games call
        # was skipped and read as "0 games", so all eleven 5 Dec rugby legs
        # went to estimates with their last priced copies on disk. A call
        # not made, or failed, serves the last copy up to ODDS_CARRY_MAX
        # old, stamped with its own read time (pricedAt), as an empty odds
        # answer already did.
        old = cached(name, ODDS_CARRY_MAX)
        if old is not None: rep["carried"] = rep.get("carried", 0) + 1
        return old

    def call(host, path, name, ttl, carry=False):
        c = cached(name, ttl)
        if c is not None: rep["cached"] += 1; return c
        if led["used"].get(host, 0) >= AS_DAY: rep["skipped"] += 1; spent.add(name); return stale(name)
        # The free plan allows 10 calls a minute per product: pace them.
        wait = AS_GAP - (time.time() - last.get(host, 0))
        if wait > 0 and not stub: time.sleep(wait)
        try: d = fetch(f"https://{host}{path}")
        except Exception as e:
            report.setdefault("errors", []).append(f"api-sports {host}{path}: {type(e).__name__}"); return stale(name)
        last[host] = time.time()
        led["used"][host] = led["used"].get(host, 0) + 1; rep["calls"] += 1
        items = d.get("response") or [] if isinstance(d, dict) else []
        errs = d.get("errors") if isinstance(d, dict) else None
        if errs:
            # 25 Oct 2026: a rate-limit reply was cached as "no games" for four
            # hours, so nothing matched. Errors are logged, never cached.
            rep.setdefault("errors", []).append(f"{host.split('.')[1]} {path.split('?')[0]}: {list(errs)[:2] if isinstance(errs, dict) else errs}")
            return items or stale(name)
        path_ = os.path.join(cache_dir, f"apisports2-{name}.json")
        fresh.add(name)
        if carry and not items:
            # 4 Dec 2026: API-Sports answered an empty odds list for games it
            # had priced that morning (Glasgow v Benetton, Zebre v Munster,
            # Saracens v Northampton, the 17:23 UTC build), and the empty
            # copy replaced the good one. The last priced copy is kept, up
            # to ODDS_CARRY_MAX old, still stamped with its own read time.
            old = cached(name, ODDS_CARRY_MAX)
            if old: rep["carried"] = rep.get("carried", 0) + 1; return old
        with open(path_, "w") as f: json.dump(items, f)
        return items

    horizon = (now.date() + timedelta(days=AS_AHEAD)).isoformat()
    want = [l for l in want if (l.get("date") or "") <= horizon]
    rep["legs"] = len(want)
    misses = []
    # 4 Dec 2026 (evening): Card-reachable legs spend the allowance first
    for l in sorted(want, key=lambda l: (not card_reach_other(l), l.get("when") or "9")):
        host = AS_HOST[l["sport"]]
        t = parse(l.get("when"))
        days = sorted(d for d in {(t or now).date().isoformat(), l["date"]} if d <= horizon)
        game, seen, unread = None, [], False
        for dd in days:
            games = call(host, f"/games?date={dd}", f"{host.split('.')[1]}-games-{dd}", AS_GAMES_TTL)
            if games is None: unread = True
            games = games or []
            seen.extend(games)
            for g in games:
                tm = g.get("teams") or {}
                h, a = (tm.get("home") or {}).get("name", ""), (tm.get("away") or {}).get("name", "")
                gt = parse(g.get("date")) if isinstance(g.get("date"), str) else None
                if gt is None and g.get("timestamp"):
                    gt = datetime.fromtimestamp(g["timestamp"], timezone.utc)
                if t and gt and abs((t - gt).total_seconds()) > 3 * 3600: continue
                if as_same(h, l["home"]) and as_same(a, l["away"]):
                    game = g; break
            if game: break
        if not game:
            if not books_only:
                m = _as_miss(l, seen, t)
                if unread and not seen: m["why"] = "notRead"
                misses.append(m)
            continue
        gid_ = game.get("id")
        far = t and (t - now).total_seconds() > AS_FAR_H * 3600
        items = call(host, f"/odds?game={gid_}", f"{host.split('.')[1]}-odds-{gid_}",
                     AS_ODDS_TTL_FAR if far else AS_ODDS_TTL, carry=True) or []
        if books_only:
            bo = _as_uk_books(items[0], same(l["pick"], l["home"])) if items else {}
            if bo: l["bookOdds"] = bo; rep["matched"] += 1
            continue
        r = _as_side(items[0], same(l["pick"], l["home"])) if items else None
        if not r:
            # 4 Dec 2026: a game found with no match-winner price yet
            # (Stade Toulousain v Racing 92, 21h out) is named too; 5 Dec
            # 2026: with why (_as_no_price), as the 03:37 UTC build left
            # Toulouse v Racing 92 (89%) unpriced 10h out with nothing to say
            # whether no book listed it or AS_BETS missed the bet's name
            oname = f"{host.split('.')[1]}-odds-{gid_}"
            misses.append(dict(_as_miss(l, [], t), why="noOdds", near=[" v ".join(_as_game_names(game))],
                               **_as_no_price(items),
                               **_as_copy_age(oname, fresh, spent, os.path.join(cache_dir, f"apisports2-{oname}.json"))))
            continue
        avg, best, book, n, mg = r
        r2 = _as_side(items[0], not same(l["pick"], l["home"]))
        l.update(odds=avg, best=best, bestBook=book, books=n, margin=mg, opp=r2[0] if r2 else None,
                 bookOdds=_as_uk_books(items[0], same(l["pick"], l["home"])),
                 pricedAt=read_at(os.path.join(cache_dir, f"apisports2-{host.split('.')[1]}-odds-{gid_}.json")),
                 src="API-Sports, average of " + (f"{n} bookmakers" if n != 1 else (book or "1 bookmaker")))
        rep["matched"] += 1
    with open(led_path, "w") as f: json.dump(led, f)
    rep["used"] = led["used"]
    if misses:
        misses.sort(key=lambda m: (not m["card"], m["when"] or "9"))
        rep["noGame"] = misses[:NOFIXTURE_KEEP]
        rep["noGameN"] = len(misses)
    report["apiSportsBooks" if books_only else "apiSports"] = rep


def _as_no_price(items):
    """Why an API-Sports game listed for a leg carries no match-winner price
    (5 Dec 2026): {"odds": "noBooks"} when no bookmaker lists it yet, or
    {"odds": "noBet", "books": n, "bets": [names]} when bookmakers list it
    under bets AS_BETS does not read, the names sorted, so a new name for the
    match-winner market can be added to AS_BETS from the build log."""
    books = [bk for it in (items or [])[:1] for bk in (it.get("bookmakers") or [])]
    if not books: return {"odds": "noBooks"}
    bets = sorted({str(b.get("name")) for bk in books for b in (bk.get("bets") or []) if b.get("name")})
    return {"odds": "noBet", "books": len(books), "bets": bets[:8]}


def _as_copy_age(name, fresh, spent, path):
    """19 Dec 2026: an odds copy this build did not read itself (served from
    the cache, or kept because the allowance was spent) carries its read time
    (`readAt`) and `spent`: on 18 Dec every build from 20:28 UTC skipped its
    API-Sports calls and printed "no bookmaker lists it yet" for Card-reachable
    Top 14 and Premiership games off a copy read hours before, with nothing to
    say the answer was old. A copy read this build adds nothing."""
    if name in fresh or not os.path.exists(path): return {}
    return {"readAt": read_at(path), "spent": name in spent}


def _as_copy_text(m):
    if not m.get("readAt"): return ""
    t = parse(m["readAt"])
    return (f", copy read {t.strftime('%d %H:%M')} UTC" if t else "") + (", allowance spent" if m.get("spent") else "")


def _as_noodds_text(m):
    if m.get("odds") == "noBooks": return " (no bookmaker lists it yet)" + _as_copy_text(m)
    if m.get("odds") == "noBet":
        return (f" ({m.get('books', 0)} bookmaker(s), no match-winner bet"
                + (f"; bets: {', '.join(m['bets'])}" if m.get("bets") else "") + ")" + _as_copy_text(m))
    return ""


def _as_game_names(g):
    tm = g.get("teams") or {}
    return (tm.get("home") or {}).get("name", ""), (tm.get("away") or {}).get("name", "")


def _as_game_time(g):
    gt = parse(g.get("date")) if isinstance(g.get("date"), str) else None
    if gt is None and g.get("timestamp"):
        gt = datetime.fromtimestamp(g["timestamp"], timezone.utc)
    return gt


# 4 Dec 2026: board names API-Sports spells another way, read from the first
# "apiSports noGame:" line (the 4 Dec 16:48 UTC build), each beside its game
# at the board's kick-off: ESPN's "Cardiff Blues" is API-Sports' "Cardiff
# Rugby" (URC, Cardiff v Ulster 5 Dec 15:00) and "Pau" its "Section Paloise"
# (Top 14, v Stade Francais Paris 5 Dec 20:00). Board name -> API-Sports
# name, compared normalised and exact; the kick-off must still agree.
AS_SPELLINGS = {
    "Cardiff Blues": "Cardiff Rugby",
    "Pau": "Section Paloise",
    # the second read (17:23 UTC build), each beside its game at the board's
    # kick-off: Gloucester v Newcastle Red Bulls 15:00 (the Falcons' name
    # since 2025), Montpellier v Stade Rochelais 15:35
    "Newcastle Falcons": "Newcastle Red Bulls",
    "La Rochelle": "Stade Rochelais",
    # 6 Dec 2026: ESPN's "LA Clippers" is API-Sports' "Los Angeles Clippers";
    # the results cross-check (sports_check.py) missed all three Clippers games
    # graded 30 Nov to 3 Dec, one a Card leg (Minnesota Timberwolves, 2 Dec)
    "LA Clippers": "Los Angeles Clippers",
    # 11 Dec 2026: The Odds API's and Pinnacle's "Hearts" for the board's
    # Heart of Midlothian (both capitalisations are on the board); read by the
    # Odds API football fallback, pw_same and sports_check through as_same
    "Heart of Midlothian": "Hearts",
    "Heart Of Midlothian": "Hearts",
    # 11 Dec 2026 (afternoon): API-Sports' "Aviron Bayonnais" for the board's
    # Bayonne (ESPN's spelling): Ulster v Bayonne, a Card-reachable 79% Challenge
    # Cup leg on 12 Dec, sat in "apiSports noGame:" beside "Ulster v Aviron
    # Bayonnais 13:00", and Vannes v Bayonne (5 Dec) was the sports check's miss
    "Bayonne": "Aviron Bayonnais",
}


def as_same(api, board):
    """same(), and a board name's API-Sports spelling (AS_SPELLINGS)."""
    alt = AS_SPELLINGS.get(board)
    return same(api, board) or bool(alt and norm(api) == norm(alt))


def _as_miss(l, games, t):
    """One API-Sports leg no game matched (4 Dec 2026), named with the games
    of its days that share one of its names or start within the hour (`near`,
    "Home v Away HH:MM"), as football's noFixture is: the 4 Dec 16:22 build
    left five of the eleven 5 Dec rugby games unpriced (Stade Toulousain v
    Racing 92 at 89%, Gloucester Rugby v Newcastle Falcons at 94%) with
    "calls 0" and nothing to say whether a spelling, a kick-off or an
    unlisted game was the cause. `why` is "kickoff" when both names matched a
    game more than three hours from the board's start."""
    named_, timed_, why = [], [], "noGame"
    for g in games:
        h, a = _as_game_names(g)
        gt = _as_game_time(g)
        named = as_same(h, l["home"]) or as_same(a, l["away"]) or as_same(h, l["away"]) or as_same(a, l["home"])
        timed = bool(t and gt and abs((t - gt).total_seconds()) <= 3600)
        if as_same(h, l["home"]) and as_same(a, l["away"]): why = "kickoff"
        txt = f"{h} v {a}" + (f" {gt.strftime('%d %H:%M')}" if gt else "")
        # a game sharing a name first: the first read's four places went to
        # games that only shared the hour (Montpellier v La Rochelle)
        if named: named_.append(txt)
        elif timed: timed_.append(txt)
    near = named_ + timed_
    return {"sport": l["sport"], "comp": l.get("comp") or "?", "event": f"{l['home']} v {l['away']}",
            "when": l.get("when") or l.get("date"), "pModel": round(l.get("pModel") or 0, 3),
            "card": card_reach_other(l), "why": why, "games": len(games), "near": near[:4]}


# ---------- PinnWire: Pinnacle prices (25 Oct 2026) ----------
# Pinnacle's own prices for 13 sports (tennis and rugby among them), through
# PinnWire's free key (100 calls a day, no card; the shared demo key is used
# up by others each day, tools/odds_probe.py). Only with PINNWIRE_KEY. One
# call per build at most (sport_id=all, prematch, cached PW_TTL), so six
# builds use six calls. Pinnacle runs a thin margin, so its price is close to
# a fair one; it prices legs nothing else did, never football (API-Football
# covers that).
PW_URL = "https://pinnwire.com/kit/v1/markets?sport_id=all&event_type=prematch"
PW_TTL = 60 * 60


def same_any(a, b):
    """same(), and also names in either order ("Sinner, Jannik" / "Jannik Sinner")."""
    if same(a, b): return True
    ta, tb = sorted(norm(a).split()), sorted(norm(b).split())
    return bool(ta) and ta == tb

def price_pinnwire(L, dates, report, cache_dir=None, fetch=None):
    key = os.environ.get("PINNWIRE_KEY")
    want = [l for l in L if not l.get("odds") and l["sport"] != "football"]
    if not key or not want:
        report["pinnwire"] = "no key" if not key else "no legs"; return
    if cache_dir is None:
        sys.path.insert(0, HERE)
        import sources as S
        cache_dir = S.AF_CACHE_DIR
    os.makedirs(cache_dir, exist_ok=True)
    path = os.path.join(cache_dir, "pinnwire-prematch.json")
    events, calls = None, 0
    try:
        if time.time() - os.path.getmtime(path) < PW_TTL: events = json.load(open(path))
    except (OSError, ValueError): pass
    if events is None:
        try:
            d = (fetch or (lambda u: get(u, {"x-api-key": key})))(PW_URL); calls = 1
            events = d.get("events") or [] if isinstance(d, dict) else []
            with open(path, "w") as f: json.dump(events, f)
        except Exception as e:
            report["pinnwire"] = {"error": type(e).__name__}; return
    matched = 0
    miss = []
    sids = _pw_sport_ids(L, events)
    # 7 Dec 2026: every unmatched leg's reason by sport, not only the
    # Card-reachable ones (`missBy`), and the shape of the first event that
    # had the game but no money line (`noPriceShape`): Pinnacle matched 0 of
    # 68 to 95 legs on every build from 6 Dec 19:30 UTC while its events fell
    # from about 2,000 to 1,000, and the Card-only line said nothing about
    # the college basketball legs that make up most of what it is asked.
    miss_by, shape, not_listed = defaultdict(Counter), None, []
    for l in want:
        names = l.get("players") or [l.get("home"), l.get("away")]
        if not all(names): continue
        t = parse(l.get("when"))
        why = "noGame"
        for ev in events:
            st = parse(ev.get("starts") or ev.get("start_ts"))
            h, a = ev.get("home", ""), ev.get("away", "")
            # 5 Dec 2026: the board's club renames (AS_SPELLINGS) count here too
            if not (pw_same(h, names[0]) and pw_same(a, names[1])) and not (pw_same(h, names[1]) and pw_same(a, names[0])): continue
            if t and st and abs((t - st).total_seconds()) > 6 * 3600:
                why = "kickoff"; continue
            ml = ((ev.get("periods") or {}).get("num_0") or {}).get("money_line") or {}
            side = "home" if pw_same(h, l["pick"]) else "away" if pw_same(a, l["pick"]) else None
            o = ml.get(side) if side else None
            if not o or o <= 1:
                why = "noPrice"
                if shape is None: shape = _pw_shape(ev)
                break
            oo = ml.get("away" if side == "home" else "home")
            l.update(odds=round(float(o), 2), best=round(float(o), 2), bestBook="Pinnacle", books=1,
                     opp=round(float(oo), 2) if oo else None, draw=round(float(ml["draw"]), 2) if ml.get("draw") else None,
                     margin=margin_of([ml.get("home"), ml.get("away"), ml.get("draw")]), pricedAt=read_at(path),
                     src="Pinnacle (PinnWire)")
            matched += 1; break
        if not l.get("odds"):
            miss_by[l.get("sport") or "?"][why] += 1
            if why == "noGame": not_listed.append((l, names, t))
            if card_reach_other(l): miss.append(_pw_miss(l, events, t, why, sids))
    report["pinnwire"] = {"calls": calls, "events": len(events), "legs": len(want), "matched": matched}
    if miss_by:
        report["pinnwire"]["missBy"] = {sp: dict(c) for sp, c in sorted(miss_by.items())}
        report["pinnwire"]["eventSports"] = _pw_event_sports(events)
        if sids: report["pinnwire"]["sportIds"] = sids
    if shape is not None:
        report["pinnwire"]["noPriceShape"] = shape
    if not_listed:
        report["pinnwire"]["noGameAt"] = _pw_same_time(not_listed, events, sids)
    if miss:
        miss.sort(key=lambda m: (m["when"] or "9", -m["pModel"]))
        report["pinnwire"].update(noGame=miss[:NOFIXTURE_KEEP], noGameN=len(miss))


# 5 Dec 2026: Pinnacle priced 1 of 112 non-football legs on the 4 Dec 23:39
# build, and the eight Card-reachable rugby and NBA legs it left (Stade
# Toulousain v Racing 92 at 89%, Gloucester v Newcastle at 94%) said nothing
# about why: a spelling, a kick-off, or a game Pinnacle does not list. Its
# matching now reads the board's known club renames (AS_SPELLINGS, as
# API-Sports' does), and each Card-reachable leg it leaves unpriced is named
# with the events beside it, as "apiSports noGame:" does, so the next
# session can map a spelling from the log.
# 5 Dec 2026 (morning): board names Pinnacle alone spells another way, read
# from the first "pinnwire noGame:" line (the 5 Dec 07:31 UTC build): the
# board's (and API-Sports') "Stade Toulousain" is Pinnacle's "Toulouse"
# (Toulouse v Racing 92, 5 Dec 13:30, the 89% Card-reachable leg left
# unpriced 6h out). Board name -> Pinnacle name, compared normalised and
# exact; the kick-off must still agree. Kept apart from AS_SPELLINGS, whose
# names are API-Sports'.
PW_SPELLINGS = {
    "Stade Toulousain": "Toulouse",
    # 8 Dec 2026: the 11:05 UTC build's same-start read set Pinnacle's
    # "UMKC v Denver [NCAA]" beside the board's Denver Pioneers at Kansas City
    # Roos (8 Dec 23:30); "Denver" already matches by name
    "Kansas City Roos": "UMKC",
}


def pw_same(api, board):
    """same_any(), and a board name's known other spelling (AS_SPELLINGS,
    PW_SPELLINGS)."""
    if same_any(api, board): return True
    n = norm(api)
    return any(alt and n == norm(alt) for alt in (AS_SPELLINGS.get(board), PW_SPELLINGS.get(board)))


PW_NEAR_H = 48   # events this close to the leg's start may be named beside it


def _pw_sid(ev):
    """An event's sport as the feed gives it (PW_SPORT_KEYS), a string, or None."""
    k = next((ev.get(f) for f in PW_SPORT_KEYS if ev.get(f) not in (None, "")), None)
    return None if k is None else str(k)


def _pw_sport_ids(L, events):
    """The feed's sport for each board sport, read from the events whose two
    names are a board game's, either order, any day (17 Dec 2026): the 11:39
    UTC build's "pinnwire noGame:" line named Northern Irish and Scottish
    football Premierships as the rugby Premiership's competition, and Aberdeen
    v Celtic beside Boston Celtics, as nothing told the feed's sports apart.
    Every leg the build holds counts, football's too (Pinnacle is never asked
    for football, but its games tell the feed's soccer id). Board sport ->
    the id most of its matched events carry; a sport with none is left out."""
    by = defaultdict(Counter)
    idx = {}
    for ev in events:
        sid = _pw_sid(ev)
        if sid is None: continue
        h, a = norm(ev.get("home", "")), norm(ev.get("away", ""))
        if h and a: idx.setdefault(frozenset((h, a)), Counter())[sid] += 1
    # 18 Dec 2026: a board game the feed spells another way (the board's
    # Newcastle Falcons v Bath Rugby, Pinnacle's Newcastle Red Bulls v Bath)
    # is read through pw_same against the events starting within PW_SID_H of
    # it, so rugby's id is told as soon as one of its games is priced: the
    # 18 Dec 01:35 build read none and named basketball and hockey Lions,
    # Dragons and Bulls beside every URC leg
    by_hour = defaultdict(list)
    for ev in events:
        if _pw_sid(ev) is None: continue
        st = parse(ev.get("starts") or ev.get("start_ts"))
        if st: by_hour[int(st.timestamp() // 3600)].append((st, ev))
    for l in L:
        names = l.get("players") or [l.get("home"), l.get("away")]
        if not l.get("sport") or len(names) != 2 or not all(names): continue
        c = idx.get(frozenset((norm(names[0]), norm(names[1]))))
        if not c: c = _pw_spelt(names, parse(l.get("when")), by_hour)
        if c: by[l["sport"]].update(c)
    out = {sp: c.most_common(1)[0][0] for sp, c in sorted(by.items())}
    # 19 Dec 2026: a sport none of whose games the feed lists yet (the NBA
    # through the small hours, every game a day or more out) is read from
    # events in a league named exactly as that sport's own competition, a
    # name no other board sport carries ("NBA", never "Premiership"): the
    # 01:14 UTC build read no basketball id and named Pau Lacq Orthez v Elan
    # Chalon beside Bordeaux Begles v Pau, a Top 14 rugby leg
    comps = defaultdict(set)
    for l in L:
        c = norm(l.get("comp") or "")
        if c and l.get("sport"): comps[c].add(l["sport"])
    by_lg = defaultdict(Counter)
    for ev in events:
        sid = _pw_sid(ev)
        lg = norm(ev.get("league_name") or "")
        if sid is None or len(comps.get(lg, ())) != 1: continue
        by_lg[next(iter(comps[lg]))][sid] += 1
    for sp, c in sorted(by_lg.items()):
        if sp not in out: out[sp] = c.most_common(1)[0][0]
    return out


PW_SID_H = 3   # a spelt-another-way event this close to a board game's start is that game


def _pw_spelt(names, t, by_hour):
    """The sport ids of events within PW_SID_H of `t` whose two names are the
    board game's under pw_same, either order (a Counter, empty when none)."""
    c = Counter()
    if not t: return c
    h0 = int(t.timestamp() // 3600)
    for h in range(h0 - PW_SID_H, h0 + PW_SID_H + 1):
        for st, ev in by_hour.get(h, ()):
            if abs((st - t).total_seconds()) > PW_SID_H * 3600: continue
            a, b = ev.get("home", ""), ev.get("away", "")
            if (pw_same(a, names[0]) and pw_same(b, names[1])) or \
                    (pw_same(a, names[1]) and pw_same(b, names[0])):
                c[_pw_sid(ev)] += 1
    return c


def _pw_of_sport(ev, sport, sids):
    """Whether an event may be named beside a leg of `sport`: of that sport's
    id when the feed's matches told it, else of no id another board sport
    holds; an event with no sport field, or no ids read, always may."""
    if not sids: return True
    sid = _pw_sid(ev)
    if sid is None: return True
    mine = sids.get(sport)
    if mine is not None: return sid == mine
    return sid not in set(sids.values())


def _pw_miss(l, events, t, why, sids=None):
    """One Card-reachable leg Pinnacle left unpriced: the events within
    PW_NEAR_H of its start sharing one of its names (`near`, first four),
    of the leg's own sport where the feed tells it (`_pw_of_sport`)."""
    names = [n for n in (l.get("players") or [l.get("home"), l.get("away")]) if n]
    events = [ev for ev in events if _pw_of_sport(ev, l.get("sport"), sids)]
    near = []
    for ev in events:
        h, a = ev.get("home", ""), ev.get("away", "")
        if not any(pw_same(x, n) for x in (h, a) for n in names): continue
        st = parse(ev.get("starts") or ev.get("start_ts"))
        if t and st and abs((t - st).total_seconds()) > PW_NEAR_H * 3600: continue
        near.append(f"{h} v {a}" + (f" {st.strftime('%d %H:%M')}" if st else ""))
    comp = l.get("comp") or l.get("tournament") or "?"
    out = {"sport": l["sport"], "comp": comp,
           "event": " v ".join(names), "when": l.get("when") or l.get("date"),
           "pModel": round(l.get("pModel") or 0, 3), "why": why, "near": near[:4]}
    if why == "noGame" and not near:
        out["inComp"], out["inCompN"] = _pw_in_comp(comp, events, t)
    return out


# 8 Dec 2026: words a competition name shares with many others, left out when
# a Card-reachable leg's competition is looked for on Pinnacle's feed by the
# league name of its events (_pw_in_comp).
PW_COMP_STOP = {"group", "stage", "round", "r1", "r2", "r3", "qualifying", "qualification",
                "men", "mens", "women", "womens", "singles", "doubles", "league", "cup", "of",
                "and", "final", "finals", "day", "week", "atp", "wta", "itf", "challenger",
                "ncaa", "division", "regular", "season", "s", "1", "2", "3"}


PW_COMP_NEED = 2   # distinctive words an event's league must share with a leg's competition


def _pw_in_comp(comp, events, t):
    """The events within PW_NEAR_H of a leg's start whose league name shares a
    distinctive word with the leg's competition (8 Dec 2026): a Card-reachable
    tennis leg (Rei Sakamoto v Moise Kouame, Next Gen ATP Finals, 76%) sat
    "nothing sharing a name" build after build, which cannot tell a spelling
    (the tournament is there, the players named another way) from a
    tournament the feed does not carry. Up to three as "home v away [league]",
    and how many there are in all."""
    words = set(norm(comp).split()) - PW_COMP_STOP
    if not words: return [], 0
    # 19 Dec 2026: two distinctive words shared where the competition has two
    # or more, one where it has one: "Top 14" had read its competition as
    # Japan Top League on "top" alone, every Top 14 leg of the 01:14 UTC build
    need = min(len(words), PW_COMP_NEED)
    hits = []
    for ev in events:
        lg = str(ev.get("league_name") or "")
        if not lg or len(words & set(norm(lg).split())) < need: continue
        st = parse(ev.get("starts") or ev.get("start_ts"))
        if t and st and abs((t - st).total_seconds()) > PW_NEAR_H * 3600: continue
        hits.append((st.isoformat() if st else "9", f"{ev.get('home', '')} v {ev.get('away', '')} [{lg}]"))
    hits.sort()
    return [h for _, h in hits[:3]], len(hits)


def _pw_shape(ev):
    """The keys of an event Pinnacle listed with no money line for the pick
    (7 Dec 2026): the event's own, its periods', and full time's markets, so
    a changed feed shape can be read from one log line."""
    per = ev.get("periods") if isinstance(ev.get("periods"), dict) else {}
    num0 = per.get("num_0") if isinstance(per.get("num_0"), dict) else {}
    ml = num0.get("money_line")
    return {"event": sorted(ev)[:20], "periods": sorted(per)[:12], "num_0": sorted(num0)[:20],
            "money_line": sorted(ml)[:8] if isinstance(ml, dict) else type(ml).__name__}


# 15 Dec 2026: the 11:05 UTC build's same-start sample named three ice
# hockey games beside an NBA Card leg (Boston Celtics v Washington Wizards)
# and a college basketball leg (UConn Huskies v Delaware State Hornets), the
# first three events at that start in feed order, so the 60 NCAA events at
# the same starts never showed and no spelling could be read. Words of team
# names too common to tell a game apart.
PW_LIKE_STOP = {"state", "st", "university", "univ", "u", "city", "united", "rugby", "club", "of", "and", "the"}


def _pw_like(ev, names, comp, st, t):
    """Sort key for a same-start event against a leg (15 Dec 2026): most
    distinctive name words shared with the leg's sides first (a prefix of
    four or more letters counts, so "Conn" meets "Connecticut"), then a
    league sharing a word with the leg's competition (NCAA, NBA), then the
    nearest start."""
    def words(xs):
        return {w for x in xs for w in norm(x).split() if w not in PW_LIKE_STOP and len(w) > 1}
    mine, theirs = words(names), words([ev.get("home", ""), ev.get("away", "")])
    hit = sum(1 for w in mine if any(w == x or (min(len(w), len(x)) >= 4 and (w.startswith(x) or x.startswith(w))) for x in theirs))
    lg = set(norm(str(ev.get("league_name") or "")).split())
    in_comp = bool(lg & set(norm(comp or "").split()))
    return (-hit, not in_comp, abs((st - t).total_seconds()) if st and t else 0)


PW_SAME_MIN = 15      # an event this close to a leg's start counts as "at the same time"
PW_SAME_SAMPLE = 4    # not-listed legs named with their same-time events


def _pw_same_time(not_listed, events, sids=None):
    """The legs Pinnacle does not list by name, read against the events that
    start at the same time whatever their names (7 Dec 2026, evening): the
    17:08 UTC build left 80 college basketball legs "not listed" with 139
    basketball events on the feed. `leagues` counts the same-time events'
    league names over every such leg, `after` the legs starting past the
    feed's last event, `sample` the soonest few with up to three events each.
    A college league among `leagues` means a spelling; nothing there and the
    games are not on the feed."""
    starts = []
    for ev in events:
        st = parse(ev.get("starts") or ev.get("start_ts"))
        if st: starts.append((st, ev))
    last = max((st for st, _ in starts), default=None)
    leagues, after, read = Counter(), 0, []
    for l, names, t in sorted(not_listed, key=lambda x: x[0].get("when") or "9"):
        if not t: continue
        if last and t > last: after += 1; continue
        same = [(st, ev) for st, ev in starts if abs((st - t).total_seconds()) <= PW_SAME_MIN * 60]
        # 17 Dec 2026: the sample's events of the leg's own sport where the
        # feed tells it (`_pw_of_sport`); `leagues` keeps every event at the start
        for _, ev in same: leagues[str(ev.get("league_name") or "?")] += 1
        # 15 Dec 2026: the closest-looking events first (`_pw_like`), so the
        # three named are the game under another spelling when it is there
        same = [ev for st, ev in sorted(same, key=lambda x: _pw_like(x[1], names, l.get("comp") or l.get("tournament"), x[0], t))
                if _pw_of_sport(ev, l.get("sport"), sids)]
        read.append({"sport": l.get("sport"), "event": " v ".join(names), "when": t.strftime("%d %H:%M"),
                     "same": [f"{ev.get('home', '')} v {ev.get('away', '')} [{ev.get('league_name') or '?'}]" for ev in same[:3]]})
    # 8 Dec 2026: the soonest leg of each sport first, then the soonest of the
    # rest. The sample had been the soonest four, all college basketball, so
    # the tennis and rugby legs the Card can take never showed.
    first, seen = [], set()
    for m in read:
        if m["sport"] not in seen: seen.add(m["sport"]); first.append(m)
    sample = (first + [m for m in read if m not in first])[:max(PW_SAME_SAMPLE, len(first))]
    return {"leagues": dict(leagues.most_common(6)), "after": after,
            "lastStart": last.strftime("%Y-%m-%dT%H:%M") if last else None, "sample": sample}


PW_SPORT_KEYS = ("sport_name", "sport", "sport_id")


def _pw_event_sports(events, top=6):
    """Pinnacle's events counted by sport, the first sport field the feed
    carries (7 Dec 2026), most first; {} when no event names its sport."""
    c = Counter()
    for ev in events:
        k = next((ev.get(f) for f in PW_SPORT_KEYS if ev.get(f) not in (None, "")), None)
        if k is not None: c[str(k)] += 1
    return dict(c.most_common(top))


def pinnwire_why_line(r):
    """The build log's "pinnwire misses:" line (7 Dec 2026): every leg
    Pinnacle left unpriced, by sport and reason, Pinnacle's events by sport,
    and the feed's shape where a listed game had no money line; or None."""
    if not isinstance(r, dict) or not r.get("missBy"): return None
    label = {"noGame": "not listed", "kickoff": "kick-off differs", "noPrice": "no money line"}
    line = "  pinnwire misses: " + "; ".join(
        f"{sp} " + ", ".join(f"{label.get(w, w)} {n}" for w, n in sorted(ws.items(), key=lambda x: -x[1]))
        for sp, ws in r["missBy"].items())
    es = r.get("eventSports")
    line += " | events by sport: " + (", ".join(f"{k} {v}" for k, v in es.items()) if es else "no sport field")
    if r.get("sportIds"):
        line += " (read as " + ", ".join(f"{sp} {k}" for sp, k in r["sportIds"].items()) + ")"
    at = r.get("noGameAt")
    if at:
        lg = at.get("leagues") or {}
        line += " | not listed, same start: " + (", ".join(f"{k} {v}" for k, v in lg.items()) if lg else "nothing")
        if at.get("after"):
            line += f"; {at['after']} after the feed's last start {at.get('lastStart')}"
        for m in at.get("sample") or []:
            line += f"; {m.get('sport') or '?'} {m['event']} {m['when']} = " + (" / ".join(m["same"]) if m["same"] else "nothing")
    if r.get("noPriceShape"):
        line += f" | no money line, feed shape: {json.dumps(r['noPriceShape'], separators=(',', ':'))}"
    return line[:2500]


def pinnwire_miss_line(r):
    """The build log's "pinnwire noGame:" line (5 Dec 2026), or None."""
    if not isinstance(r, dict) or not r.get("noGame"): return None
    return (f"  pinnwire noGame: {r.get('noGameN', len(r['noGame']))} Card-reachable: " + "; ".join(
        f"{m['comp']}: {m['event']} ({m['pModel']:.0%}"
        + (", kick-off differs" if m["why"] == "kickoff" else ", listed, no money line" if m["why"] == "noPrice" else "")
        + (f"; near: {', '.join(m['near'])}" if m["near"] else "; nothing sharing a name") + _pw_comp_bit(m) + ")"
        for m in r["noGame"]))[:2500]


def _pw_comp_bit(m):
    """The competition read on a "pinnwire noGame:" leg (8 Dec 2026): its
    competition's events on the feed, or that none is there."""
    if "inComp" not in m: return ""
    if not m["inComp"]: return "; competition not on the feed"
    more = m.get("inCompN", 0) - len(m["inComp"])
    return "; its competition: " + ", ".join(m["inComp"]) + (f" (+{more})" if more > 0 else "")

def price_source_line(name, r):
    """One price source's part of the build log's "prices:" line (11 Nov
    2026), or None when the source reported nothing."""
    # 3 Dec 2026: ESPN reports per sport ({"nba": {"matched", "legs"}}), so
    # the line had printed "espn: " with nothing after it on every build
    if isinstance(r, dict) and r and all(isinstance(v, dict) and "legs" in v for v in r.values()):
        return f"{name}: " + ", ".join(f"{sp} {v.get('matched', 0)}/{v['legs']}" for sp, v in sorted(r.items()))
    if isinstance(r, dict):
        bits = [f"{k} {r[k]}" for k in ("matched", "legs", "calls", "skipped", "carried", "events", "objects", "monthObjects", "usedToday", "dayCap", "left") if r.get(k) is not None]
        # 10 Dec 2026: guessed Odds API keys left unbought on their free event list
        if r.get("eventCalls"): bits.append(f"eventCalls {r['eventCalls']}")
        # 19 Dec 2026: API-Sports' calls today per product against AS_DAY, so a
        # "skipped" count says which allowance was spent
        if isinstance(r.get("used"), dict) and r["used"]:
            bits.append("used " + "/".join(f"{h.split('.')[1] if '.' in h else h} {n}" for h, n in sorted(r["used"].items()))
                        + f" of {AS_DAY}")
        if r.get("guessNotListed"): bits.append(f"notBought {'/'.join(r['guessNotListed'])}")
        return (f"{name}: " + ", ".join(bits) + (f", error {str(r['error'])[:120]}" if r.get("error") else "")
                + (f", paused until {r['paused']}" if r.get("paused") else ""))
    return f"{name}: {r}" if r else None


def apisports_miss_line(r):
    """The build log's "apiSports noGame:" line (4 Dec 2026), or None: each
    API-Sports leg no game matched, Card-reachable first, with how many games
    its days listed and those beside it. "day not read" is a day the daily
    cap or an error left unread with no cached copy (4 Dec 2026 evening);
    "0 games" a day read and empty."""
    if not isinstance(r, dict) or not r.get("noGame"): return None
    return (f"  apiSports noGame: {r.get('noGameN', len(r['noGame']))}: " + "; ".join(
        f"{m['comp']}: {m['event']} ({m['pModel']:.0%}" + (", Card-reachable" if m["card"] else "")
        + (", kick-off differs" if m["why"] == "kickoff" else ", game listed, no price yet" + _as_noodds_text(m) if m["why"] == "noOdds"
           else ", day not read (allowance spent or error, no copy kept)" if m["why"] == "notRead" else f", {m['games']} games")
        + (f"; near: {', '.join(m['near'])}" if m["near"] else "") + ")"
        for m in r["noGame"]))[:2500]


def price(L, dates):
    report = {}
    price_football(L, dates, report)
    price_espn_soccer(L, dates, report)
    price_espn(L, dates, report)
    price_api_sports(L, dates, report)
    price_pinnwire(L, dates, report)
    price_odds_api(L, dates, report)
    # 11 Nov 2026 (Douglas: "find as many free sources as you can"): the free
    # feeds fill what the bookmaker sources left, each silent without its keys
    # (free_prices.py): SportsGameOdds (US books), then the Betfair and
    # Matchbook exchanges (nearly every football league and tennis match).
    import free_prices as FP
    for fn in (FP.price_sgo, FP.price_betfair, FP.price_matchbook):
        try: fn(L, dates, report)
        except Exception as e: report.setdefault("errors", []).append(f"{fn.__name__}: {type(e).__name__}: {str(e)[:120]}")
    # 1 Dec 2026: The Odds API for Card-reachable football legs within 24h of
    # the start that every source above left unpriced (API-Football lapsed
    # on 30 Nov); after the free feeds, so a credit is spent only on a gap
    price_odds_api(L, dates, report, football=True)
    # 9 Nov 2026: UK bookmakers' prices for legs a non-UK source priced, so
    # every card shows William Hill and the other UK books (display only).
    price_api_sports(L, dates, report, books_only=True)
    price_odds_api(L, dates, report, books_only=True)
    # 10 Nov 2026: UK prices for the Daily List picks, display only (Douglas
    # bets the list at William Hill and many picks are not on it)
    price_odds_api(L, dates, report, list_books=True)
    # 20 Nov 2026: Card-reachable football legs every source left unpriced,
    # counted and named after the last source ("football Card unpriced:")
    if isinstance(report.get("football"), dict):
        now = datetime.now(timezone.utc)
        n, named = card_unpriced(L, now=now)
        report["football"]["cardUnpriced"] = n
        report["football"]["cardUnpricedNear"] = card_unpriced_near(L, now)
        if named: report["football"]["cardUnpricedLegs"] = named
    # 3 Dec 2026: the same count for tennis, rugby and the NBA ("Card
    # unpriced, other sports:"), before the estimates below fill the gaps
    report["otherCardUnpriced"] = card_unpriced_other(L, datetime.now(timezone.utc))
    for l in L:
        if not l.get("odds"):
            # 22 Oct 2026: with a typical bookmaker margin (MARGIN), so a group
            # shown at 2.00+ should still pay that much when placed.
            l.update(odds=round(1 / (l["pModel"] * MARGIN), 2), est=True,
                     src="estimate: the model's price less a typical bookmaker margin, no bookmaker price found")
        # 26 Oct 2026: a price read live this build (ESPN) or estimated now.
        l.setdefault("pricedAt", read_at())
        honest(l)
    report["priced"] = sum(1 for l in L if not l.get("est")); report["legs"] = len(L)
    return report

# ---------- honest chances (19 Oct 2026) ----------
# 4-18 Oct: 8 of 48 groups won against 15.9 expected. Legs won 73.1% while the
# tested rates said 79.8% and the bookmakers' prices implied 75.7%, nearer 72%
# without their margin: the market was the better guide. Choosing the five
# legs with the best tested chance for the odds also picked the legs where the
# model and the bookmakers disagreed most, and those won least (10+ points
# above the price: 66.7%). Estimated legs (no bookmaker price) won 68.5% of
# tennis against 83.4% stated. So a leg's chance is now the lower of its tested
# rate and the bookmaker's fair chance, and a leg needs a bookmaker price.
MARGIN = 1.05   # assumed book margin when a source gives only the one side

def honest(l):
    """Set implied, fair and the leg's chance p = min(tested, fair). Prices
    pick and weigh legs here only; they never feed a model."""
    l["implied"] = round(1 / l["odds"], 4)
    l.setdefault("pTested", l["p"])
    if not l.get("est"):
        l["fair"] = round(l["implied"] / max(l.get("margin") or MARGIN, 1.0), 4)
        l["p"] = round(min(l["pTested"], l["fair"]), 4)
    l["edge"] = round(l["p"] * l["odds"] - 1, 4)
    return l

# ---------- groups ----------
def safe_leg(l):
    """Whether a priced leg may go in a group (21 Oct 2026): a bookmaker price,
    the model and the market both at LEG_MIN or more, and the model no more
    than MAX_ABOVE_BOOK above the market. Where they disagree the market has
    been the better guide (see the module notes)."""
    if l.get("multOnly") or l.get("est") or l.get("fair") is None: return False
    if l["pModel"] < LEG_MIN or l["fair"] < LEG_MIN or l.get("pTested", l["p"]) < LEG_MIN: return False
    return l["pModel"] - l["fair"] <= MAX_ABOVE_BOOK

def wide_leg(l):
    """A leg for the Wider groups (22 Oct 2026): priced, with tested rate,
    model and bookmaker all WIDE_MIN+ and the model at most WIDE_ABOVE_BOOK
    over the market; or unpriced, on the Daily List, tested and model
    WIDE_EST_MIN+. Both compete on their chance (best_wide)."""
    if l.get("multOnly"): return False
    if l.get("est") or l.get("fair") is None:
        return bool(l.get("list") and l.get("pTested", l["p"]) >= WIDE_EST_MIN and l["pModel"] >= WIDE_EST_MIN)
    if min(l["pModel"], l["fair"], l.get("pTested", l["p"])) < WIDE_MIN: return False
    return l["pModel"] - l["fair"] <= WIDE_ABOVE_BOOK

def is_wide(name): return str(name).startswith("Wider")

def ok_combo(c, lo, hi, name, max_est=0):
    o = math.prod(l["odds"] for l in c)
    if not (max(lo, MIN_RETURN) <= o <= hi): return None
    if len({l["event"] for l in c}) < LEGS_IN.get(name, 5): return None
    if sum(1 for l in c if l.get("est")) > max_est: return None
    comps = {}
    for l in c: comps[l.get("comp")] = comps.get(l.get("comp"), 0) + 1
    if max(comps.values()) > 2: return None
    return o

def pool(L, used, after, max_est=0, wide=False):
    ok = wide_leg if wide else safe_leg
    c = [l for l in L if l["event"] not in used and (max_est or ok(l)) and l["odds"] >= 1.01
         and (parse(l["when"]) or after) >= after]
    # The strongest twenty are plenty for two or three legs.
    return sorted(c, key=lambda l: -l["p"])[:20]

def best(L, used, after, name, lo, hi):
    # Bookmaker-priced, safe legs only: no estimates, no fallback.
    return _best(L, used, after, name, lo, hi, 0)

# Rule version of the Wider groups. A published Wider group from an older
# rule is rebuilt, not held, the first build after the rule changes.
WIDE_RULE = 4      # 3: every group pays MIN_RETURN or more; 4: Fourfolds (22 Oct 2026)

def best_wide(L, used, after, name, lo, hi):
    """A Wider group from the strongest legs, priced or not (22 Oct 2026,
    rule 2, Douglas: "why are you not using stronger picks from the daily
    list"). Rule 1 took bookmaker-priced legs first, so 71% priced legs went
    in ahead of 80%+ unpriced Daily List picks; list picks have won 84.8% of
    79, clean 65-75% picks 70.9% of 220. An unpriced leg's chance is its
    tested rate, capped by the model; its price is an estimate, marked."""
    g = _best(L, used, after, name, lo, hi, LEGS_IN[name], wide=True)
    if g: g["rule"] = WIDE_RULE
    return g

def is_mult(name): return str(name).startswith("Multiplier")

def mult_fault(l):
    """Why a leg cannot go in a Multiplier, in plain words, or None
    (24 Oct 2026). See MULT_KINDS for the evidence."""
    if MULT_SPORTS and l.get("sport") not in MULT_SPORTS: return f"{l['pick']}: not a Multiplier sport"
    # 25 Oct 2026: a sport kept off the Daily List for its live record (college
    # football, tennis) is kept out of the Multipliers too. North Carolina, a
    # college football leg, lost Douglas a five-fold on 24 Oct.
    if l.get("listOff"): return f"{l['pick']}: its sport is off the Daily List on its live record"
    # 26 Oct 2026: a tennis match with no order of play may be a day later
    # than ESPN's stand-in date (15-25% were), so it cannot sit in a window.
    if l.get("timeEst"): return f"{l['pick']}: no order of play yet, the day is unconfirmed"
    if l.get("est") or l.get("fair") is None: return f"{l['pick']}: no bookmaker price"
    if not MULT_ODDS[0] <= l["odds"] <= MULT_ODDS[1]:
        return f"{l['pick']}: price {l['odds']:.2f}, outside {MULT_ODDS[0]:.2f} to {MULT_ODDS[1]:.2f}"
    if l["fair"] < MULT_FAIR_MIN:
        return f"{l['pick']}: the bookmakers now give {pct(l['fair'])}, under {pct(MULT_FAIR_MIN)}"
    if l["pModel"] < MULT_MODEL_MIN:
        return f"{l['pick']}: the model now gives {pct(l['pModel'])}, under {pct(MULT_MODEL_MIN)}"
    if l["pModel"] - l["fair"] > MULT_ABOVE_BOOK:
        return (f"{l['pick']}: the model ({pct(l['pModel'])}) now sits {round((l['pModel'] - l['fair']) * 100)} "
                f"points above the bookmakers ({pct(l['fair'])})")
    return None

def mult_leg(l): return mult_fault(l) is None

def as_mult(l):
    """A leg as a Multiplier carries it: its chance is the bookmakers' fair
    chance, which has been the better guide at these prices."""
    return dict(l, p=l["fair"], basis="bookmakers")

# At most this many legs from one competition in a Multiplier or a Card group
# (a spread choice from 21 Oct 2026, never tested). Named 10 Nov 2026 so the
# replay can patch it: every NBA leg is "NBA", so with five clear NBA legs
# and nothing else a day builds no Card (9 Nov 2026,
# claude/card-funnel-2026-11-10.md). `comp3` in tools/card_replay.py is the
# pre-registered variant for the 30 Nov review. Value unchanged.
COMP_MAX = 2

def mult_combo(c, lo, hi):
    """Combined price if the legs make a valid Multiplier, else None."""
    o = math.prod(l["odds"] for l in c)
    if not lo <= o <= hi: return None
    if len({l["event"] for l in c}) < len(c): return None
    comps = {}
    for l in c: comps[l.get("comp")] = comps.get(l.get("comp"), 0) + 1
    if max(comps.values()) > COMP_MAX: return None
    return o

def best_mult(L, used, after, name):
    """The 2-4 legs with the highest combined chance (bookmakers' fair) whose
    combined price reaches the kind's target, or None."""
    lo, hi = MULT_RANGE[name]
    cands = [as_mult(l) for l in L if l["event"] not in used and mult_leg(l)
             and (parse(l["when"]) or after) >= after]
    # Keep the legs that give up the least chance per unit of price: chance
    # lost is -log(fair), price gained is log(odds); their ratio is about
    # 1 + log(margin) / log(odds), so lower-margin and longer legs come first.
    # Sorting by chance alone kept only the shortest legs, which cannot reach
    # 3x in four (found on 24 Oct's board: 128 legs passed, no group).
    cands = sorted(cands, key=lambda l: (-math.log(l["p"]) / math.log(l["odds"]), -l["p"]))[:MULT_POOL]
    top = None
    for k in MULT_LEGS:
        for c in itertools.combinations(cands, k):
            o = mult_combo(c, lo, hi)
            if o is None: continue
            p = math.prod(l["p"] for l in c)
            if p < MIN_CHANCE[name]: continue
            if not top or p > top[0] or (p == top[0] and o > top[2]): top = (p, c, o)
    if not top: return None
    p, c, o = top
    legs_ = sorted([dict(l) for l in c], key=lambda l: l.get("when") or "9")
    return {"name": name, "risk": RISK.get(name), "band": [lo, hi], "minChance": MIN_CHANCE[name],
            "odds": round(o, 2), "p": round(p, 4), "implied": round(math.prod(l["implied"] for l in legs_), 4),
            "estimates": 0, "basis": "bookmakers", "rule": MULT_RULE, "legs": legs_}

def recheck_mult(g, L):
    """recheck() for a Multiplier: every leg still a clean pick on the same
    side, still passing mult_leg at today's price, and the group still at or
    above its target and floor."""
    by = {(l["event"], l["pick"]): l for l in L}
    legs_, why = [], []
    if g.get("rule") != MULT_RULE:
        return None, ["rebuilt under the current Multiplier rule"]
    for old in g["legs"]:
        cur = by.get((old["event"], old["pick"]))
        if cur is None:
            why.append(f"{old['pick']}: no longer a clean pick for this day (moved, postponed, flagged or the pick changed sides)")
            continue
        fault = mult_fault(cur)
        if fault: why.append(fault); continue
        legs_.append(dict(as_mult(cur), firstOdds=old.get("firstOdds", old.get("odds"))))
    if why: return None, why
    name = g["name"]
    lo, hi = MULT_RANGE[name]
    o = mult_combo(legs_, lo, hi)
    p = math.prod(l["p"] for l in legs_)
    if o is None:
        return None, [f"combined price {math.prod(l['odds'] for l in legs_):.2f}, outside {lo:.2f} to {hi:.2f}"]
    if p < MIN_CHANCE[name]:
        return None, [f"combined chance now {pct(p)}, under the {pct(MIN_CHANCE[name])} floor"]
    legs_.sort(key=lambda l: l.get("when") or "9")
    return {**{k: v for k, v in g.items() if k not in ("legs", "odds", "p", "implied", "status", "checked")},
            "odds": round(o, 2), "p": round(p, 4), "implied": round(math.prod(l["implied"] for l in legs_), 4),
            "estimates": 0, "legs": legs_, "status": "holding", "first": g.get("first") or g.get("checked")}, []

def _best(L, used, after, name, lo, hi, max_est, wide=False, priced_only=False):
    top = None
    cands = pool(L, used, after, 0, wide=wide)
    if priced_only: cands = [l for l in cands if not l.get("est")]
    for c in itertools.combinations(cands, LEGS_IN.get(name, 5)):
        o = ok_combo(c, lo, hi, name, max_est)
        if o is None: continue
        p = math.prod(l["p"] for l in c)
        if p < MIN_CHANCE.get(name, 0): continue
        score = p * (1 + LIST_NUDGE * sum(1 for l in c if l.get("list")))
        if not top or score > top[0]: top = (score, c, o, p)
    if not top: return None
    _, c, o, p = top
    legs_ = sorted([dict(l) for l in c], key=lambda l: l.get("when") or "9")
    implied = math.prod(l["implied"] for l in legs_)
    return {"name": name, "risk": RISK.get(name), "band": [lo, hi], "minChance": MIN_CHANCE.get(name),
            "odds": round(o, 2), "p": round(p, 4), "implied": round(implied, 4),
            "estimates": sum(1 for l in legs_ if l.get("est")), "legs": legs_}

def build_day(L, after, prev=None, now=None, log=None, min_groups=0):
    """The day's groups. With prev (the groups an earlier build published for
    this date), each is re-checked first: one still passing every rule keeps
    its place, so a group someone has already placed does not reshuffle under
    them; one that fails is dropped, the reasons go in log, and its slot is
    rebuilt from the legs left. A group with a leg already started is kept as
    published, marked underway, and its games are not reused."""
    used, groups = set(), []
    now = now or after
    stamp = iso(now)
    kept, wide_kept, mult_kept = {}, [], []
    for g in prev or []:
        if g.get("name") not in LEGS_IN and not is_mult(g.get("name")): continue
        if underway(g, now):
            u = dict(g, status="underway"); groups.append(u)
            used |= {l["event"] for l in g["legs"]}; continue
        if is_mult(g["name"]):
            if g["name"] not in MULT_RANGE: continue      # a retired Multiplier kind
            ng, why = recheck_mult(g, L)
            if ng is None:
                if log is not None:
                    log.append({"at": stamp, "name": g["name"], "rank": g.get("rank", "main"), "odds": g.get("odds"),
                                "picks": [l["pick"] for l in g["legs"]], "why": why})
                continue
            if len(mult_kept) >= MULT_PER_DAY: continue
            mult_kept.append(ng); used |= {l["event"] for l in ng["legs"]}; continue
        ng, why = recheck(g, L)
        if ng is None:
            if log is not None:
                log.append({"at": stamp, "name": g["name"], "rank": g.get("rank", "main"),
                            "odds": g.get("odds"), "picks": [l["pick"] for l in g["legs"]], "why": why})
            continue
        if is_wide(g["name"]):
            if g.get("rule") != WIDE_RULE:
                if log is not None:
                    log.append({"at": stamp, "name": g["name"], "rank": g.get("rank", "fill"), "odds": g.get("odds"),
                                "picks": [l["pick"] for l in g["legs"]],
                                "why": ["rebuilt under the new rule: strongest Daily List picks first, priced or not"]})
                continue
            wide_kept.append(ng); used |= {l["event"] for l in ng["legs"]}; continue
        if (g.get("rank", "main"), g["name"]) in kept: continue
        kept[(g.get("rank", "main"), g["name"])] = ng
        used |= {l["event"] for l in ng["legs"]}
    replaced = {(e["rank"], e["name"]) for e in (log or []) if e["at"] == stamp}
    for rank in ("main", "alternative"):
        for name, lo, hi in BANDS:
            g = kept.get((rank, name))
            if g is None:
                g = best(L, used, after, name, lo, hi)
                if not g: continue
                g.update(rank=rank, first=stamp, status="replacement" if (rank, name) in replaced else "new")
                for l in g["legs"]: l.setdefault("firstOdds", l["odds"])
                used |= {l["event"] for l in g["legs"]}
            g["checked"] = stamp
            groups.append(g)
    # Wider groups (22 Oct 2026): only while the day has fewer than
    # min_groups that can still be placed. A Wider group that still holds is
    # kept even when a strict one has since appeared, as strict ones are.
    live_n = lambda: sum(1 for g in groups if g.get("status") != "underway")
    for g in wide_kept:
        g["checked"] = stamp; groups.append(g)
    wide_replaced = sum(1 for e in (log or []) if e["at"] == stamp and is_wide(e["name"]))
    while live_n() < min_groups:
        # A Double first, as it needs the fewest legs and lands most often;
        # a Treble only when no Double can be made from what is left.
        # The most likely group of either kind (22 Oct 2026: at 2.00 or more
        # a Treble of three ~80% picks lands about as often as a Double of
        # two ~70% picks, so neither kind goes first by rule).
        cands = [x for x in (best_wide(L, used, after, n, lo, hi) for n, lo, hi in WIDE_BANDS) if x]
        if not cands: break
        g = max(cands, key=lambda x: x["p"])
        g.update(rank="fill", first=stamp, status="replacement" if wide_replaced > 0 else "new")
        wide_replaced -= 1
        for l in g["legs"]: l.setdefault("firstOdds", l["odds"])
        g["checked"] = stamp
        used |= {l["event"] for l in g["legs"]}
        groups.append(g)
    # Multipliers (24 Oct 2026): after the groups built to land, from the
    # picks those left, so they never take a leg the safer groups need. They
    # do not count toward min_groups: they are a different kind of bet.
    name = MULT_KINDS[0][0]
    mults = list(mult_kept)
    mult_replaced = sum(1 for e in (log or []) if e["at"] == stamp and is_mult(e["name"]))
    while len(mults) < MULT_PER_DAY:
        g = best_mult(L, used, after, name)
        if not g: break
        g.update(first=stamp, status="replacement" if mult_replaced > 0 else "new")
        mult_replaced -= 1
        for l in g["legs"]: l.setdefault("firstOdds", l["odds"])
        used |= {l["event"] for l in g["legs"]}
        mults.append(g)
    # Strongest first; the rank says first, second or third choice.
    mults.sort(key=lambda g: -g["p"])
    for g, rank in zip(mults, ("main", "alternative", "third")):
        g["rank"] = rank; g["checked"] = stamp
        groups.append(g)
    # A first choice that failed with nothing to replace it leaves the second
    # choice as the best of its kind, so it is shown as the first.
    for name, _, _ in BANDS:
        live = [g for g in groups if g["name"] == name and g.get("status") != "underway"]
        if live and not any(g["rank"] == "main" for g in live):
            live[0]["rank"] = "main"
    # 25 Oct 2026: every group also carries its combined price at the best
    # price on offer for each pick (bestOdds); the headline stays the average.
    for g in groups:
        if g.get("status") != "underway":
            g["bestOdds"] = round(math.prod(max(l.get("best") or l["odds"], l["odds"]) for l in g["legs"]), 2)
    # Underway groups last: they can no longer be placed.
    return sorted(groups, key=lambda g: g.get("status") == "underway")


# ---------- the Card (25 Oct 2026) ----------
# Douglas, after the weekend of 24-25 Oct: "make bets the day before or
# morning and leave it", "groups play over the same sort of hours", "only one
# fixture per group", "at least 2.0 or 3.0+ returns on all groups", "all
# sports considered". The Card replaces the Double / Treble / Wider /
# Multiplier groups as what the site puts forward (those kinds stay in the
# record under their names). For each UK day, three windows by kick-off:
#   Overnight 00:00-09:00 (US evening sport, Asia, Oceania)
#   Daytime   09:00-17:00 (Asia late, Europe lunch and afternoon)
#   Evening   17:00-24:00 (Europe evening, US afternoon)
# and in each window two groups: Card 2x (pays 2.0 or more) and Card 3x (3.0
# or more), each of CARD_LEGS picks from different fixtures, no fixture in
# two groups the same day. Every pick is priced by a bookmaker, rated 60%+ by
# them (CARD_FAIR_MIN), the model no more than 5 points above them, clean,
# from a sport on the Daily List; its chance is the bookmakers' own.
#
# Locking. A group can be rebuilt while prices settle, until its window's
# lock: 21:00 UK the evening before for Overnight, 07:00 UK on the day for
# Daytime and Evening. From then it never changes, whatever happens to a
# price or a leg: it is the bet to place and leave. A window that had no
# group by its lock may still get one later from games not yet started,
# marked late. Only locked groups are archived and graded.
# 29 Oct 2026, Douglas (claude/betting-groups-review-2026-10-29.md): the three
# windows made no difference to accuracy (71 / 72 / 73% landed) and cost depth,
# each slot drawing on a third of the pool and the thin windows getting the
# weaker legs or nothing; a missing fixture then meant merging two groups by
# hand. One window now: the betting day runs 07:00 UK to 07:00 UK the next
# morning, locks at 07:00, is placed once. Late-night US and Asian games sit at
# the end of the slip. Days before 29 Oct keep their old windows in the record.
# (name, from hour, to hour); a to-hour past 24 runs into the next day.
CARD_WINDOWS = [("Day", 7, 31)]
# Which bookmaker the Card is written for (29 Oct 2026, Douglas: William Hill).
# A preference, not a filter: a pick without a Hill price stays if it clears
# the rule, shown with who does price it. Every pick carries its UK prices by
# bookmaker (bookOdds) where the source lists them, and a group's bookOdds is
# the combined Hill price when every pick has one.
CARD_BOOK = "William Hill"
# Substitutes (29 Oct 2026, Douglas: "sometimes a fixture isn't available so
# I have to merge two groups"). Each group carries up to CARD_BENCH qualifying
# picks not in any group that day, any one of which can replace any pick in
# the group and keep it inside its price range and above its chance floor.
CARD_BENCH = 3
CARD_KINDS = [("Card 2x", 2.0, 3.0, 0.30), ("Card 3x", 3.0, 4.6, 0.18)]
CARD_LEGS = (3, 4, 5)   # 6 Nov 2026: five, because legs with the opposition at 9+ are short (five at 1.25 make a 3x)
CARD_ODDS = (1.15, 1.90)
CARD_FAIR_MIN = 0.60
CARD_POOL = 24
# 29 Oct 2026 (claude/betting-groups-review-2026-10-29.md): 379 settled legs,
# football landed as quoted (75.8% v 75.3%, n=223) in every time window; the
# whole shortfall was tennis (64.8% v 78.0%, n=91), college football (70.4%
# v 85.4%, n=27) and NFL (60.0% v 73.0%, n=20). On the Card itself tennis
# legs landed 19 of 32 (59%). So NFL and college football legs are off the
# Card (CARD_SPORTS_OFF), and a tennis leg needs the model and its tested
# rate both at CARD_SPORT_MIN or more: the 60-75% band is where tennis has
# not been tested live in volume. Football, rugby and the NBA are unchanged.
# Time of day was checked and makes no difference (z -0.16 overnight v rest).
CARD_SPORTS_OFF = {"nfl", "cfb", "ncaab"}   # ncaab 31 Oct 2026: no live record yet (season starts Nov); back at 50 graded games, Douglas's call
CARD_SPORT_MIN = {"tennis": 0.75}   # 19 Nov 2026 (CARD_RULE 14): rule 8's floor; 0.85 from 11 to 19 Nov (rule 10)
# 11 Nov 2026 (CARD_RULE 10, Douglas after Casper Ruud lost at 1.22 on a Hill
# accumulator: "Tennis score must go lower", then "Both" on the two changes
# put to him): the tennis floor rises from 75% to 85%. Not a recalibration:
# graded tennis lands on quote or above at 70%+ (70-80% 75.6% v 74.5%,
# 80-90% 86.8% v 84.6%, 90%+ 96.7% v 92.8%, 1,422 picks), but on the Card
# tennis legs landed 22 of 40 (z -2.2), most of them 75-85%. The owner's
# call, not a gate pass; "tennis80" and "tennis75" replay the lower floors.
# UK-book pricing keeps the old 75% (BOOKS_SPORT_MIN) so the Hill price still
# shows on those picks.
BOOKS_SPORT_MIN = {"tennis": 0.75}
# 29 Oct 2026, second pass (tools/card_replay.py on the priced archive, 11 Sep
# to 28 Oct): of the 193 legs that cleared the Card rule, core-league legs
# landed 78.8% against 67.5% quoted (n=113, +9% a unit at the average price)
# and wider-league legs 71.2% against 66.9% (n=80, -4% a unit); z 1.2 between
# them, so a direction, not a proof. With cup favourites long known to land
# under quote (56.5% v 69.7%), football legs on the Card come from the core
# leagues only: engine.LEAGUES without the API-Football wider set, cups and
# internationals. Reviewed with the floor below.
# 29 Oct 2026, 10:05, Douglas: "I want what will build the biggest return on a
# monthly basis". With a positive edge on every leg, the monthly return is the
# number of qualifying groups times their edge, so the card takes every pick
# with evidence behind it rather than only the strongest: core-league picks
# (+12% a unit on the archive) and wider-league picks that clear the
# under-market rule (+4% a unit, n=56), cups and internationals still out.
# Core picks get a small nudge in selection (CARD_CORE_NUDGE) so a core and a
# wider pick at the same chance go core first. CARD_CORE_ONLY True would keep
# the wider leagues off again.
# 29 Oct 2026, 11:59, Douglas, after the replay of both rules on October
# (claude/betting-groups-review-2026-10-29.md, seventh pass): core only
# +5.5 units on 15 staked, wider in +0.5 on 32; the eleven extra groups lost
# 5 units, almost all of it Card 3x groups built from wider picks (2 of 10).
# The wider picks landed above quote as legs (26 of 34) but at a smaller edge
# the compounding in a treble loses. Core only again; the wider pool stays
# out until it has a record line of its own. CARD_MAX_GROUPS stays at 6 so
# a full weekend is not capped.
CARD_CORE_ONLY = True   # 19 Nov 2026 (CARD_RULE 14): core leagues only again, rule 8's constant; False from 11 to 19 Nov (rule 11)
# 11 Nov 2026 (CARD_RULE 11), Douglas on Leotar (Bosnia RS, 1.52, model 67%
# v the bookmakers' 59%), kept off only by the league limit: "This should
# have been on. So relax all rules that would of said otherwise." Wider
# leagues (card_league: API-Football leagues; cups, internationals and new
# leagues still out) now reach the Card; CARD_CORE_NUDGE puts core picks
# first at an equal chance. The owner's call against the replay: `m7wide`
# (now live) 28 groups 15 won +32% v core only 12 groups 8 won +69%
# (--recover, p(worse) 0.44), claude/card-m7wide-2026-11-11.md. `m7core`
# replays core only beside it.
CARD_CORE_NUDGE = 0.02
# 29 Oct 2026, backtest at Douglas's request (claude/betting-groups-review-
# 2026-10-29.md, fifth pass): the one cut that lands above quote in every
# slice of the priced archive is the model sitting at least CARD_UNDER_MARKET
# under the bookmakers' chance: core legs 81.9% v 67.6% quoted (n=72, +2.6
# se), core outside the one hot week 78.7% v 68.2% (n=47), wider leagues
# 76.8% v 66.8% (n=56). Legs where the model is not under the market land at
# or below their quote everywhere (68% v 69%, 57% v 67%, 58% v 67%). The
# likely reason is the favourite-longshot bias: the market under-prices
# short favourites, and the model under-sells them too, so a leg both agree
# is strong at 1.35-1.90 is the one worth taking. Checked by the per-rule
# record; the core-only rule above rests on a weaker comparison (wider
# leagues were barely priced before 22 Oct) and is kept as the cautious side.
CARD_UNDER_MARKET = 0.05
# 31 Oct 2026 (Douglas, on Norwich 49% v the market's 61% on that day's Card
# 3x): a cap on the gap. The model 10+ points under the market lost on every
# sample (live archive -3.6%, 2025-26 -6.4%, 2026-27 -9.8%; tools/
# card_legs_history.py, tools/market_check.py): that far under, the model has
# not rated the side, it is not being cautious about a favourite. 5 to 10
# under was positive on all three (+9.5%, +6.2%, +5.8%). CARD_RULE 5.
CARD_UNDER_MAX = 0.10
# 6 Nov 2026 (Douglas): the opposition's price. His own winning hand-picks
# were favourites whose opposition was priced 10-12; his losers had the
# opposition near 4. Same favourite price, a different game: in a three-way
# market the opposition's price says how much of the rest is the draw. On the
# 2025-26 replay (tools/card_legs_history.py, 852 legs that pass the price
# and 60% gate), opposition 9+ landed 84.1% v 76.0% quoted (+3.3% singles,
# +5.8% at best) and 4-6 landed 63.7% v 61.8% (-4.4%); within the same
# favourite band (1.15-1.35) 9+ landed 83.9% v 76.0% against 71.6% v 70.9%
# for 6-9. With the under-market rule: 106 legs, 86.8% v 75.4%, +7.5%
# (2025-26); 39 legs, 84.6% v 76.5%, +3.7% (2026-27). Both seasons positive.
# Football only: with two outcomes the opposition's price is the arithmetic
# complement of the favourite's and carries nothing. A leg whose opposition
# has no price fails the rule. CARD_RULE 6.
CARD_OPP_MIN = {"football": 9.0}
# The floor (29 Oct 2026, Douglas: "the minimum performance of the groups bets
# over time"). A run of three good days is not a floor; the quote is. The
# record carries, for the Card, how far landed sits from expected in standard
# errors (z). Under quote by CARD_FLOOR_Z or more on CARD_FLOOR_N+ settled
# groups is the signal to retire the rule, the same test the Daily List
# applies to a sport. The page says which side of the line the Card is on.
CARD_FLOOR_Z, CARD_FLOOR_N = -2.0, 50
# 29 Oct 2026, Douglas, "how to best serve groups each day to maximise a
# return": more groups, not longer ones. With a per-leg edge, a second 2x and
# 3x from the picks the first pair left over carry the same expected return
# per unit over more independent shots, so a week is smoother. Up to
# CARD_MAX_GROUPS a day, each from fixtures no other group uses, built in
# order 2x, 3x, 2x, 3x (seq 1, 1, 2, 2); a seq-2 group clears the same floor
# and range. Staking: CARD_STAKE units on each kind, shown on the page
# (two on a 2x, one on a 3x: most of the return for half the swing).
CARD_MAX_GROUPS = 6     # 4 until 10:05 on 29 Oct 2026; more groups at a positive edge is more return
# 29 Oct 2026, Douglas: "remove all locks ... worldwide games over a 24 hour
# period ... the ability to place at any time and for the days ahead". There
# is no clock lock any more. A group is open until its first kick-off: every
# build re-checks it (recheck_card: it holds unless a pick fails the rule,
# so it does not reshuffle under someone who has placed it) and rebuilds its
# bench; at the first build after its first kick-off it is frozen as last
# published and archived. The record's honesty is unchanged: what is graded
# is what was published before the first game started. Cards are built for
# today and the next DAYS_AHEAD days. The old-window groups of this morning
# are left off the page for this date (archive and record unchanged).
CARD_TRANSITION = {"2026-10-29"}

def first_kick(g):
    """A group's lock: its first kick-off, as a UTC datetime, or None."""
    ts = [parse(l.get("when")) for l in g.get("legs") or []]
    ts = [t for t in ts if t]
    return min(ts) if ts else None
CARD_STAKE = {"Card 2x": 2, "Card 3x": 1}
CARD_DRIFT = 0.10   # a published group holds while its combined price stays within 10% of its band (30 Oct 2026)
# 24 Dec 2026 (Douglas, asked "stop the Card, which is down 53%, take it out of
# your email and retire the Slip?": "yes"): the build makes no new Card group. A
# group already published stays as shown until it starts and is graded
# (card_held), and the record stays. build_card and every replay are untouched,
# so CARD_ON = True brings it back. claude/card-stopped-2026-12-24.md
CARD_ON = False
CARD_STOPPED = "2026-12-24"
CARD_RULE = 14    # 2: sport rule; 3: one window, bookOdds, bench; 4: core leagues only (29 Oct 2026); 5: gap capped at 10 under (31 Oct 2026); 6: opposition priced 9+ (6 Nov 2026); 7: the model's own picks (11 Nov 2026); 8: Card 2x only (11 Nov 2026); 9: the context check vetoes (11 Nov 2026); 10: tennis at 85%+ (11 Nov 2026); 11: wider leagues on (11 Nov 2026); 12: football opposition priced 5.0+ (16 Nov 2026); 13: no bookmaker condition, the model alone (17 Nov 2026); 14: rule 8's constants (the model at or above the bookmakers, core leagues, tennis 75%+, 2x alone, no two-day groups), the best rule on the whole archive (19 Nov 2026)
# 11 Nov 2026, Douglas: "I want the model to pick higher than the bookmakers
# also - I need wins", and on the choice put to him (make the Model card the
# Card, stake both, or wait for the 30 Nov review): "The model rules. Then
# it's about finding a good edge." So from CARD_RULE 7 the Card is built by
# the Model card's rule (model_fault): a priced core-league or CARD_SPORT_MIN tennis (85%+ since 11 Nov 2026) /
# NBA / rugby pick at 1.15-1.90 the model rates 60%+ and at or above the
# bookmakers' chance, the group's chance the model's own (as_model), staked
# as before. The evidence at the switch, all under the 30 Nov gate: live on
# paper the Model card won 6 of 14 groups (+19%), its picks 34 of 42 (81%),
# against the Card's 11 of 35 (-12% flat, -19% at its stakes); the pool replay
# 7 of 12 v 4 of 10 (claude/card-modelcard-2026-11-10.md); but football-data
# 2025-26 -8.2% on 70 groups, where picks the model rates above the market
# landed at the market's rate. The owner's call, not a gate pass. The rule 6
# Card is kept as the replay variant `rule6` (tools/card_replay.py), and the
# separate paper Model card stops (it would repeat the Card).
# claude/card-model-rules-2026-11-11.md. False returns to rule 6.
CARD_MODEL_RULE = True
# The edge the model must have over the bookmakers' chance on a Card pick
# under CARD_RULE 7 (0: at or above them). Variants m7edge* in card_replay.
# 17 Nov 2026 (CARD_RULE 13), Douglas: "forget about comparison to bookies
# ... let's just follow the model", then "just drop both of those": None
# switches the value demand off, so a Card pick is chosen on the model's
# number alone and the bookmakers' chance is never read. The owner's call
# against the record (picks the model rates 5-10 points above the price's
# chance landed 56%, -13.5% a leg; 10+ above 49%): the model's calibration
# is trusted as a whole. Rule 12 is replayed as `rule12`; 0.0 restores it.
# claude/card-rule13-model-only-2026-11-17.md.
# 19 Nov 2026 (CARD_RULE 14), Douglas, shown every rule rebuilt on the whole
# archive (claude/card-rules-timeline-2026-11-19.md): "let's then group to
# rule 8". Rule 8's constants are set live: the value demand back on (0.0),
# core leagues only, tennis at 75%+, the 2x alone, no two-day groups. On the
# pool at the switch rule 8 was 8 groups, 5 won v 3.2 expected, +64%, legs
# +14% a leg (24); rule 13 46 groups, -4%. The owner's call on a small
# sample; rule 13 is kept as the replay variant `rule13`.
# claude/card-rule14-rule8-2026-11-19.md.
CARD_MODEL_EDGE = 0.0
# 15 Nov 2026 (claude/card-m7opp-2026-11-15.md): the opposition's price as a
# condition on the model's own picks. Rule 6's opposition 9+ is the one Card
# condition that held in all five football-data seasons (511 legs, 83.8% v
# 76.2% quoted), but model_fault never read it, so under rule 7 the Card took
# VVV-Venlo (opposition 4.83) and the like. Empty: live unchanged. The
# variants m7opp9 and m7opp5 (tools/card_replay.py, card_legs_history.py
# cardM7) set it, pre-registered before any result; a live change needs the
# gate. Football only, as for CARD_OPP_MIN.
# 16 Nov 2026, CARD_RULE 12 (Douglas, on the group record: "what can you do
# here to actually win"; on the proposal, "Yes"): set live at 5.0 (4/1), the
# m7opp5 variant, before its 100-pool-leg gate. The owner's call on the
# evidence: five football-data seasons +17.5% v +9.6% pooled on 450 legs,
# p(worse) 0.014, ahead in all five; the pool 33 legs, p 0.07. Rule 11 (no
# opposition condition) is replayed as `m7noopp`; {} rolls it back.
# claude/card-opp5-list2x-2026-11-16.md.
# 17 Nov 2026 (CARD_RULE 13): emptied with CARD_MODEL_EDGE, Douglas's call
# ("I'm obviously still going to win if we are high confidence"); the floor
# lived one day. `rule12` replays it at 5.0.
CARD_MODEL_OPP_MIN = {}
# 7 Dec 2026 (claude/card-near-market-2026-12-07.md): a ceiling on how far the
# model may sit above the bookmakers' chance. The value demand (CARD_MODEL_EDGE)
# asks the model to be at or above them and sets no top, so a pick the model
# rates 15 points over the price reaches the Card. On the site's own record
# such picks land at the bookmakers' rate, not the model's: 60%+ football
# picks 0 to 5 points above landed 75.0% (192, +3.2% at the best price), 5 to
# 10 above 66.5% v the model's 70.3% (194, -2.9%), 10 to 15 above 60.0% v
# 68.8% (85; claude/model-above-market-2026-11-30.md); the Bookies mark's 495
# picks 10+ above landed 54.9% v the model's 73.0% (z -9.0). None: live
# unchanged. The variants m7near5 (0.05, the Edge flag's MULT_ABOVE_BOOK) and
# m7near10 (0.10, the Bookies mark's line) set it, pre-registered before any
# group replay; a live change needs the gate.
CARD_MODEL_ABOVE_MAX = None
# 8 Dec 2026 (claude/card-builder-fair-2026-12-08.md): which chance the Card's
# builder maximises when it chooses among the legs the rule admits. "model"
# (live): the model's own, so of two admitted legs at one price the one the
# model rates higher wins, and with it the leg where the model is most likely
# to be wrong (the chosen legs landed 33 of 56 v the model's 41.9 while the
# rule's 168 others landed on the model, claude/card-builder-choice-2026-12-08.md).
# "fair": the bookmakers' fair chance; "half": halfway between the two. The
# group's quoted chance, its floor and every leg's `p` stay the model's: this
# changes only which admitted group is chosen. Pre-registered as the replay
# variants m7pickfair and m7pickhalf; a live change needs the gate and Douglas.
CARD_CHOOSE_BY = "model"
# 11 Nov 2026 (CARD_RULE 8), Douglas: "Just do better on the groups." The
# kinds the Card builds. Six pre-registered shapes of the rule 7 Card were
# replayed (tools/card_replay.py m7*, tools/card_legs_history.py cardM7):
# only dropping the 3x was ahead everywhere it could be measured. Football-
# data, the model's picks, 2x only v live: 2022-23 +28.7% v +31.1%, 2023-24
# -36.6% v -34.3%, 2024-25 -0.4% v -17.9%, 2025-26 +22.0% v -6.3%; pooled
# +9.6% on 324 units v -3.3% on 409. The 3x under rule 7 won 4 of 32, 10 of
# 24, 2 of 11 and 4 of 45 (one positive season in four). The pool (14 days,
# every sport): 2x only 8 of 12 groups, +69%, v live 10 of 23, +37%, paired
# p(worse) 0.29 (0.16 at first prices only), 36 legs. A 2x group won 41-55%
# of the time in three seasons of four, a 3x 9-42%. Under the 100-leg pool
# gate; the replay agrees in three full seasons of four, so the build session
# took it on Douglas's instruction. The 3x stays in CARD_KINDS (ranges, the
# record, the page); `with3x` replays it. claude/card-2x-only-2026-11-11.md.
CARD_BUILD = ("Card 2x",)

def built_kinds():
    """The Card kinds build_card makes (CARD_BUILD), in CARD_KINDS order."""
    return [k for k in CARD_KINDS if k[0] in CARD_BUILD]
UK = ZoneInfo("Europe/London")
RISK.update({"Card 2x": "Pays 2x+", "Card 3x": "Pays 3x+"})
MIN_CHANCE.update({n: f for n, _, _, f in CARD_KINDS})
CARD_RANGE = {n: (lo, hi) for n, lo, hi, _ in CARD_KINDS}
# 31 Oct 2026, Douglas: "the whole point is that our model is meant to pick
# winners". The Model card: the model's own picks, built beside the Card on
# paper every day, never staked or pushed, graded apart (cardModel). Same
# price band and kinds; a leg is a core-league / CARD_SPORT_MIN tennis pick the MODEL
# rates 60%+ and at or above the bookmakers' chance (the model's own value
# call), and the group's chance is the model's number, not the market's. If
# these beat the price over the month, the Card changes.
MODEL_KINDS = [("Model 2x", 2.0, 3.0, 0.30), ("Model 3x", 3.0, 4.6, 0.18)]
RISK.update({"Model 2x": "On paper, the model's own picks", "Model 3x": "On paper, the model's own picks"})
MIN_CHANCE.update({n: f for n, _, _, f in MODEL_KINDS})
CARD_RANGE.update({n: (lo, hi) for n, lo, hi, _ in MODEL_KINDS})
def is_model(name): return str(name).startswith("Model")

# 16 Nov 2026 (claude/card-opp5-list2x-2026-11-16.md), Douglas: "look at the
# daily list and reserve - why are not mirroring that's success". The List
# 2x: the Daily List's own picks priced LIST_ODDS_MIN+, strongest on the model
# first, added one at a time until the slip pays 2x. On paper every day,
# never staked or pushed, graded apart (cardList), so the Card and a slip of
# the list's own winners are compared on results rather than argued. Not a
# rule the evidence backs yet: list picks land 87.5% but returned -1.6% a
# pick at their prices (results ledger, 16 Nov), and each extra pick adds
# the bookmaker's margin again.
# 17 Nov 2026, Douglas, after a List-built slip won at 5.14: "there's got to
# be a way where we can have at least one or two cards a day just made up of
# the daily list picks ... just having no cards is awful". The pattern review
# (claude/list-card-2026-11-17.md): the list lands as quoted in every cut
# (sport, side, band, price, family, weekday, window, model v price); no
# segment beats the price. So the List card is not a value rule, it is the
# list's own winners combined, with its tested chance shown. Two kinds, each
# (name, target price, lowest leg price, most legs): the List 2x as before,
# and the List long, up to LIST_LONG_LEGS legs at any price, so a day whose
# list is all short favourites still has a card. College sports are left
# out (LIST_SPORTS_OFF): rarely priced in the UK, and under quote away.
# 6 Dec 2026 (claude/short-legs-2026-12-06.md), Douglas, after Virtus 2-2
# Murata at 1.07 lost him an eight-fold whose three legs under 1.10 had added
# a fifth to the payout: "Yes" to no leg under 1.10 in any slip the site
# builds. SLIP_ODDS_MIN is that floor. The List long had taken any price, and
# that day's carried Johor at 1.04 and Virtus at 1.05; it now starts at the
# floor, as the Daily 2x always has (DAILY_ODDS_MIN). On the results ledger
# list picks under 1.10 won 345 of 359 and returned 353.52 for 359 staked:
# one in twenty-six loses, and each adds pennies. The owner's call, not a
# gate pass (the List long's own record is four groups); `LIST_KINDS` with
# 1.0 for the List long rolls it back.
SLIP_ODDS_MIN = 1.10
LIST_KINDS = [("List 2x", 2.0, 1.15, 6), ("List long", 2.0, SLIP_ODDS_MIN, 10)]
LIST_ODDS_MIN = 1.15
LIST_LEGS_MAX = 6
LIST_LONG_LEGS = 10
LIST_SPORTS_OFF = {"ncaab", "cfb"}
RISK.update({"List 2x": "On trial: the list's picks, 1.15+", "List long": f"On trial: the list's picks, {SLIP_ODDS_MIN:.2f}+"})
def is_list(name): return str(name).startswith(("List", "Daily"))
def is_list_long(name): return str(name) == "List long"

# 17 Nov 2026 (claude/daily-2x-2026-11-17.md), Douglas: "we have to have one
# card every day ... aiming for above a 2x is our benchmark ... anything under
# 1.10 is just pointless". The Daily 2x: one slip a UK day, the model's
# strongest picks first, each priced DAILY_ODDS_MIN+ by a bookmaker, added until
# the slip pays DAILY_TARGET, as many picks as it takes up to DAILY_LEGS_MAX.
# Picks come in tiers (DAILY_TIERS): the Daily List, then the reserve, then the
# day's football picks at DAILY_FB_MIN+ on the model (football the deepest
# board), then any other sport at DAILY_ANY_MIN+. Replayed on the results ledger
# (3 Oct to 16 Nov, list and reserve, strongest first, 1.10+): 28 of 33 days
# had a slip, 14 won (50%), +22% at the recorded price, 3.9 picks a slip;
# strongest-first beat shortest-price-first (36%) on the same picks. College
# sports stay out: 1.15+ college basketball list and reserve picks landed
# 57-64% against 76-84% priced. A day that cannot reach 2x in any tier still
# gets its strongest slip, marked short. Graded on its own line (cardDaily);
# staking is the reader's.
DAILY_NAME = "Daily 2x"
# 30 Dec 2026 (claude/list-agreement-2026-12-30.md), Douglas, shown the slip at
# 17 of 43 won and down 12%, and the best of sixteen shapes replayed over five
# football-data seasons: "Yes". DAILY_RULE 2: football favourites at 1.10 to
# 1.40 with the other side at 9.0 or longer, in the divisions that were tested
# (edge_leagues), strongest first by the average of the model's chance and the
# bookmakers', until the slip pays 2x, six at most: 71 of 143 won, +11% at the
# average price and +23% at the best, ahead in four seasons of five, about 29 a
# season. The best of sixteen, so expect less. A day that cannot make it has no
# slip. Rule 1 (daily_group_v1) stays for its record and its replay.
DAILY_RULE = 2
DAILY_ODDS = (1.10, 1.40)
DAILY_OPP_MIN = 9.0
DAILY_SLIP_MAX = 6
DAILY_TARGET = 2.0
DAILY_ODDS_MIN = 1.10
DAILY_LEGS_MAX = 8
DAILY_FB_MIN = 0.65
DAILY_ANY_MIN = 0.65
DAILY_SPORTS_OFF = {"ncaab", "cfb"}
DAILY_TIERS = ("list", "reserve", "football", "any")
RISK[DAILY_NAME] = "On trial: short favourites, the other side 9.0+"
def is_daily(name): return str(name) == DAILY_NAME

def daily_tier(l):
    if l.get("turned"): return None      # 9 Dec 2026: the model backs the other side (rated_bits)
    if l.get("list"): return "list"
    if l.get("reserve"): return "reserve"
    if l.get("sport") == "football" and (l.get("pModel") or 0) >= DAILY_FB_MIN: return "football"
    if (l.get("pModel") or 0) >= DAILY_ANY_MIN: return "any"
    return None

def daily_group(L, after):
    """The Daily 2x from a day's legs under DAILY_RULE 2, or None: no slip is
    made short, and none on a day whose picks do not reach DAILY_TARGET."""
    cands, codes = [], edge_leagues()
    for l in L:
        if (l.get("sport") != "football" or l.get("turned") or l.get("est") or l.get("code") not in codes
                or not DAILY_ODDS[0] <= (l.get("odds") or 0) <= DAILY_ODDS[1] or (l.get("opp") or 0) < DAILY_OPP_MIN
                or not l.get("when") or (parse(l["when"]) or after) < after or slips_fault(l) or book_doubt(l)):
            continue
        cands.append(as_model(l))
    mean = lambda l: l["pModel"] + (l.get("fair") or l.get("implied") or 1 / l["odds"])
    cands.sort(key=lambda l: (-mean(l), l["when"]))
    legs_, seen, o = [], set(), 1.0
    for l in cands:
        if l["event"] in seen: continue
        legs_.append(dict(l)); seen.add(l["event"]); o *= l["odds"]
        if o >= DAILY_TARGET or len(legs_) >= DAILY_SLIP_MAX: break
    if o < DAILY_TARGET: return None
    return daily_slip(legs_, o, DAILY_RULE)


def daily_group_v1(L, after):
    """Rule 1, 17 Nov to 30 Dec 2026: the Daily 2x from a day's legs (see DAILY_*): tier by tier, strongest
    first within a tier, until the price reaches DAILY_TARGET. Always returns
    a slip when any pick qualifies; short=True when it stops below 2x."""
    cands = []
    for l in L:
        t = daily_tier(l)
        if (t is None or l.get("est") or not l.get("odds") or l["odds"] < DAILY_ODDS_MIN
                or l.get("sport") in DAILY_SPORTS_OFF or (parse(l.get("when")) or after) < after):
            continue
        if slips_fault(l): continue      # 6 Dec 2026: a pick the context check marks "Not for slips"
        m = as_model(l); m["tier"] = t; cands.append(m)
    cands.sort(key=lambda l: (DAILY_TIERS.index(l["tier"]), -l["pModel"], -l["odds"], l.get("when") or "9"))
    legs_, seen, o = [], set(), 1.0
    for l in cands:
        if l["event"] in seen: continue
        legs_.append(dict(l)); seen.add(l["event"]); o *= l["odds"]
        if o >= DAILY_TARGET or len(legs_) >= DAILY_LEGS_MAX: break
    if not legs_: return None
    return dict(daily_slip(legs_, o, 1), tiers=sorted({l["tier"] for l in legs_}, key=DAILY_TIERS.index))


def daily_slip(legs_, o, rule):
    legs_.sort(key=lambda l: l.get("when") or "9")
    fair = [l.get("fair") for l in legs_]
    return {"name": DAILY_NAME, "risk": RISK[DAILY_NAME], "band": [DAILY_TARGET, None], "minChance": 0,
            "odds": round(o, 2), "p": round(math.prod(l["pModel"] for l in legs_), 4),
            "pFair": round(math.prod(fair), 4) if all(f is not None for f in fair) else None,
            "implied": round(math.prod(l.get("implied") or 1 / l["odds"] for l in legs_), 4),
            "estimates": 0, "basis": "model", "rule": rule, "wide": False, "legs": legs_, "tested": list_tested(legs_),
            "short": o < DAILY_TARGET,
            "bestOdds": round(math.prod(max(l.get("best") or l["odds"], l["odds"]) for l in legs_), 2)}


def list_tested(legs_):
    """The chance a List group lands on the results ledger's own landed rates
    by sport and price band (slip.band_rates, 50+ graded picks a band, else
    the pooled band), beside the model's number; None when a leg's band is
    untested. A tally, never a fit."""
    try:
        import slip as SL
        rows = (SL._load(os.path.join(HERE, SL.LEDGER), {}) or {}).get("rows") or []
        rates = SL.band_rates(rows)
    except Exception:
        return None
    ch = 1.0
    for l in legs_:
        try:
            import slip as SL
            c, _, _ = SL.leg_chance(l.get("sport"), SL.band_of(l["odds"]), rates)
        except Exception:
            c = None
        if c is None: return None
        ch *= c
    return round(ch, 4)

def is_card(name): return str(name).startswith("Card")

def uk_slot(l):
    """(UK date, window name) of a leg's kick-off, or None without a time."""
    t = parse(l.get("when"))
    if not t: return None
    u = t.astimezone(UK)
    for n, a, b in CARD_WINDOWS:
        if a <= u.hour < b: return u.date().isoformat(), n
        # a window that runs past midnight: the early hours belong to the day before
        if b > 24 and u.hour < b - 24:
            return (u.date() - timedelta(days=1)).isoformat(), n
    return None

def lock_time(date, window):
    """When a window's groups freeze, as a UTC datetime."""
    d = datetime.fromisoformat(date).date()
    if window == "Overnight":      # the pre-29 Oct 2026 windows, kept for the record
        loc = datetime(d.year, d.month, d.day, 21, 0, tzinfo=UK) - timedelta(days=1)
    else:
        loc = datetime(d.year, d.month, d.day, 7, 0, tzinfo=UK)
    return loc.astimezone(timezone.utc)

def window_end(date, window):
    d = datetime.fromisoformat(date).date()
    end = dict((n, b) for n, _, b in CARD_WINDOWS).get(window, 24)
    base = datetime(d.year, d.month, d.day, tzinfo=UK) + timedelta(hours=end)
    return base.astimezone(timezone.utc)

def card_dates(dates, now, prev=None):
    """The UK days the build makes cards for: the board's dates, led by the
    day before while its window is still open (until 07:00 UK, 26 Nov 2026).
    The Card's day runs 07:00 to 07:00, but the build began at today's UK
    date, so from midnight to 07:00 the day before was no longer built: a
    group whose picks all start in those hours (NBA, the Americas) was never
    held to its first kick-off, never locked and never archived. On 25 Nov
    the page built Warriors, Grizzlies and Toluca (01:00 to 03:00 UTC on the
    26th) on every build of the day; the 00:10 build dropped it and the
    record shows the day empty. claude/card-overnight-day-2026-11-26.md"""
    first = datetime.fromisoformat(dates[0]).date()
    yday = (first - timedelta(days=1)).isoformat()
    keep = set()
    if any(now < window_end(yday, w) for w, _, _ in CARD_WINDOWS):
        keep.add(yday)
    # 26 Nov 2026 (second fix): any earlier day the last build still showed
    # with a group not yet locked stays until each one locks (and is archived)
    # or is withdrawn, at any hour. A group whose first pick starts after the
    # last build of its window (a 06:30 start before the 07:40 build, or a
    # build GitHub ran late or skipped) was lost the same way: from 28 Oct to
    # 25 Nov five groups were open at the last build of their day (build logs).
    for d, day in (prev or {}).items():
        if d < dates[0] and any(open_group(g) for g in day.get("groups") or []):
            keep.add(d)
    return sorted(keep) + list(dates)

def open_group(g):
    """A published group that has not locked: it still has to reach the archive."""
    return not g.get("locked") and g.get("status") not in ("underway", "locked", "late")

# 25 Oct 2026, Douglas: "There is no daytime and evening bets. There needs to
# be some even if they update on later rebuilds." When the full rule fills
# neither kind in a window, the window takes the best group under the wider
# rule: picks priced 1.08 to 2.10 at the bookmakers' 55%+, three to five of
# them (short favourites need a fifth to reach 2x). The model still may
# not sit more than 5 points above the market (the weekend's losing pattern).
# Wider groups are labelled, rebuilt on every build until the lock, replaced
# by a full-rule group as soon as one can be made, and graded apart
# (cardWide) so the full rule's record stays clean.
CARD_WIDE_ODDS = (1.08, 2.10)
CARD_WIDE_LEGS = (3, 4, 5)
CARD_WIDE_FAIR_MIN = 0.60   # 0.55 until 11 Nov 2026 (CARD_WIDE_RULE 2)
# 11 Nov 2026, Douglas, on Saturday 14 Nov's filler (Luton, Southend, Almere
# City): "I don't fancy Luton or Southend at all ... I really like Almere
# City. Make sure all picks are more like Almere." Luton was a thin favourite
# (the bookmakers 56%); Almere a 65% favourite the model agreed with. On the
# site's archive and pool, football legs the wider rule admitted (30 Sep to
# 14 Nov): bookmakers under 60% landed 57.9% v 57.3% quoted, singles -6.3%
# (107 legs); 60%+ with the model within 5 points +0.9% (82); 60%+ with the
# model 5-10 under +7.4% (55); 10+ under -3.2% (77). So the filler's floor
# rises to the full rule's 60%. Southend (the bookmakers 66%, the model 59%,
# 8 under) still qualifies: its band was the best one, so the evidence does
# not support refusing it. Thin samples; the owner's call with the archive
# pointing the same way. The full rule is unchanged, so CARD_RULE is not
# bumped; wider-rule groups carry wideRule, tallied in cardWideByRule.
# claude/card-filler-like-almere-2026-11-11.md.
CARD_WIDE_RULE = 2      # 1: bookmakers 55%+ (25 Oct to 11 Nov 2026); 2: bookmakers 60%+
# 11 Nov 2026, Douglas, after Monday 9 Nov's two wider-rule groups lost (2.01,
# 3.07): "The groups must win at all costs. The source of truth is my model.
# But the groups need to surface games that will win." The filler is the one
# part of the Card chosen on the bookmakers' numbers rather than the model's,
# and its record is the weakest: live 1 of 3, the pool replay 2 of 12 won v
# 4.14 expected (-54%), football-data at or under the price. So it is off: a
# day the model's picks leave empty stays empty. The pre-registered drop
# (100 pool legs, p(worse) 0.70+) was not reached; the owner's call. The code
# and the record (cardWide, cardWideByRule) stay; the replay keeps `fillwide`.
# Set True to bring it back. claude/card-filler-off-2026-11-11.md.
CARD_FILLER = False
# 12 Nov 2026, Douglas: "if you can't make a card on 1 day - then look to the
# next day ahead to combine fixtures to be able to create a card." When a
# day's picks make no group, the build tries one from that day's qualifying
# picks and the next day's together (at least one from the first day), under
# the same rule: the model's own picks, 2x, three to five, two a competition
# at most, the context check. It is the first day's group (archived and
# graded there), open until its first start like any other, and the next
# day's picks it takes are not used again on that day's own Card. Marked
# `span` and tallied apart (`cardSpan`). The owner's call; tools/card_replay.py's
# live spans too since 17 Nov 2026 and `nospan` replays the rollback.
# claude/card-span-2026-11-12.md, claude/card-replay-live-span-2026-11-17.md.
CARD_SPAN = False   # 19 Nov 2026 (CARD_RULE 14): rule 8 ran without two-day groups, and was measured without them; True from 12 to 19 Nov
# 11 Nov 2026, Douglas: "with added human contextual review it does much
# better. I need the groups to have the same contextual reading ... I want
# this contextual review now. But also just a better understanding of the
# numbers ... goals and points." Every pick the Card's rule admits is read
# by Claude with live web search (context_review.py: team news, rotation,
# motivation, table, goals, last five); a pick it reads "against", with a
# source, is kept off the Card and a substitute takes its place. The owner's
# call, untested: it cannot be replayed on past seasons, so every verdict is
# archived (`context` on pool and Card legs) and graded forward
# (cardContext). Set False to stop the veto; the reads still show.
# claude/context-check-2026-11-11.md.
CARD_CONTEXT = True
CX_LIST_MIN = None   # 12 Nov 2026: Daily List picks at 75%+ got a context read (display only); off since 15 Nov 2026
                     # (Douglas: the API allowance ran out; roll back what makes the calls): Card picks only. 0.75 restores it.
# 6 Dec 2026 (Douglas, after Lens 0-1 Le Havre sank an eight-fold: "There
# should have been more research behind the rating that would suggest lens
# might not win", then "Yes build all"): the check commits to a call (banker,
# doubt, avoid: context_review.RULE 2) and
#   - every Daily List pick, and every reserve pick at CX_RESERVE_MIN+, that a
#     bookmaker prices at CX_ODDS_MIN+ is read as well as the Card's picks
#     (cx_wanted), on the cheaper model, inside the allowance the Card's reads
#     already had (context_review.DAILY_READS, LIST_SHARE of it): the picks he
#     can and would bet, the strongest first, as far as the day's share goes;
#   - a doubt, as an avoid always has, keeps a pick off the Card, and both
#     keep it off the Daily 2x and the List card (CARD_CONTEXT_DOUBT,
#     slips_fault): the page marks such a pick "Not for slips", and a slip the
#     site builds itself has to agree. Only a RULE 2 verdict counts: the
#     "caution" of before hedged (nine of 5 Dec's eleven reads), and the pool's
#     archived rows carry no `rule`, so no replay of an earlier day changes.
# The owner's call, untested like rule 9's veto and graded forward the same
# way (context_record's `rule2`); CARD_RULE is not moved, as rule 9's veto is
# not a replay variant either (card_replay.RULES). False restores the veto to
# an avoid alone. claude/context-calls-2026-12-06.md.
CX_LIST = True
CX_RESERVE_MIN = 0.70
CX_ODDS_MIN = 1.10
# 15 Dec 2026: the pre-registered calls tripwire fired (card_review_post
# CALLS_REVIEW_AT 50): 54 settled doubts and avoids landed 80% against the
# model's 79% (review of 15 Dec; it had fired on 13 and 14 Dec too, with no
# session acting). Doubts alone 34 of 45 (76% v 80%, z -0.83), avoids 9 of 9.
# So a doubt no longer keeps a pick off any slip; an avoid still does. The
# one switch: context_review.off_slips reads it (slip.py, scale.py, notify.py),
# the page and the email read `cxDoubt` in groupings-data.js. True restores
# "Not for slips" on a doubt. claude/context-doubt-off-2026-12-15.md.
CARD_CONTEXT_DOUBT = False

def rated_p(l):
    """A leg's published rating: the page's number, which the context check's
    floors are set on (the desk filters on it too). The model's own number
    when the learning loop left the row alone."""
    return l.get("pRated") if l.get("pRated") is not None else (l.get("pModel") or 0)

def cx_wanted(l):
    """Whether a pick off the Card is read by the context check: on the Daily
    List, or the reserve at CX_RESERVE_MIN+, with a real bookmaker price of
    CX_ODDS_MIN+ (a pick nobody prices cannot go on a slip, and one under
    1.10 adds nothing to it)."""
    if not CX_LIST: return False
    if l.get("est") or not l.get("odds") or l["odds"] < CX_ODDS_MIN: return False
    if l.get("list"): return True
    return bool(l.get("reserve")) and rated_p(l) >= CX_RESERVE_MIN

def cx_desk(l):
    """6 Dec 2026 (Douglas: "Can I have it for all list picks above 70%?"):
    whether a pick is one the desk reads (context_review.DESK_MIN): on the
    Daily List or the reserve at 70%+, priced or not. Such a leg takes the
    desk's read when there is one; the API is asked only for the legs
    cx_wanted or the Card's rule admit."""
    try:
        import context_review as CX
        floor = CX.DESK_MIN
    except Exception:
        floor = 0.70
    return bool(l.get("list") or l.get("reserve")) and rated_p(l) >= floor

def slips_fault(l):
    """Why the context check keeps a pick off the site's own slips, or None:
    an avoid always, a doubt while CARD_CONTEXT_DOUBT (both RULE 2 calls)."""
    cx = l.get("context") or {}
    try:
        import context_review as CX
        call = CX.call_of(cx)
    except Exception:
        call = None
    if call == "avoid" or (call == "doubt" and CARD_CONTEXT_DOUBT):
        return f"{l.get('pick')}: the context check calls it {'an avoid' if call == 'avoid' else 'a doubt'}: {cx.get('reason') or 'see the sources'}"
    return None

def book_doubt(l):
    """30 Dec 2026 (Douglas: "Yes, all four"): the bookmakers rate the pick 10+
    points under the model (agree.DOUBT), so no slip the site builds takes it.
    Apart from slips_fault, which the stopped Card's rules and replays read."""
    import agree
    return not l.get("est") and agree.doubted(l.get("pModel"), l.get("odds"), l.get("fair"))

def core_league(code):
    """A core football league: in engine.LEAGUES, not the API-Football wider
    set (af.*), not a cup, not an international competition."""
    if not code or str(code).startswith("af."): return False
    try:
        import engine as E
        m = E.LEAGUES.get(code)
    except Exception:
        return False
    return bool(m) and not m.get("cup") and not m.get("international")

def card_league(code):
    """A league the Card may take football from: a core league, or a wider
    API-Football league that is not a cup (29 Oct 2026). Cups and
    internationals are out either way."""
    if core_league(code): return True
    if not code or not str(code).startswith("af."): return False
    try:
        import sources as S_
        return code not in S_.AF_CUPS and code not in getattr(S_, "AF_NEW", set())
    except Exception:
        return False

def card_fault(l, wide=False):
    """Why a leg cannot go on the Card, in plain words, or None."""
    lo_hi, fair_min = (CARD_WIDE_ODDS, CARD_WIDE_FAIR_MIN) if wide else (CARD_ODDS, CARD_FAIR_MIN)
    if l.get("listOff"): return f"{l['pick']}: its sport is off the Daily List on its live record"
    if l.get("sport") in CARD_SPORTS_OFF: return f"{l['pick']}: its sport is off the Card on its live record"
    if CARD_MODEL_RULE and not wide:
        # 11 Nov 2026 (CARD_RULE 7): the model's own picks
        if l.get("timeEst"): return f"{l['pick']}: no order of play yet, the day is unconfirmed"
        # 19 Nov 2026: a leg with no start time can never be shown to have been
        # published before it (and never freezes its group), so it waits for one.
        if not l.get("when"): return f"{l['pick']}: no kick-off time or order of play yet, the start is unconfirmed"
        f = model_fault(l)
        if f: return f
        # 11 Nov 2026 (CARD_RULE 9): the context check (context_review.py)
        cx = l.get("context") or {}
        if CARD_CONTEXT and cx.get("verdict") == "against":
            return f"{l['pick']}: the context check reads against it: {cx.get('reason') or 'see the sources'}"
        # 6 Dec 2026: a doubt under the committed rubric is kept off too (CARD_CONTEXT_DOUBT)
        if CARD_CONTEXT: return slips_fault(l)
        return None
    if l.get("sport") == "football" and not (core_league(l.get("code")) if CARD_CORE_ONLY else card_league(l.get("code"))):
        return f"{l['pick']}: {l.get('comp') or l.get('code')} is outside the leagues the Card takes (cups and internationals landed under quote)"
    if CARD_UNDER_MARKET and not wide and l.get("sport") == "football" and l.get("fair") is not None and not l.get("est") \
            and l["pModel"] - l["fair"] > -CARD_UNDER_MARKET:
        return (f"{l['pick']}: the model ({pct(l['pModel'])}) is not at least {round(CARD_UNDER_MARKET * 100)} points under the "
                f"bookmakers ({pct(l['fair'])}); only picks the market rates clearly above the model landed above quote")
    if CARD_UNDER_MAX and not wide and l.get("sport") == "football" and l.get("fair") is not None and not l.get("est") \
            and l["fair"] - l["pModel"] >= CARD_UNDER_MAX:
        return (f"{l['pick']}: the model ({pct(l['pModel'])}) is {round((l['fair'] - l['pModel']) * 100)} points under the bookmakers "
                f"({pct(l['fair'])}), more than {round(CARD_UNDER_MAX * 100)}; that far under, the model has not rated the side (lost on every sample)")
    omin = CARD_OPP_MIN.get(l.get("sport"))
    if omin and not wide and not l.get("est"):
        if not l.get("opp"):
            return f"{l['pick']}: no bookmaker price for the opposition, so the Card cannot see how open the game is"
        if l["opp"] < omin:
            return (f"{l['pick']}: the opposition is priced {l['opp']:.2f}, under {omin:g}; with the other side that short the draw "
                    f"takes too much of the market (favourites with the opposition under 6 landed below quote, 9+ well above)")
    smin = CARD_SPORT_MIN.get(l.get("sport"))
    if smin and (l["pModel"] < smin or (l.get("hit") or 0) < smin):
        return (f"{l['pick']}: a {l['sport']} pick needs the model and its tested rate both at {pct(smin)}+ "
                f"(model {pct(l['pModel'])}, tested {pct(l.get('hit') or 0)})")
    if l.get("timeEst"): return f"{l['pick']}: no order of play yet, the day is unconfirmed"
    if l.get("est") or l.get("fair") is None: return f"{l['pick']}: no bookmaker price"
    if not lo_hi[0] <= l["odds"] <= lo_hi[1]:
        return f"{l['pick']}: price {l['odds']:.2f}, outside {lo_hi[0]:.2f} to {lo_hi[1]:.2f}"
    if l["fair"] < fair_min:
        return f"{l['pick']}: the bookmakers give {pct(l['fair'])}, under {pct(fair_min)}"
    if l["pModel"] < MULT_MODEL_MIN:
        return f"{l['pick']}: the model gives {pct(l['pModel'])}, under {pct(MULT_MODEL_MIN)}"
    if l["pModel"] - l["fair"] > MULT_ABOVE_BOOK:
        return (f"{l['pick']}: the model ({pct(l['pModel'])}) sits {round((l['pModel'] - l['fair']) * 100)} "
                f"points above the bookmakers ({pct(l['fair'])})")
    return None

# 10 Nov 2026, Douglas: "a green flag on fixtures that meet the optimal edge
# and opportunity". The one football condition that has held on bookmaker
# prices in every season tested is the favourite whose opposition is priced
# 9+ (five seasons, 511 under-market legs 83.8% v 76.2% quoted, +4% at the
# average price, +7% at the best; 2025-26 all 60%+ favourites at 1.15-1.90
# with the opposition 9+: 232 legs, 84.1% v 76.0%, +3.3% / +5.8%), and
# picks the model rates more than 5 points above the market land at the
# market's rate. So the flag is the Card's football leg without the
# under-market band (near-market picks did as well, claude/card-seasons-
# 2026-11-09.md): a football-data league (the ones priced in the replay), clean for the Daily List, the model's pick
# also the bookmakers' favourite, priced CARD_ODDS, the bookmakers 60%+, the
# opposition CARD_OPP_MIN+, the model no more than MULT_ABOVE_BOOK above the
# market. Display only, from prices the page already shows; the model never
# sees them. Football only: no other sport has a tested price condition.
# claude/edge-flag-2026-11-10.md. Bump EDGE_RULE when the conditions change.
EDGE_RULE = 2
# 11 Nov 2026, Douglas: "9-1 is too high - reduce", to 4/1 (decimal 5.0),
# after being shown the five-season bands (claude/card-seasons-2026-11-09.md:
# under-market legs with the opposition at 4-6 lost in all five seasons, 6-9
# about break-even, 9+ ahead in four of five). His call; the flag's own record
# (`edge_record`, by rule) and the weekly replay at this floor are the check.
# Rule 1 (9+) is the one the five-season numbers on the page describe.
EDGE_OPP_MIN = 5.0

def edge_leagues():
    """The leagues the evidence covers: football-data.co.uk's divisions
    (odds.DIVS), the 20 the five-season replay priced. Core leagues outside
    them (women's, the Americas, Russia, Norway) were never tested on price."""
    import odds as O_
    return set(O_.DIVS.values())

def _model_row(g):
    """A football row as the model alone made it (agree.rate_football)."""
    p = (g.get("model") or {}).get("p")
    return dict(g, p=p) if p else g

def edge_flag(g):
    """The green edge flag for one football fixture as build.py writes it
    (p as h/d/a, market avg / p as [h, d, a]), or None. The model's own
    numbers, whatever the row is published at."""
    g = _model_row(g)
    p, mk = g.get("p") or {}, g.get("market") or {}
    avg, fair = mk.get("avg"), mk.get("p")
    if not p or not avg or not fair or len(avg) != 3 or not all(avg): return None
    if g.get("celtic") or g.get("unrated") or g.get("why") not in CLEAN_WHY: return None
    if g.get("league") not in edge_leagues(): return None
    side = max(p, key=p.get)
    if side == "d": return None
    j = "hda".index(side); o = 2 - j
    if avg[j] > avg[o]: return None                       # the bookmakers' favourite too
    if not CARD_ODDS[0] <= avg[j] <= CARD_ODDS[1]: return None
    if fair[j] < CARD_FAIR_MIN: return None
    if avg[o] < EDGE_OPP_MIN: return None
    if p[side] - fair[j] > MULT_ABOVE_BOOK: return None
    best = (mk.get("best") or avg)[j]
    return {"side": side, "odds": round(avg[j], 2), "best": round(max(best, avg[j]), 2), "opp": round(avg[o], 2),
            "fair": round(fair[j], 4), "model": round(p[side], 4), "rule": EDGE_RULE}

def model_fault(l):
    """Why a leg cannot sit on the Model card (31 Oct 2026), or None. The
    model's own value call: its number at or above the bookmakers'."""
    if l.get("est") or not l.get("odds"): return f"{l['pick']}: no bookmaker price"
    if not (CARD_ODDS[0] <= l["odds"] <= CARD_ODDS[1]): return f"{l['pick']}: {l['odds']:.2f} is outside {CARD_ODDS[0]:.2f} to {CARD_ODDS[1]:.2f}"
    if l.get("sport") in CARD_SPORTS_OFF: return f"{l['pick']}: its sport is off the Card"
    # 11 Nov 2026: the league limit reads CARD_CORE_ONLY, as card_fault does,
    # so the replay and the funnel can relax it (`m7wide`); live is True, so
    # the Card is unchanged. Wider means card_league: no cups, no new leagues.
    if l.get("sport") == "football" and not (core_league(l.get("code")) if CARD_CORE_ONLY else card_league(l.get("code"))):
        return f"{l['pick']}: outside the core leagues"
    if l.get("sport") == "football" and l.get("why") not in CLEAN_WHY: return f"{l['pick']}: the Daily List excludes it"
    smin = CARD_SPORT_MIN.get(l.get("sport"))
    if smin and (l["pModel"] < smin or (l.get("hit") or 0) < smin): return f"{l['pick']}: a {l['sport']} pick needs {pct(smin)}+"
    if l["pModel"] < CARD_FAIR_MIN: return f"{l['pick']}: the model ({pct(l['pModel'])}) is under {pct(CARD_FAIR_MIN)}"
    if CARD_MODEL_EDGE is not None and l.get("fair") is not None and l["pModel"] < l["fair"] + CARD_MODEL_EDGE:
        return "{}: the model ({}) sees no value at the bookmakers' {}".format(l['pick'], *pct_pair(l['pModel'], l['fair']))
    if CARD_MODEL_ABOVE_MAX is not None and l.get("fair") is not None and l["pModel"] > l["fair"] + CARD_MODEL_ABOVE_MAX:
        return "{0}: the model ({1}) is more than {3} points above the bookmakers' {2}".format(l['pick'], *pct_pair(l['pModel'], l['fair']), round(CARD_MODEL_ABOVE_MAX * 100))
    omin = CARD_MODEL_OPP_MIN.get(l.get("sport"))
    if omin:
        if not l.get("opp"): return f"{l['pick']}: no bookmaker price for the opposition"
        if l["opp"] < omin: return f"{l['pick']}: the opposition is priced {l['opp']:.2f}, under {omin:g}"
    return None

# The Card's two bookmaker conditions as rule 12 ran them (16 Nov 2026), for
# the leg's `rule12Fault` under rule 13 and the `rule12` replay variant.
RULE12_PATCH = {"CARD_MODEL_EDGE": 0.0, "CARD_MODEL_OPP_MIN": {"football": 5.0}}

def fault_under(l, patch):
    """model_fault's verdict on a leg with the module constants in `patch`
    set for the call only (the live constants are restored whatever happens)."""
    g = globals(); saved = {k: g[k] for k in patch}
    try:
        g.update(patch); return model_fault(l)
    finally:
        g.update(saved)

# 1 Dec 2026 (Douglas, shown the rule with the best five-season replay on
# file: "add a filter tab for this somewhere on site so I can see what daily
# fixtures are included in this rule"): Lopsided. The Card's own leg rule for
# the model's picks with the football opposition at 5.0 or longer, the replay
# variant `m7opp5` (rule 12): core leagues, the price in CARD_ODDS, the model at
# CARD_FAIR_MIN+ and at or above the bookmakers' chance, nothing the Daily List
# excludes for blindness. On five football-data seasons that Card won 73 of 150
# groups, +17.5%, ahead of the Card without the floor in all five (p(worse)
# 0.014, 450 legs; claude/card-m7opp-2026-11-15.md). The three constants that
# define it are pinned here, so the flag is that rule whatever the live Card
# runs. Display only: a mark on the page's price entry (`lop`), read by the
# Show filter of that name; no Card, list, model or record reads it.
# claude/lopsided-filter-2026-12-01.md.
LOPSIDED_PATCH = {"CARD_MODEL_EDGE": 0.0, "CARD_CORE_ONLY": True, "CARD_MODEL_OPP_MIN": {"football": 5.0}}

def lopsided(l):
    """True when the rule above admits the leg. A leg missing anything the
    rule reads (a price, the model's number) is not known to pass: False."""
    if l.get("sport") != "football": return False
    try:
        return fault_under(l, LOPSIDED_PATCH) is None
    except (KeyError, TypeError):
        return False

def _pool_priced(r):
    """A pool row as it stood at its first real price: a row first archived as
    an estimate takes its `priced` block (archive_pool); with neither a real
    price nor the block it stays an estimate, which no price rule admits."""
    pr = r.get("priced") or {}
    return dict(r, **pr, est=bool(r.get("est")) and not pr)

def rule12_fault(l):
    """What rule 12's two bookmaker conditions alone say of a leg the live
    rule admitted (18 Nov 2026): the value demand, then the football
    opposition floor, at RULE12_PATCH's values, or None. For an archived
    rule 13 leg that lost its `rule12Fault` (recheck_card rebuilt legs from
    the board without it until 18 Nov), read from the leg as frozen at its
    start; the other conditions are not asked again, as the live rule
    passed them. claude/card-rule12-fault-recheck-2026-11-18.md."""
    edge = RULE12_PATCH["CARD_MODEL_EDGE"]
    if edge is not None and l.get("fair") is not None and l["pModel"] < l["fair"] + edge:
        return "{}: the model ({}) sees no value at the bookmakers' {}".format(l['pick'], *pct_pair(l['pModel'], l['fair']))
    omin = RULE12_PATCH["CARD_MODEL_OPP_MIN"].get(l.get("sport"))
    if omin:
        if not l.get("opp"): return f"{l['pick']}: no bookmaker price for the opposition"
        if l["opp"] < omin: return f"{l['pick']}: the opposition is priced {l['opp']:.2f}, under {omin:g}"
    return None

def keeps_rule12(wide=False):
    """True while the Card's legs carry `rule12Fault` (CARD_RULE 13)."""
    return bool(CARD_MODEL_RULE and not wide and CARD_MODEL_EDGE is None)

def as_model(l):
    """A leg as the Model card carries it: its chance is the model's own."""
    return dict(l, p=l["pModel"], basis="model")

def as_card(l, wide=False):
    """A leg as the Card carries it: the model's own chance under CARD_RULE 7
    (CARD_MODEL_RULE), the bookmakers' fair chance before it and for the
    wider-rule filler, which is still chosen on the bookmakers' numbers."""
    return as_model(l) if CARD_MODEL_RULE and not wide else as_mult(l)

def choose_p(l):
    """The chance the Card's builder maximises for a leg (CARD_CHOOSE_BY,
    8 Dec 2026): the model's own (live), the bookmakers' fair chance, or
    halfway between. A leg with no fair chance is chosen on the model's."""
    f = l.get("fair")
    if CARD_CHOOSE_BY == "fair" and f: return f
    if CARD_CHOOSE_BY == "half" and f: return (l["p"] + f) / 2
    return l["p"]

def best_card(L, used, after, name, wide=False, need=None):
    """The CARD_LEGS picks with the highest combined chance (bookmakers'
    fair; the model's own on a Model kind) whose combined price falls in
    the kind's range, or None. `need` (13 Nov 2026, CARD_SPAN): a leg test
    that at least one pick of the group must pass, applied inside the
    search, so a two-day group is the best one holding a pick of its own
    day rather than the best of both days, then refused when it held none."""
    lo, hi = CARD_RANGE[name]
    if is_model(name):
        cands = [as_model(l) for l in L if l["event"] not in used and model_fault(l) is None and (parse(l["when"]) or after) >= after]
    else:
        cands = [as_card(l, wide) for l in L if l["event"] not in used and card_fault(l, wide) is None
                 and (parse(l["when"]) or after) >= after]
    cp = choose_p if CARD_MODEL_RULE and not wide and not is_model(name) else (lambda l: l["p"])
    ranked = sorted(cands, key=lambda l: (-math.log(cp(l)) / math.log(l["odds"]), -cp(l)))
    cands = ranked[:CARD_POOL]
    if need is not None:   # a needed pick ranked past the pool still competes
        cands += [l for l in ranked[CARD_POOL:] if need(l)][:CARD_POOL // 4]
    # 29 Oct 2026: core-league picks first at an equal chance (the nudge is for
    # choosing only; the quoted chance is still the bookmakers')
    nudge = lambda l: cp(l) + (CARD_CORE_NUDGE if l.get("sport") == "football" and core_league(l.get("code")) else 0)
    top = None
    for k in (CARD_WIDE_LEGS if wide else CARD_LEGS):
        for c in itertools.combinations(cands, k):
            if need is not None and not any(need(l) for l in c): continue
            o = mult_combo(c, lo, hi)
            if o is None: continue
            p = math.prod(l["p"] for l in c)
            if p < MIN_CHANCE[name]: continue
            score = math.prod(nudge(l) for l in c)
            if not top or score > top[0] or (score == top[0] and o > top[3]): top = (score, p, c, o)
    if not top: return None
    _, p, c, o = top
    legs_ = sorted([dict(l) for l in c], key=lambda l: l.get("when") or "9")
    if keeps_rule12(wide):
        # 17 Nov 2026 (CARD_RULE 13): what rule 12 would have said of each
        # pick, kept on the leg so the review can split the groups without a
        # replay (claude/card-rule13-model-only-2026-11-17.md)
        for l in legs_: l["rule12Fault"] = fault_under(l, RULE12_PATCH)
    return {"name": name, "risk": "Wider rule" if wide else RISK.get(name), "band": [lo, hi], "minChance": MIN_CHANCE[name],
            "odds": round(o, 2), "p": round(p, 4), "implied": round(math.prod(l["implied"] for l in legs_), 4),
            "estimates": 0, "basis": "model" if is_model(name) or (CARD_MODEL_RULE and not wide) else "bookmakers",
            "rule": CARD_RULE, "wide": wide, "legs": legs_,
            "bestOdds": round(math.prod(max(l.get("best") or l["odds"], l["odds"]) for l in legs_), 2)}

def miss_of(l, f):
    """8 Dec 2026: what a published leg failed by, kept with the re-check
    log so a withdrawal says how far outside the rule the pick fell (the hold
    band, claude/card-withdrawn-margin-2026-12-08.md). `gap` is the value
    demand's margin in points: the model less the bookmakers' fair chance less
    CARD_MODEL_EDGE, negative when it failed."""
    m = {"pick": l.get("pick"), "fault": f}
    for k_, k in (("model", "pModel"), ("fair", "fair"), ("odds", "odds")):
        if l.get(k) is not None: m[k_] = l[k]
    if "sees no value" in f and l.get("pModel") is not None and l.get("fair") is not None:
        m["cond"] = "value"; m["gap"] = round((l["pModel"] - l["fair"] - (CARD_MODEL_EDGE or 0)) * 100, 2)
    return m

def recheck_card(g, L, detail=None):
    """An unlocked Card group against this build: every leg still on the
    board on the same side and passing card_fault, the group in range and
    above its floor. (group at today's prices, []) or (None, reasons).
    `detail`, when a list, takes one miss_of entry a failing leg (8 Dec 2026)."""
    if detail is None: detail = []
    if g.get("rule") != CARD_RULE:
        detail.append({"cond": "rule"}); return None, ["rebuilt under the current Card rule"]
    by = {(l["event"], l["pick"]): l for l in L}
    legs_, why = [], []
    for old in g["legs"]:
        cur = by.get((old["event"], old["pick"]))
        if cur is None:
            detail.append({"pick": old["pick"], "cond": "board"})
            why.append(f"{old['pick']}: no longer on the board for this day (moved, postponed, flagged or the model's side changed)"); continue
        if cur.get("est") and not old.get("est") and old.get("odds"):
            # 25 Oct 2026 (review bug 8): a price source that failed this build
            # is not a reason to drop an unlocked Card group. The last confirmed
            # price stands, flagged stale, until a build can read one again; the
            # model's side of the check still runs on this build's number.
            cur = stale_price(cur, old)
        if not cur.get("when") and old.get("when"):
            # 19 Nov 2026: a kick-off taken from API-Football (whenSrc) stands
            # when this build could not read it again, as the price does
            cur = dict(cur, when=old["when"], whenSrc=old.get("whenSrc"))
        f = card_fault(cur, bool(g.get("wide")))
        if f: why.append(f); detail.append(miss_of(cur, f)); continue
        nl = dict(as_card(cur, bool(g.get("wide"))), firstOdds=old.get("firstOdds", old.get("odds")))
        # 18 Nov 2026: the leg is rebuilt from this build's board, so what rule
        # 12 says of it is asked again here; until today it was dropped on the
        # first re-check and no rule 13 group reached the archive with it
        if keeps_rule12(bool(g.get("wide"))): nl["rule12Fault"] = fault_under(nl, RULE12_PATCH)
        legs_.append(nl)
    if why: return None, why
    lo, hi = CARD_RANGE[g["name"]]
    # 30 Oct 2026: a published group holds through ordinary price drift. The
    # band is how a group is chosen, not a rule a pick can fail, and a Card 3x
    # was replaced at 05:40 after its price slipped 3.00 -> 2.86 overnight,
    # hours after Douglas had placed it. It holds within CARD_DRIFT of the band.
    o = mult_combo(legs_, lo * (1 - CARD_DRIFT), hi * (1 + CARD_DRIFT)); p = math.prod(l["p"] for l in legs_)
    if o is None:
        detail.append({"cond": "price"})
        return None, [f"combined price {math.prod(l['odds'] for l in legs_):.2f}, outside {lo:.2f} to {hi:.2f} by more than {int(CARD_DRIFT * 100)}%"]
    if p < MIN_CHANCE[g["name"]]:
        detail.append({"cond": "chance"})
        return None, [f"combined chance now {pct(p)}, under the {pct(MIN_CHANCE[g['name']])} floor"]
    legs_.sort(key=lambda l: l.get("when") or "9")
    return {**{k: v for k, v in g.items() if k not in ("legs", "odds", "p", "implied", "status", "checked", "bestOdds")},
            "odds": round(o, 2), "p": round(p, 4), "implied": round(math.prod(l["implied"] for l in legs_), 4),
            "bestOdds": round(math.prod(max(l.get("best") or l["odds"], l["odds"]) for l in legs_), 2),
            "legs": legs_, "status": "holding"}, []

def book_price(l):
    """The pick's price at CARD_BOOK, or None when that book does not price it."""
    return (l.get("bookOdds") or {}).get(CARD_BOOK)

def at_book(g):
    """The group's combined price at CARD_BOOK when every pick has one, else None."""
    px = [book_price(l) for l in g["legs"]]
    return round(math.prod(px), 2) if px and all(px) else None

def bench_for(g, L, used, after, wide=False):
    """Up to CARD_BENCH substitutes for a Card group: qualifying picks from
    fixtures not used in any group that day, any one of which can stand in
    for any pick in the group and keep the group inside its price range and
    above its chance floor. Best chance first. Frozen with the group at lock."""
    lo, hi = CARD_RANGE[g["name"]]
    floor = MIN_CHANCE[g["name"]]
    events = {l["event"] for l in g["legs"]}
    out = []
    for c in sorted((as_card(l, wide) for l in L if l["event"] not in used and l["event"] not in events
                     and card_fault(l, wide) is None and (parse(l["when"]) or after) >= after),
                    key=lambda l: -l["p"]):
        ok = True
        for i, old in enumerate(g["legs"]):
            legs_ = [x for j, x in enumerate(g["legs"]) if j != i] + [c]
            o = mult_combo(legs_, lo, hi)
            if o is None or math.prod(x["p"] for x in legs_) < floor: ok = False; break
        if not ok: continue
        out.append({k: c.get(k) for k in ("pick", "event", "sport", "comp", "when", "date", "odds", "best", "bestBook",
                                           "bookOdds", "p", "pModel", "fair", "hit", "src", "pricedAt", "id", "home", "away", "players", "opp", "draw")})
        if len(out) >= CARD_BENCH: break
    return out

def card_slot(g):
    """A Card group's slot: (window, kind, seq). One group per slot per day."""
    return (g.get("window"), g.get("name"), int(g.get("seq") or 1))

def archived_card(date):
    """The locked Card groups in groupings-archive/<date>.json, one per slot
    (the first archived wins). 25 Oct 2026 (review bug 9): a locked group used
    to survive only through the published groupings.json; if Pages lagged, the
    next build made a fresh late group and the archive held two for one slot.
    The archive is now the source of truth for locked slots."""
    try:
        with open(os.path.join(ARCHIVE, f"{date}.json")) as f: a = json.load(f)
    except (OSError, ValueError):
        return []
    out, seen = [], set()
    for g in a.get("groups") or []:
        if not is_card(g.get("name")) or not g.get("locked") or not g.get("window"): continue
        if card_slot(g) in seen: continue
        seen.add(card_slot(g)); out.append(g)
    return out

def span_held(date, prev=None, archived=None):
    """The picks a two-day group from the day before already holds on `date`
    (15 Nov 2026). The build only carries them from a day it builds itself,
    so on the first build after midnight the day before had left the build's
    dates and its two-day group's picks were free again: on 15 Nov a second
    Card 2x was built at 00:44 UTC with Pistoiese and the 76ers, both already
    held by 14 Nov's two-day group. Read from the day before's archive (locked
    groups) and its last published groups (prev)."""
    day = datetime.fromisoformat(date).date()
    before = (day - timedelta(days=1)).isoformat()
    if archived is None: archived = archived_card(before)
    held = set()
    for g in list(archived) + list(prev or []):
        if not is_card(g.get("name")) or date not in (g.get("span") or ()): continue
        held |= {l["event"] for l in g.get("legs") or []}
    return held

def build_card(L, date, now, prev=None, log=None, archived=None, taken=None):
    """The Card for one UK date: up to two groups in each window. L holds the
    day's legs (any board date); each is placed by its UK kick-off. A slot
    locked in the day's archive (archived, read from disk when None) is reused
    as it was archived, never rebuilt or duplicated; the last build's published
    groups (prev) fill the rest."""
    stamp = iso(now); after = now + timedelta(minutes=20)
    by_win = {w: [] for w, _, _ in CARD_WINDOWS}
    for l in L:
        s = uk_slot(l)
        if s and s[0] == date: by_win[s[1]].append(l)
    # 12 Nov 2026 (CARD_SPAN): the next day's picks, for a two-day group, and
    # the picks a two-day group from the day before already holds
    nd = (datetime.fromisoformat(date).date() + timedelta(days=1)).isoformat()
    nxt = [l for l in L if (uk_slot(l) or (None,))[0] == nd]
    taken = set(taken or ())
    groups, used, filled = [], set(taken), set()
    if archived is None: archived = archived_card(date)
    for g in list(archived) + list(prev or []):
        if not is_card(g.get("name")): continue
        slot = card_slot(g)
        if slot in filled: continue
        if g.get("window") not in by_win:
            # 29 Oct 2026: a group locked under the three-window card (Overnight,
            # Daytime, Evening) on the day the windows changed. It stays on the
            # page as it was locked until it settles; nothing is rebuilt in a
            # window that no longer exists. On the transition date itself the
            # new card replaces them on the page (CARD_TRANSITION).
            if g.get("locked") and date not in CARD_TRANSITION:
                g = dict(g); g["status"] = "underway" if underway(g, now) else ("late" if g.get("late") else "locked")
                groups.append(g); used |= {l["event"] for l in g["legs"]}; filled.add(slot)
            continue
        lock = first_kick(g) or lock_time(date, g["window"])
        if g.get("locked") or now >= lock:
            g = dict(g, locked=True, lockAt=g.get("lockAt") or iso(lock))
            g["status"] = "underway" if underway(g, now) else ("late" if g.get("late") else "locked")
            groups.append(g); used |= {l["event"] for l in g["legs"]}; filled.add(slot); continue
        if g.get("wide"): continue    # rebuilt below: a full-rule group takes its place when one can be made
        if not g.get("locked") and {l["event"] for l in g["legs"]} & taken:
            if log is not None:
                log.append({"at": stamp, "name": g["name"], "rank": g["window"], "odds": g.get("odds"), "first": g.get("first"),
                            "picks": [l["pick"] for l in g["legs"]], "why": ["a pick is held by the day before's two-day group"]})
            continue
        miss = []
        ng, why = recheck_card(g, by_win[g["window"]] + (nxt if g.get("span") else []), miss)
        if ng is None:
            if log is not None:
                # 28 Nov 2026: "first" (when the page first showed the group) lets
                # an empty day say a published group was withdrawn (cardWithdrawnHtml);
                # 8 Dec 2026: "miss" says by how much (publog keeps it with `gone`)
                log.append({"at": stamp, "name": g["name"], "rank": g["window"], "odds": g.get("odds"), "first": g.get("first"),
                            "picks": [l["pick"] for l in g["legs"]], "why": why, "miss": miss})
            continue
        ng["checked"] = stamp; ng["bench"] = []; ng["lockAt"] = iso(first_kick(ng) or lock)
        groups.append(ng); used |= {l["event"] for l in ng["legs"]}; filled.add(slot)
    replaced = {e["rank"] + "|" + e["name"] for e in (log or []) if e["at"] == stamp}
    # seqs counts every kind (three of each with both), so with the 2x alone
    # (CARD_RULE 8) a day takes up to three 2x groups, as the replay measured it
    seqs = max(1, -(-CARD_MAX_GROUPS // len(CARD_KINDS)))
    for w, _, _ in CARD_WINDOWS:
        if now >= window_end(date, w): continue
        for seq in range(1, seqs + 1):
            for name, _, _, _ in built_kinds():
                if (w, name, seq) in filled: continue
                if sum(1 for g in groups if g.get("window") == w and not g.get("wide")) >= CARD_MAX_GROUPS: break
                g = best_card(by_win[w], used, after, name)
                if not g: continue
                # 29 Oct 2026: no clock lock; the group freezes at its first kick-off
                lock = first_kick(g) or lock_time(date, w)
                g.update(window=w, rank=w, seq=seq, first=stamp, checked=stamp, lockAt=iso(lock), locked=False, late=False,
                         status="replacement" if f"{w}|{name}" in replaced else "new")
                for l in g["legs"]: l.setdefault("firstOdds", l["odds"])
                used |= {l["event"] for l in g["legs"]}; filled.add((w, name, seq)); groups.append(g)
    # 12 Nov 2026 (CARD_SPAN): a window the full rule left empty tries one group
    # from its own picks and the next day's, holding at least one of its own
    for w, _, _ in (CARD_WINDOWS if CARD_SPAN else []):
        if now >= window_end(date, w) or any(f[0] == w for f in filled): continue
        own = [l for l in by_win[w] if l["event"] not in used]
        if not own: continue
        for name, _, _, _ in built_kinds():
            mine = lambda l: (uk_slot(l) or (None,))[0] == date
            g = best_card(own + [l for l in nxt if l["event"] not in used], used, after, name, need=mine)
            if not g or not any(mine(l) for l in g["legs"]): continue
            lock = first_kick(g) or lock_time(date, w)
            g.update(window=w, rank=w, seq=1, first=stamp, checked=stamp, lockAt=iso(lock), locked=False, late=False,
                     status="new", span=[date, nd])
            for l in g["legs"]: l.setdefault("firstOdds", l["odds"])
            used |= {l["event"] for l in g["legs"]}; filled.add((w, name, 1)); groups.append(g)
    # The wider rule, only for a window the full rule left empty (CARD_FILLER).
    for w, _, _ in (CARD_WINDOWS if CARD_FILLER else []):
        if now >= window_end(date, w) or any(f[0] == w for f in filled): continue
        for name, _, _, _ in built_kinds():
            g = best_card(by_win[w], used, after, name, wide=True)
            if not g: continue
            lock = first_kick(g) or lock_time(date, w)
            g.update(window=w, rank=w, seq=1, first=stamp, checked=stamp, lockAt=iso(lock), locked=False, late=False, status="new",
                     wideRule=CARD_WIDE_RULE)
            for l in g["legs"]: l.setdefault("firstOdds", l["odds"])
            used |= {l["event"] for l in g["legs"]}; filled.add((w, name, 1)); groups.append(g)
    # 29 Oct 2026: the bench and the price at CARD_BOOK. A locked group keeps
    # the bench it locked with; an open group's bench is rebuilt each build
    # from the picks no group uses, so it never names a pick on the card.
    for g in groups:
        if not g.get("locked"):
            g["bench"] = bench_for(g, by_win.get(g.get("window")) or [], used, after, bool(g.get("wide")))
        g["bookOdds"] = at_book(g)
        g["book"] = CARD_BOOK
    order = {w: i for i, (w, _, _) in enumerate(CARD_WINDOWS)}
    for g in groups: g["stake"] = CARD_STAKE.get(g["name"], 1)
    return sorted(groups, key=lambda g: (order.get(g.get("window"), 9), int(g.get("seq") or 1), g["name"]))

def card_held(date, now, prev=None, archived=None):
    """The Card once it is stopped (CARD_ON False): the groups already in the
    day's archive or published by the last build, exactly as they were shown.
    None is re-checked, repriced, withdrawn or added; each locks at its first
    kick-off, so it is archived and graded like any other."""
    if archived is None: archived = archived_card(date)
    out, filled = [], set()
    for g in list(archived) + list(prev or []):
        if not is_card(g.get("name")) or card_slot(g) in filled: continue
        lock = first_kick(g) or lock_time(date, g["window"])
        if g.get("locked") or now >= lock:
            g = dict(g, locked=True, lockAt=g.get("lockAt") or iso(lock))
            g["status"] = "underway" if underway(g, now) else ("late" if g.get("late") else "locked")
        else:
            g = dict(g, status="holding")
        g["stake"] = CARD_STAKE.get(g["name"], 1)
        out.append(g); filled.add(card_slot(g))
    return sorted(out, key=lambda g: (int(g.get("seq") or 1), g["name"]))


def build_model_card(L, date, now, prev=None, archived=None):
    """The Model card for one UK date (31 Oct 2026): one Model 2x and one
    Model 3x, the model's own picks, on paper. A group holds as first built
    until its first kick-off (no re-check: paper is graded as published),
    then freezes and is archived like a Card group. Fixtures may overlap the
    Card's; nothing is staked, nothing is pushed."""
    stamp = iso(now); after = now + timedelta(minutes=20)
    w = CARD_WINDOWS[0][0]
    day_legs = [l for l in L if (uk_slot(l) or (None, None))[0] == date]
    groups, filled = [], set()
    if archived is None:
        try:
            with open(os.path.join(ARCHIVE, f"{date}.json")) as f: archived = [g for g in json.load(f).get("groups") or [] if is_model(g.get("name"))]
        except (OSError, ValueError):
            archived = []
    for g in list(archived) + [g for g in (prev or []) if is_model(g.get("name"))]:
        if g["name"] in filled: continue
        lock = first_kick(g) or lock_time(date, w)
        g = dict(g, locked=bool(g.get("locked") or now >= lock), lockAt=g.get("lockAt") or iso(lock))
        g["status"] = ("underway" if underway(g, now) else "locked") if g["locked"] else "holding"
        groups.append(g); filled.add(g["name"])
    if now < window_end(date, w):
        used = set()
        for name, _, _, _ in MODEL_KINDS:
            if name in filled: continue
            g = best_card(day_legs, used, after, name)
            if not g: continue
            lock = first_kick(g) or lock_time(date, w)
            g.update(window=w, rank=w, seq=1, first=stamp, checked=stamp, lockAt=iso(lock), locked=False, late=False, status="new",
                     model=True, rule=CARD_RULE, bench=[], bookOdds=None, book=CARD_BOOK, stake=0)
            for l in g["legs"]: l.setdefault("firstOdds", l["odds"])
            used |= {l["event"] for l in g["legs"]}; filled.add(name); groups.append(g)
    for g in groups:
        g["model"] = True; g["stake"] = 0
        g["bookOdds"] = at_book(g); g["book"] = CARD_BOOK   # 9 Nov 2026: the paper card shows William Hill too
    return groups

def list_group(L, used, after, name=LIST_KINDS[0][0], target=LIST_KINDS[0][1], odds_min=LIST_ODDS_MIN, legs_max=LIST_LEGS_MAX):
    """A List group from a day's legs: Daily List picks with a real bookmaker
    price of odds_min+, not a college sport, not started, one a fixture, the
    model's strongest first, taken until the combined price reaches the
    target. None when the day's list cannot reach it in legs_max picks."""
    cands = [as_model(l) for l in L if l.get("list") and not l.get("turned") and not l.get("est") and l.get("odds") and l["odds"] >= odds_min
             and l.get("sport") not in LIST_SPORTS_OFF and not slips_fault(l)     # 6 Dec 2026: "Not for slips"
             and not book_doubt(l) and l["event"] not in used and (parse(l.get("when")) or after) >= after]
    cands.sort(key=lambda l: (-l["pModel"], -l["odds"], l.get("when") or "9"))
    legs_, seen, o = [], set(), 1.0
    for l in cands:
        if l["event"] in seen: continue
        legs_.append(dict(l)); seen.add(l["event"]); o *= l["odds"]
        if o >= target or len(legs_) >= legs_max: break
    if o < target: return None
    legs_.sort(key=lambda l: l.get("when") or "9")
    fair = [l.get("fair") for l in legs_]
    return {"name": name, "risk": RISK.get(name), "band": [target, None], "minChance": 0,
            "odds": round(o, 2), "p": round(math.prod(l["pModel"] for l in legs_), 4),
            "pFair": round(math.prod(fair), 4) if all(f is not None for f in fair) else None,
            "implied": round(math.prod(l.get("implied") or 1 / l["odds"] for l in legs_), 4),
            "estimates": 0, "basis": "model", "rule": 2, "wide": False, "legs": legs_, "tested": list_tested(legs_),
            "bestOdds": round(math.prod(max(l.get("best") or l["odds"], l["odds"]) for l in legs_), 2)}

def build_list_card(L, date, now, prev=None, archived=None):
    """The List 2x for one UK date (16 Nov 2026), on paper, as the Model card
    was: rebuilt on every build until the day's own start (07:00 UK, 23 Nov
    2026 for the Daily 2x, 24 Nov for the List kinds), then held as first
    built until its first start (no re-check: paper is graded as published),
    then frozen and archived. One List kind a day: the 2x, else the long."""
    stamp = iso(now); after = now + timedelta(minutes=20)
    w = CARD_WINDOWS[0][0]
    if archived is None:
        try:
            with open(os.path.join(ARCHIVE, f"{date}.json")) as f: archived = [g for g in json.load(f).get("groups") or [] if is_list(g.get("name"))]
        except (OSError, ValueError):
            archived = []
    groups, filled = [], set()
    for g in list(archived) + [g for g in (prev or []) if is_list(g.get("name"))]:
        if g["name"] in filled: continue
        lock = first_kick(g) or lock_time(date, w)
        # 23 Nov 2026: held only from the day's own start (07:00 UK, the day's
        # window). Before then it is rebuilt on every build: a slip first built
        # two or three days ahead was held on that day's prices and on the
        # picks priced then, mostly the reserve (every slip 17 to 23 Nov was
        # built 1-3 days early; 23 Nov's took two reserve picks with ten list
        # picks on the day), not the rule replayed. claude/daily-2x-on-its-day-2026-11-23.md
        # 24 Nov 2026: the List 2x and List long the same way (both 21 and 22
        # Nov had a List long built one to three days early and then a List 2x
        # beside it on the day, sharing two and three picks).
        # claude/list-card-on-its-day-2026-11-24.md
        if (not g.get("locked") and now < lock
                and now < lock_time(date, w)): continue
        g = dict(g, locked=bool(g.get("locked") or now >= lock), lockAt=g.get("lockAt") or iso(lock))
        g["status"] = ("underway" if underway(g, now) else "locked") if g["locked"] else "holding"
        groups.append(g); filled.add(g["name"])
    if now < window_end(date, w):
        day_legs = [l for l in L if (uk_slot(l) or (None, None))[0] == date]
        taken = set()
        # 17 Nov 2026: the Daily 2x first, independent of the List kinds (it may share picks)
        if DAILY_NAME not in filled:
            g = daily_group(day_legs, after)
            if g:
                lock = first_kick(g) or lock_time(date, w)
                g.update(window=w, rank=w, seq=1, first=stamp, checked=stamp, lockAt=iso(lock), locked=False, late=False, status="new",
                         paper=True, bench=[], book=CARD_BOOK, stake=0)
                for l in g["legs"]: l.setdefault("firstOdds", l["odds"])
                filled.add(DAILY_NAME); groups.append(g)
        for name, target, odds_min, legs_max in LIST_KINDS:
            if name in filled: continue
            # the List long is built only when the 2x cannot be (the same picks would be in both)
            if is_list_long(name) and any(not is_list_long(n) and not is_daily(n) for n in filled): continue
            # 24 Nov 2026: and no List 2x beside a List long already held from the
            # day's start: one List slip a day, the one published stands
            if not is_list_long(name) and any(is_list_long(n) for n in filled): continue
            g = list_group(day_legs, taken, after, name, target, odds_min, legs_max)
            if not g: continue
            taken |= {l["event"] for l in g["legs"]}
            lock = first_kick(g) or lock_time(date, w)
            g.update(window=w, rank=w, seq=1, first=stamp, checked=stamp, lockAt=iso(lock), locked=False, late=False, status="new",
                     paper=True, bench=[], book=CARD_BOOK, stake=0)
            for l in g["legs"]: l.setdefault("firstOdds", l["odds"])
            filled.add(name); groups.append(g)
    for g in groups:
        g["paper"] = True; g["stake"] = 0
        g["bookOdds"] = at_book(g); g["book"] = CARD_BOOK
    return groups

LEGACY_WINDOWS = [("Overnight", 0, 9), ("Daytime", 9, 17), ("Evening", 17, 24)]   # to 28 Oct 2026

def card_windows(date, groups=None):
    """The day's windows for the page: the current ones, plus any legacy
    window a locked group on this day still sits in (29 Oct 2026)."""
    out = [{"name": w, "from": a, "to": b, "lockAt": None} for w, a, b in CARD_WINDOWS]   # no clock lock (29 Oct 2026)
    have = {w["name"] for w in out}
    for w, a, b in LEGACY_WINDOWS:
        if w not in have and any(is_card(g.get("name")) and g.get("window") == w for g in groups or []):
            out.append({"name": w, "from": a, "to": b, "lockAt": iso(lock_time(date, w)), "legacy": True})
    return out

def archive_locked(day, generated):
    """Add each locked group to the day's archive file once. A group already
    there is never changed (update_closing adds closing prices only)."""
    locked = [g for g in day["groups"] if g.get("locked")]
    if not locked: return 0
    os.makedirs(ARCHIVE, exist_ok=True)
    path = os.path.join(ARCHIVE, f"{day['date']}.json")
    try:
        with open(path) as f: a = json.load(f)
    except (OSError, ValueError):
        a = {"date": day["date"], "published": generated, "groups": []}
    have = {gid(g) for g in a.get("groups") or []}
    # 25 Oct 2026 (review bug 9): one group per (window, kind) slot a day. A
    # slot already archived is never given a second group, whatever its picks.
    slots = {card_slot(g) for g in a.get("groups") or [] if is_card(g.get("name")) and g.get("window")}
    n = 0
    for g in locked:
        if gid(g) in have: continue
        if is_card(g.get("name")) and g.get("window") and card_slot(g) in slots: continue
        g = dict(g, archivedAt=generated)
        if g.get("late"):
            # A late group is built after its lock, so its published price is
            # already a post-lock price: it is the price at lock (bug 10).
            g["legs"] = [dict(l, lockPrice=l.get("lockPrice") or {"odds": l["odds"], "best": l.get("best") or l["odds"],
                                                                   "book": l.get("bestBook"), "at": generated})
                         if not l.get("est") else dict(l) for l in g["legs"]]
        a.setdefault("groups", []).append(g); have.add(gid(g)); slots.add(card_slot(g)); n += 1
    if n:
        with open(path, "w") as f: json.dump(a, f, indent=1, ensure_ascii=False)
    return n

# ---------- the re-check (21 Oct 2026) ----------
def gid(g):
    """A group's identity: its picks, whatever their prices."""
    return "|".join(sorted(f"{l['event']}>{l['pick']}" for l in g["legs"]))

def underway(g, now):
    return any((parse(l.get("when")) or now) <= now for l in g["legs"] if l.get("when"))

def leg_fault(l, wide=False):
    """Why a priced leg is no longer safe to group, in plain words, or None."""
    if wide:
        if wide_leg(l): return None
        if l.get("est") or l.get("fair") is None:
            return f"{l['pick']}: no bookmaker price and not a Daily List pick at {pct(WIDE_EST_MIN)}+"
        low = min(("model", l["pModel"]), ("bookmakers", l["fair"]), ("tested rate", l.get("pTested", l["p"])), key=lambda x: x[1])
        if low[1] < WIDE_MIN: return f"{l['pick']}: {low[0]} now {pct(low[1])}, under {pct(WIDE_MIN)}"
        return (f"{l['pick']}: the model ({pct(l['pModel'])}) now sits {round((l['pModel'] - l['fair']) * 100)} "
                f"points above the bookmakers ({pct(l['fair'])})")
    if l.get("est") or l.get("fair") is None:
        return f"{l['pick']}: no bookmaker price this build"
    if l["pModel"] < LEG_MIN:
        return f"{l['pick']}: the model now gives {pct(l['pModel'])}, under {pct(LEG_MIN)}"
    if l["fair"] < LEG_MIN:
        return f"{l['pick']}: price {l['odds']:.2f}, the bookmakers now give {pct(l['fair'])}, under {pct(LEG_MIN)}"
    if l.get("pTested", l["p"]) < LEG_MIN:
        return f"{l['pick']}: tested rate now {pct(l['pTested'])}, under {pct(LEG_MIN)}"
    if l["pModel"] - l["fair"] > MAX_ABOVE_BOOK:
        return (f"{l['pick']}: the model ({pct(l['pModel'])}) now sits {round((l['pModel'] - l['fair']) * 100)} "
                f"points above the bookmakers ({pct(l['fair'])})")
    return None

def pct(x): return f"{round(x * 100)}%"

def pct_pair(a, b):
    """Two chances printed with enough decimals to tell them apart, whole
    points first, then one and two decimals (18 Dec 2026): a value-demand
    miss of a few hundredths had read "the model (66%) sees no value at the
    bookmakers' 66%" on the Bets tab. Equal at two decimals prints whole.
    claude/value-miss-wording-2026-12-18.md"""
    for d in (1, 2):
        if pct(a) != pct(b): break
        x, y = f"{a * 100:.{d}f}%", f"{b * 100:.{d}f}%"
        if x != y: return x, y
    return pct(a), pct(b)

def stale_price(cur, old):
    """This build's leg (unpriced) carrying the last confirmed price from the
    published leg, flagged stale, with fair and p recomputed on it."""
    cur = dict(cur, **{k: old[k] for k in ("odds", "best", "bestBook", "books", "margin", "src", "pricedAt", "bookOdds", "opp", "draw") if k in old}, est=False, stale=True)
    cur.pop("fair", None); cur["p"] = cur.get("pTested", cur["p"])
    return honest(cur)

def recheck(g, L):
    """Re-test a published group against this build's legs and prices.
    Returns (the group at today's prices, []) if every rule still holds, else
    (None, reasons). A leg missing from this build's pool has left the board as
    a clean pick: moved, postponed, flagged, or the model has changed its side."""
    by = {(l["event"], l["pick"]): l for l in L}
    legs_, why = [], []
    for old in g["legs"]:
        cur = by.get((old["event"], old["pick"]))
        if cur is None:
            why.append(f"{old['pick']}: no longer a clean pick for this day (moved, postponed, flagged or the model's side changed)")
            continue
        if cur.get("est") and not old.get("est") and old.get("odds"):
            # A price source that failed this build is not a reason to drop a
            # group: the last confirmed price stands, flagged, until a build
            # can read one again. The model's side of the check still runs.
            cur = stale_price(cur, old)
        fault = leg_fault(cur, wide=is_wide(g["name"]))
        if fault: why.append(fault); continue
        nl = dict(cur, firstOdds=old.get("firstOdds", old.get("odds")))
        legs_.append(nl)
    if why: return None, why
    name = g["name"]
    lo, hi = RANGE[name]
    o = ok_combo(legs_, lo, hi, name, LEGS_IN[name] if is_wide(name) else 0)
    p = math.prod(l["p"] for l in legs_)
    if o is None:
        return None, [f"combined price {math.prod(l['odds'] for l in legs_):.2f}, outside {lo:.2f} to {hi:.2f}"]
    if p < MIN_CHANCE[name]:
        return None, [f"combined chance now {pct(p)}, under the {pct(MIN_CHANCE[name])} floor"]
    legs_.sort(key=lambda l: l.get("when") or "9")
    return {**{k: v for k, v in g.items() if k not in ("legs", "odds", "p", "implied", "status", "checked")},
            "odds": round(o, 2), "p": round(p, 4), "implied": round(math.prod(l["implied"] for l in legs_), 4),
            "estimates": sum(1 for l in legs_ if l.get("est")), "legs": legs_, "status": "holding",
            "first": g.get("first") or g.get("checked")}, []

def previous():
    """The groups the last build published: {date: day}. Local file or the
    published copy, whichever is newer; {} when neither can be read, in which
    case every group this build is new."""
    best_ = {}
    cands = [load("groupings.json")]
    try: cands.append(get(PUBLISHED, timeout=20))
    except Exception: pass
    for c in cands:
        if c and c.get("generated", "") > best_.get("generated", ""): best_ = c
    out = {}
    for d in best_.get("days") or []:
        for g in d.get("groups") or []:
            g.setdefault("first", best_.get("generated"))   # groups from before 21 Oct carry no date
        out[d["date"]] = d
    return out

# ---------- the record ----------
ARCHIVE = os.path.join(HERE, "groupings-archive")
DAY_FILE = re.compile(r"^\d{4}-\d{2}-\d{2}\.json$")

def load(name):
    try: return json.load(open(os.path.join(HERE, name)))
    except Exception: return {}

def results_index():
    """Every graded result, from each sport's full history. The records'
    "days" hold only their last 14 days, so a leg older than that used to
    fall back to Pending on the next regrade (5 Oct 2026 showed 0/5)."""
    rec, trec = load("record.json"), load("tennis-record.json")
    fb = {}
    full = load("record-graded.json").get("graded") or []
    rows = [(g.get("date"), g) for g in full] or \
           [(d.get("date"), g) for d in rec.get("days") or [] for g in d.get("games") or []]
    for date, g in rows:
        if g.get("result"):
            fb[(date, norm(g["home"]), norm(g["away"]))] = g["result"]
            # 25 Nov 2026: no dateless key. It settled a leg from any meeting
            # of the pair (an MLS play-off from a September league game);
            # settle() looks SETTLE_NEAR_DAYS either side instead (_near_result)
    tn = {str(g.get("key")): g for g in trec.get("graded") or []} or \
         {str(g.get("key")): g for d in trec.get("days") or [] for g in d.get("games") or []}
    tn.update({k: g for k, g in tennis_history_results().items() if k not in tn})
    try:
        import sports as SP
        graded, voids = SP.graded_games()
        sp = {str(g.get("id")): g for g in graded}
        sp.update({str(g.get("id")): {**g, "void": True} for g in voids})
    except Exception:
        srec = load("sports-record.json")
        sp = {str(g.get("id")): g for d in srec.get("days") or [] for g in d.get("games") or []}
    return fb, tn, sp

def tennis_history_results():
    """{ESPN match id: result} from history-tennis/, for a tennis leg with no
    grade in tennis-record.json (5 Dec 2026).

    tennis-record.json grades the model only on a price published before the
    match began, so a match whose archived copy was re-stamped after its start
    has no grade at all, and a leg of a group published hours earlier sat
    pending for ever (Semenistaja v Cherubini, List 2x, 4 Dec). A bet settles
    on the result, so the leg settles from the result ESPN recorded, by match
    id; a grade, when there is one, still decides (its voids included). The
    entry carries the two players so settle() can refuse a match the pick did
    not play (ESPN reuses an id when a draw slot changes hands)."""
    out = {}
    for tour in ("atp", "wta"):
        try:
            rows = json.load(open(os.path.join(HERE, "history-tennis", f"{tour}.json"))).get("matches") or []
        except Exception:
            continue
        for r in rows:
            if not r.get("id") or not r.get("winner"):
                continue
            note = (r.get("note") or "").lower()
            out[str(r["id"])] = {
                "key": str(r["id"]), "date": r.get("date"), "fromHistory": True,
                "playerA": r.get("p0"), "playerB": r.get("p1"), "winner": r["winner"],
                "note": r.get("note"), "void": "w/o" in note or "walkover" in note,
            }
    return out


def name_indexes(idx):
    """Name-keyed fallbacks for tennis and US-sport results, for pool rows
    written before `id` joined POOL_KEYS (9 Nov 2026) and for rows first
    archived days ahead of that (moved here from tools/card_replay.py on
    11 Nov 2026 so list_at_book settles the same legs the replay does)."""
    tnames, snames = {}, {}
    try:
        _, tn, sp = idx
        tn, sp = dict(tn), dict(sp)
    except (TypeError, ValueError):
        return tnames, snames         # a stand-in index (tests): settle alone decides
    for g in tn.values():
        a, b = norm(g.get("playerA") or ""), norm(g.get("playerB") or "")
        if a and b: tnames.setdefault(frozenset((a, b)), []).append(g)
    for g in sp.values():
        h, a = norm(g.get("home") or ""), norm(g.get("away") or "")
        if h and a: snames.setdefault((h, a), []).append(g)
    return tnames, snames


def _near(a, b, days=1):
    try:
        return abs((datetime.fromisoformat(a[:10]) - datetime.fromisoformat(b[:10])).days) <= days
    except (TypeError, ValueError):
        return False


def settle_pool(l, idx, names):
    """(status, result) for a pool leg: settle first, then the name indexes
    for tennis and US sport when the row carries no id."""
    st, res = settle(l, idx)
    if st != "pending" or l["sport"] == "football": return st, res
    tnames, snames = names
    if l["sport"] == "tennis":
        parts = [norm(x) for x in str(l.get("event", "")).split(" v ")]
        if len(parts) != 2: return st, res
        for g in tnames.get(frozenset(parts), []):
            if not _near(g.get("date") or "", l.get("date") or ""): continue
            if g.get("void"): return "void", "void"
            return ("won" if norm(g.get("winner")) == norm(l["pick"]) else "lost"), g.get("note") or g.get("winner")
        return st, res
    for g in snames.get((norm(l.get("home") or ""), norm(l.get("away") or "")), []):
        if not _near(g.get("when") or "", l.get("when") or l.get("date") or ""): continue
        if g.get("void"): return "void", g.get("reason") or "tie"
        if not g.get("winner"): continue
        return ("won" if norm(g["winner"]) == norm(l["pick"]) else "lost"), g.get("score")
    return st, res

def pool_time_est(row):
    """True while a pool row's start is only an estimate (14 Nov 2026): its
    first-written `timeEst`, cleared once a later pre-start build had the
    order of play (`timeSet`, archive_pool). Rows written before 14 Nov carry
    no `timeSet` and keep their first flag."""
    return bool(row.get("timeEst")) and not row.get("timeSet")

POOL_MOVE_DAYS = 3   # a pool row this close to another of the same pick is one fixture moved (13 Nov 2026)

def _same_fixture(a, b):
    """True when two pool rows of one (event, pick) are the same fixture: the
    same id when both carry one, else starts within POOL_MOVE_DAYS."""
    if a.get("id") and b.get("id"): return str(a["id"]) == str(b["id"])
    ta, tb = parse(a.get("when") or ""), parse(b.get("when") or "")
    if ta is None or tb is None: return (a.get("date") or "") == (b.get("date") or "")
    return abs((ta - tb).total_seconds()) <= POOL_MOVE_DAYS * 86400

def series_over(path=None):
    """Keys ("f|league|date|home|away") of best-of-three game 3s the build
    dropped once the series ended 2-0 (build.decided_series,
    current/series-over.json; daylist.series_over reads the same file)."""
    try:
        return set(json.load(open(path or os.path.join(HERE, "current", "series-over.json"))))
    except (OSError, ValueError, TypeError):
        return set()


def pool_rows(pool_dir=None, over=None):
    """[(file date, row)] over every pool file, one row a fixture (13 Nov 2026).
    4 Dec 2026: a football row whose key is in `over` (default
    current/series-over.json) is left out: a game 3 written to the pool before
    its series ended 2-0 is never played, so the funnel counted it a price gap
    on a started day and the replay could stake it (Nashville v FC Cincinnati,
    Vancouver v Real Salt Lake, 3 Dec; claude/pool-series-over-2026-12-04.md).
    archive_pool keys rows by (event, pick) within a day's file, so a fixture
    the source moves to another day gets a second row in the new day's file
    and the old row stays where it was, with its stale start and no later
    price (68 of 2,650 pool picks at 13 Nov: 38 tennis matches placed a day
    early, 25 football, Drina Zvornik on 13 and 14 Nov). Both settle against
    the same result, so the replay counted the leg twice, once on a day it
    was not played, and the dedup in card_funnel kept the first, stale row.
    Here a moved fixture keeps the row of its latest placement (the latest
    `firstAt`, then the later file): the start the builds last judged by,
    priced before that start. Two rows with different ids, or starts more
    than POOL_MOVE_DAYS apart, are two fixtures (a rematch). Nothing in the
    archive is changed."""
    pool_dir = pool_dir or ARCHIVE
    files = sorted(fn for fn in os.listdir(pool_dir) if fn.startswith("pool-") and fn.endswith(".json.gz")) \
        if os.path.isdir(pool_dir) else []
    rows, by_key = [], {}
    over = series_over() if over is None else set(over)
    for fn in files:
        try:
            with gzip.open(os.path.join(pool_dir, fn), "rt", encoding="utf-8") as f:
                legs = json.load(f).get("legs") or []
        except (OSError, ValueError):
            continue
        for row in legs:
            if over and row.get("sport") == "football" and \
                    f"f|{row.get('code')}|{row.get('date') or fn[5:15]}|{row.get('home')}|{row.get('away')}" in over:
                continue
            i = len(rows); rows.append((fn[5:15], row))
            by_key.setdefault((row.get("sport"), row.get("event"), row.get("pick")), []).append(i)
    drop = set()
    for idxs in by_key.values():
        if len(idxs) < 2: continue
        clusters = []
        for i in idxs:
            for c in clusters:
                if any(_same_fixture(rows[i][1], rows[j][1]) for j in c): c.append(i); break
            else:
                clusters.append([i])
        for c in clusters:
            keep = max(c, key=lambda j: (rows[j][1].get("firstAt") or "", rows[j][0], j))
            drop.update(j for j in c if j != keep)
            if len(c) > 1 and _row_price(rows[keep][1]) is None:
                rows[keep] = (rows[keep][0], _carry_price(rows[keep][1], [rows[j] for j in c if j != keep]))
    return [r for i, r in enumerate(rows) if i not in drop]


def _row_price(row):
    """A pool row's first real bookmaker price as a `priced` block, or None:
    the row's own when it was priced at first write, else its `priced` block
    (card_replay.pool_market and card_integrity.replayable read the same)."""
    if not row.get("est") and row.get("fair") is not None:
        return {k: row[k] for k in PRICED_KEYS if row.get(k) is not None}
    if row.get("priced") and row["priced"].get("fair") is not None:
        return dict(row["priced"])
    return None


def _carry_price(row, others):
    """6 Dec 2026: the kept copy of a moved fixture holds only the model's
    estimate, so it takes the real price the latest priced earlier copy of the
    same fixture holds, as its `priced` block (`pricedFrom`: that copy's file
    date), and that copy's last pre-start price when it has none of its own.
    Laura Pigossi v Tatjana Maria, a staked Card leg on 2 Dec at Pinnacle's
    1.25, was played on 3 Dec; the 3 Dec copy was written as an estimate, so
    the replay left the leg out as "estimate only" and the review's Fidelity
    line could not rebuild the group. A bookmaker's price for the match is the
    same price whichever day the board placed it on, and was taken before the
    start. Nothing in the archive is changed."""
    priced = [(d, r) for d, r in others if _row_price(r) is not None]
    if not priced:
        return row
    d, src = max(priced, key=lambda x: (x[1].get("firstAt") or "", x[0]))
    out = dict(row, priced=dict(_row_price(src), pricedFrom=d))
    if not out.get("lastOdds") and src.get("lastOdds"):
        out.update({k: v for k, v in src.items() if k.startswith("last") or k == "whenLast"})
    return out

VOID_AFTER = 72 * 3600   # a football leg with no result this long after kick-off is void (25 Oct 2026)

def dead_fixtures(dates):
    """{(date, norm home, norm away)} of football fixtures API-Football marks
    postponed, cancelled, abandoned, awarded or suspended (sources.AF_DEAD) on
    these UTC dates, read from the cached day files only: grading never
    spends a call. Empty when the cache has no copy."""
    import gzip
    sys.path.insert(0, HERE)
    import sources as S
    out = set()
    for d in dates:
        path = os.path.join(S.AF_CACHE_DIR, f"day-{d}.json.gz")
        try:
            with gzip.open(path, "rt", encoding="utf-8") as fh:
                rows = json.load(fh).get("rows") or []
        except (OSError, ValueError):
            continue
        for c in rows:
            f = S._expand(c)
            if (f["fixture"].get("status") or {}).get("short") in S.AF_DEAD:
                when = f["fixture"].get("date") or ""
                h, a = f["teams"]["home"]["name"], f["teams"]["away"]["name"]
                out.add((when[:10], norm(h), norm(a)))
                out.add((d, norm(h), norm(a)))
    return out

SETTLE_NEAR_DAYS = 3   # a football result this close to a leg's date is its fixture (score.NEAR_DAYS, 25 Nov 2026)

def _near_result(fb, date, home, away, days=SETTLE_NEAR_DAYS):
    """The result of this ordered pair dated nearest the leg's own date, up to
    `days` either side, the day before first on a tie (a result dated on the
    UTC day, a round's nominal date). Until 25 Nov 2026 a miss fell back to
    any meeting of the pair in the record: the pool replay settled five
    unplayed MLS and Liga MX play-off games (26-28 Nov) from regular-season
    results two months old, and 19 pool legs and two archived groups took a
    result 5+ days from their date (claude/settle-rematch-2026-11-25.md)."""
    r = fb.get((date, home, away))
    if r or not date: return r
    try: d0 = datetime.fromisoformat(str(date)[:10])
    except ValueError: return None
    for k in range(1, days + 1):
        for s in (-k, k):
            r = fb.get(((d0 + timedelta(days=s)).strftime("%Y-%m-%d"), home, away))
            if r: return r
    return None

def settle(l, idx, dead=None):
    fb, tn, sp = idx
    if l["sport"] == "football":
        r = _near_result(fb, l.get("date"), norm(l["home"]), norm(l["away"]))
        if not r:
            # 25 Oct 2026: a fixture the source marks postponed, cancelled or
            # abandoned is void, as a bookmaker settles it, and drops out of
            # the price. Until then it sat pending for ever (5 legs on 25 Oct).
            if dead and (l["date"], norm(l["home"]), norm(l["away"])) in dead: return "void", "postponed"
            return "pending", None
        h, a = r; win = "h" if h > a else "a" if a > h else "d"
        return ("won" if win == l["side"] else "lost"), f"{h}-{a}"
    if l["sport"] == "tennis":
        g = tn.get(str(l.get("id")))
        if not g: return "pending", None
        if g.get("fromHistory"):
            pair = l.get("players") or str(l.get("event") or "").split(" v ")
            if {norm(x) for x in pair} != {norm(g.get("playerA") or ""), norm(g.get("playerB") or "")}:
                return "pending", None    # the id was reused: not the match the leg priced
        if g.get("void"): return "void", "void"
        return ("won" if norm(g.get("winner")) == norm(l["pick"]) else "lost"), g.get("note") or g.get("winner")
    g = sp.get(str(l.get("id")))
    if g and g.get("void"): return "void", g.get("reason") or "tie"
    if not g or not g.get("winner"): return "pending", None
    sc = g.get("score")
    return ("won" if norm(g["winner"]) == norm(l["pick"]) else "lost"), ("-".join(map(str, sc)) if isinstance(sc, list) else sc)

AVOID_GAP = 0.08      # the model this far above the market: the pattern that lost most
AVOID_MIN = 0.55      # only picks someone might back (Lean or better)

def avoid_list(dl, limit=12):
    """Picks to avoid for one day (25 Oct 2026). Two kinds, both from the
    weekend's losses and the archive:
      gap      the model sits AVOID_GAP+ above the bookmakers' fair chance.
               On 909 archived picks, 5-10 points above landed 47%, 10+ 42%,
               at the market's rate, not the model's (Oita Trinita, 63% v 50%,
               lost a five-fold on 25 Oct).
      off      a strong-looking pick from a sport kept off the Daily List on its
               live record (college football, tennis).
    Most suspect first."""
    out = []
    for l in dl:
        if l.get("est") or l.get("fair") is None or l["pModel"] < AVOID_MIN: continue
        gap = l["pModel"] - l["fair"]
        if gap >= AVOID_GAP:
            # 70%+ picks: the archive has only 5 with this gap (all won), so
            # they are marked caution, not avoid; under 70% it is 31 picks
            # quoted 61% that landed 35%.
            out.append({"pick": l["pick"], "event": l["event"], "sport": l["sport"], "comp": l.get("comp"), "when": l.get("when"),
                        "odds": l["odds"], "model": l["pModel"], "fair": l["fair"], "kind": "gap",
                        "level": "caution" if l["pModel"] >= 0.70 else "avoid", "score": gap})
        elif (l.get("listOff") or l.get("sport") in CARD_SPORTS_OFF) and l["pModel"] >= 0.70:
            out.append({"pick": l["pick"], "event": l["event"], "sport": l["sport"], "comp": l.get("comp"), "when": l.get("when"),
                        "odds": l["odds"], "model": l["pModel"], "fair": l["fair"], "kind": "off", "level": "avoid", "score": 0.05})
        elif l.get("sport") in CARD_SPORT_MIN and l["pModel"] >= 0.70 and \
                (l["pModel"] < CARD_SPORT_MIN[l["sport"]] or (l.get("hit") or 0) < CARD_SPORT_MIN[l["sport"]]):
            # a tennis pick under the Card's floor (85% since 11 Nov 2026, 75%
            # from 29 Oct) on the model or its tested rate; tennis legs landed
            # 22 of 40 on the Card to 9 Nov
            out.append({"pick": l["pick"], "event": l["event"], "sport": l["sport"], "comp": l.get("comp"), "when": l.get("when"),
                        "odds": l["odds"], "model": l["pModel"], "fair": l["fair"], "kind": "thin", "level": "caution", "score": 0.04})
    return sorted(out, key=lambda x: (x["level"] != "avoid", -x["score"]))[:limit]

def check_pool(L):
    """Every priced pick, compact, for the page's slip checker (25 Oct 2026):
    paste a slip, see each pick's model and bookmaker chance and any flag."""
    return [{"s": l["sport"], "e": l["event"], "k": l["pick"], "d": l["date"], "o": l["odds"],
             "f": l.get("fair"), "m": l["pModel"], "x": 1 if l.get("listOff") else 0, "p": l.get("opp"), "w": l.get("draw")}
            for l in L if not l.get("est") and l.get("fair") is not None]

POOL_KEYS = ("sport", "event", "pick", "home", "away", "side", "comp", "code", "country", "when", "date", "odds", "best", "bestBook",
             "bookOdds", "margin", "src", "pricedAt", "est", "pModel", "pTested", "p", "fair", "implied", "hit", "n", "list", "reserve", "tier", "multOnly", "edge",
             "opp", "draw", "whenSrc",
             # 9 Nov 2026: the result keys (settle needs id for tennis and US
             # sport) and the two flags card_fault reads, so the pool replays
             "id", "listOff", "timeEst",
             # 10 Nov 2026: a UK slate was read for the leg (list books)
             "ukChecked",
             # 11 Nov 2026: the context check's verdict (context_review.py)
             "context")
# 9 Nov 2026: what the first real bookmaker price brings to a leg that was
# archived as the model's estimate (the pool is written up to three days
# ahead, before any book has priced the game; 810 of 2,113 legs to 9 Nov).
PRICED_KEYS = ("odds", "best", "bestBook", "bookOdds", "margin", "src", "pricedAt", "fair", "implied", "p", "edge", "opp", "draw")


def archive_pool(L, now, dates):
    """The whole priced leg pool, every sport, kept per day in
    groupings-archive/pool-<date>.json.gz (30 Oct 2026, Douglas: "will we be
    able to test other models and how they would have performed"). Each leg
    (event, pick) is written once with the price and numbers it first carried,
    plus lastOdds / lastBest / lastAt from every later build before it starts,
    so any Card rule, four-leg groups included, can be rebuilt on the month's
    real pool across every sport, not football alone. Nothing first written is
    changed; only the last-price fields (and `whenLast`) move.

    9 Nov 2026: a leg first written as the model's estimate (no bookmaker had
    priced it yet) takes a `priced` block, once, from the first build that
    carries a real price before its start: PRICED_KEYS and `at`. Without it
    the pool held no bookmakers' chance, books or opposition price for 38% of
    its legs, so the Card rule could not be replayed on them. `lastFair` and
    `lastOpp` move with the last price."""
    os.makedirs(ARCHIVE, exist_ok=True)
    stamp = iso(now); n_new = 0
    for d in dates:
        legs = [l for l in L if l.get("date") == d and l.get("odds")]
        if not legs: continue
        path = os.path.join(ARCHIVE, f"pool-{d}.json.gz")
        try:
            with gzip.open(path, "rt", encoding="utf-8") as f: a = json.load(f)
        except (OSError, ValueError):
            a = {"date": d, "legs": []}
        have = {(l["event"], l["pick"]): l for l in a["legs"]}
        for l in legs:
            k = (l["event"], l["pick"])
            started = (parse(l.get("when") or "") or now) <= now
            if k in have:
                old = have[k]
                # 11 Nov 2026: rows first written before `id` joined POOL_KEYS
                # (legs archived days ahead) take it from a later build, so
                # tennis and US-sport rows settle by id. An identifier, not a
                # price: nothing first written changes.
                if l.get("id") and not old.get("id"): old["id"] = l["id"]
                # 11 Nov 2026: the context check's latest verdict before the start
                # (a read, not a price; graded forward by context_record)
                if not started and l.get("context"): old["context"] = l["context"]
                # 14 Nov 2026: a tennis match first archived before its order of
                # play (timeEst, the tournament's usual first start) keeps that
                # flag as first written, so the replay and the funnel read it as
                # "no order of play" for good, though a later build before the
                # start had the real time (21 pool rows to 14 Nov, Ruud and
                # Andreescu among them). The first such build stamps `timeSet`
                # and the start it read (`whenSet`); a time, not a price, and
                # `timeEst` itself is never changed. Read by pool_time_est.
                if not started and old.get("timeEst") and not l.get("timeEst") and not old.get("timeSet"):
                    old["timeSet"] = stamp
                    if l.get("when"): old["whenSet"] = l["when"]
                if not started:
                    # 10 Nov 2026: UK books read on a later build (the list pass
                    # reaches estimates too), for the list's at-the-book record
                    if l.get("bookOdds"): old["lastBooks"] = l["bookOdds"]
                    if l.get("ukChecked"): old["lastChecked"] = True
                if not started and not l.get("est"):
                    old["lastOdds"], old["lastBest"], old["lastAt"] = l["odds"], l.get("best") or l["odds"], stamp
                    # 1 Dec 2026: lastAt is this build; lastPricedAt is when the
                    # price was read (the cache file's time). A copy carried
                    # through a feed lapse (API-Football, 30 Nov) keeps its
                    # old read time, so the price-timing read can leave it out
                    # (claude/carried-prices-2026-12-01.md).
                    if l.get("pricedAt"): old["lastPricedAt"] = l["pricedAt"]
                    if l.get("opp"): old["lastOpp"] = l["opp"]
                    if l.get("fair") is not None: old["lastFair"] = l["fair"]
                    # 9 Nov 2026 (#156): the start this build judged by, when it
                    # differs from the one first written (a rescheduled fixture,
                    # a tennis match placed later in its session), so a replay
                    # can tell a last price taken after a moved start from one
                    # taken in play. `when` itself is never changed.
                    if l.get("when") and l["when"] != old.get("when"): old["whenLast"] = l["when"]
                    if old.get("est") and not old.get("priced"):
                        old["priced"] = {kk: l.get(kk) for kk in PRICED_KEYS if l.get(kk) is not None}
                        old["priced"]["at"] = stamp
                continue
            if started: continue       # never add a leg after its start: the price would prove nothing
            row = {kk: l.get(kk) for kk in POOL_KEYS if kk in l}
            row["firstAt"] = stamp
            a["legs"].append(row); have[k] = row; n_new += 1
        with gzip.open(path, "wt", encoding="utf-8") as f: json.dump(a, f, separators=(",", ":"), ensure_ascii=False)
    return n_new


def update_closing(L, now, dates):
    """Closing prices for the record (25 Oct 2026, Douglas: "I need the model
    to beat the bookies' odds"). On every build, each archived leg that has not
    started takes this build's price for the same pick as lastOdds / lastBest.
    The last build before kick-off leaves the nearest thing to a closing price.
    A pick whose price shortens after we published it beat the closing line,
    the standard early sign of an edge; one that drifts did not. Only lastOdds,
    lastBest and lastAt are added: what was published is never changed."""
    by = {(l["event"], l["pick"]): l for l in L if not l.get("est") and l.get("odds")}
    for d in dates:
        path = os.path.join(ARCHIVE, f"{d}.json")
        if not os.path.exists(path): continue
        with open(path) as f: a = json.load(f)
        changed = False
        for g in a.get("groups") or []:
            lock = parse(g.get("lockAt")) if is_card(g.get("name")) else None
            for l in g.get("legs") or []:
                t = parse(l.get("when"))
                if t and t <= now: continue
                cur = by.get((l["event"], l["pick"]))
                if not cur: continue
                l.update(lastOdds=cur["odds"], lastBest=cur.get("best") or cur["odds"], lastAt=iso(now))
                if cur.get("pricedAt"): l["lastPricedAt"] = cur["pricedAt"]   # 1 Dec 2026: the read time, as in the pool
                # 25 Oct 2026 (review bug 10): the price at lock. A group is
                # priced by the last build before its lock, which can be hours
                # earlier, so the first build after the lock that still finds a
                # price records it once (lockPrice: average, best UK price and
                # its book), and the record grades returnedLock on it. A leg no
                # post-lock build has priced keeps lockPrice null.
                if lock and now >= lock and not l.get("lockPrice"):
                    l["lockPrice"] = {"odds": cur["odds"], "best": cur.get("best") or cur["odds"],
                                      "book": cur.get("bestBook"), "at": iso(now)}
                changed = True
        if changed:
            with open(path, "w") as f: json.dump(a, f, indent=1, ensure_ascii=False)

def archive(day, generated):
    os.makedirs(ARCHIVE, exist_ok=True)
    path = os.path.join(ARCHIVE, f"{day['date']}.json")
    if os.path.exists(path) or not day["groups"]: return False
    json.dump({"date": day["date"], "published": generated, "groups": day["groups"]}, open(path, "w"), indent=1, ensure_ascii=False)
    return True

# ---------- the Daily List at the bookmaker (10 Nov 2026) ----------
# Douglas places with William Hill and found many list picks are not on it
# (a 98% college basketball favourite is rarely offered). The page marks each
# list pick with its William Hill price, "not at William Hill" when UK books
# price it and Hill does not, or "no UK price found" when a UK slate was read
# and did not list the game; and the record keeps the list's tally for the
# picks that could actually be backed there. Display and tally only: the list
# never sees a price, and nothing here is fitted (Rule 1).

def _lb_key(sport, home, away):
    return f"{sport}|{str(home or '').lower()}|{str(away or '').lower()}"

def _lb_sides(l):
    """(home, away) of a leg or pool row: tennis legs carry `players`, pool
    rows only the event."""
    if l.get("players"): return l["players"][0], l["players"][1]
    if l.get("home") and l.get("away"): return l["home"], l["away"]
    parts = str(l.get("event") or "").split(" v ")
    return (parts[0], parts[1]) if len(parts) == 2 else (None, None)

def _lb_books(row):
    """The UK books last read for a pool row or leg, and whether a UK slate
    was read for it at all."""
    books = row.get("lastBooks") or row.get("bookOdds") or (row.get("priced") or {}).get("bookOdds") or {}
    checked = bool(books or row.get("ukChecked") or row.get("lastChecked"))
    return books, checked

def _lb_mark(row):
    """{h: Hill price or None, b: UK books, x: [best UK book, price], c: read}."""
    books, checked = _lb_books(row)
    top = max(books.items(), key=lambda kv: kv[1]) if books else None
    return {"h": books.get(CARD_BOOK), "b": len(books), "x": [top[0], top[1]] if top else None, "c": checked}

def context_page(L):
    """{sport|home|away: the context verdict} for every leg read (display only;
    the model's number never moves)."""
    out = {}
    for l in L:
        c = l.get("context")
        if not c or not c.get("verdict"): continue
        # 6 Dec 2026: the call (banker / doubt / avoid), its flags and the rubric that made it
        out[_lb_key(l.get("sport"), *_lb_sides(l))] = {k: c.get(k) for k in ("verdict", "reason", "news", "numbers", "sources", "at",
                                                                             "call", "flags", "rule", "reads", "by") if c.get(k) is not None}
    return out

def board_prices(L):
    """{sport|home|away: price} for every leg this build priced from a
    bookmaker (11 Nov 2026, Douglas: "We need to get a grip on odds for all
    games"), so the page can show a price on every row of every sport, not
    only the Card and the Daily List. Display only. o: the pick's average
    price; b, bb: the best price and its book; h: William Hill; n: books;
    p: the pick; t: when it was read. Estimates are left out: a row with no
    entry says "no price yet", never a made-up number."""
    out = {}
    for l in L:
        if l.get("est") or not l.get("odds"): continue
        h, a = _lb_sides(l)
        if not h or not a: continue
        books = l.get("bookOdds") or {}
        out[_lb_key(l["sport"], h, a)] = {"p": l.get("pick"), "o": l["odds"], "b": l.get("best"), "bb": l.get("bestBook"),
                                          "h": books.get(CARD_BOOK), "n": l.get("books") or len(books) or None,
                                          "t": l.get("pricedAt"), **({"x": l["exchange"]} if l.get("exchange") else {}),
                                          # 20 Nov 2026: the bookmakers' fair chance for the pick, for the
                                          # page's Bookies mark (tools/market_gap.py). Display only.
                                          **({"f": l["fair"]} if l.get("fair") is not None else {}),
                                          # 1 Dec 2026: the Lopsided filter's mark (lopsided, above). Display only.
                                          **({"lop": 1} if lopsided(l) else {})}
    return out

def board_estimates(L, have=()):
    """14 Dec 2026 (Douglas, on the WTA 125 in Limoges, which no feed prices:
    "I'm not seeing any odds"; he had asked on 15 Nov for an estimate where a
    price is missing): {sport|home|away: {p, o}} for every leg with no
    bookmaker price, o the build's own estimate (the model's price less
    MARGIN). Kept apart from board_prices on purpose: nothing that reads
    `prices` (the Short mark, Prime, Upset watch, the college price floor,
    the slips) ever sees an estimate, and the page marks it Est. `have` is
    the keys a real or last-known price already covers. Display only."""
    out = {}
    for l in L:
        # 14 Dec 2026 (later): a list or reserve pick with no tested rate
        # (context_only, never priced: Liv Boulard v Mariam Bolkvadze at 93%)
        # takes the same estimate from its own number
        if l.get("cxOnly") and not l.get("odds") and l.get("pModel"):
            l = dict(l, odds=round(1 / (l["pModel"] * MARGIN), 2), est=True)
        if not l.get("est") or not l.get("odds"): continue
        h, a = _lb_sides(l)
        if not h or not a: continue
        k = _lb_key(l["sport"], h, a)
        if k in have or k in out: continue
        out[k] = {"p": l.get("pick"), "o": l["odds"]}
    return out

PAST_PRICE_DAYS = (-1, 0)   # yesterday's and today's pool files

def past_prices(have, now=None, pool_dir=None):
    """19 Nov 2026 (Douglas: a game played in the early hours loses its price
    chip by the afternoon; "keep the odds there as we last knew them"): for
    every game in yesterday's and today's pool files that this build no longer
    carries (started, so out of L), the last price read before its start
    (lastOdds / lastBest / lastBooks, else the first), marked `past` so the
    chip says it is the last known price, not a live one. Display only."""
    now = now or datetime.now(timezone.utc)
    today = now.astimezone(ZoneInfo("Europe/London")).date()
    out = {}
    for off in PAST_PRICE_DAYS:
        d = (today + timedelta(days=off)).isoformat()
        try:
            with gzip.open(os.path.join(pool_dir or ARCHIVE, f"pool-{d}.json.gz"), "rt", encoding="utf-8") as f:
                rows = json.load(f).get("legs") or []
        except (OSError, ValueError):
            continue
        for r in rows:
            odds_ = r.get("lastOdds") or (None if r.get("est") else r.get("odds")) or (r.get("priced") or {}).get("odds")
            if not odds_: continue
            h, a = _lb_sides(r)
            if not h or not a: continue
            k = _lb_key(r["sport"], h, a)
            if k in have or k in out: continue
            books = r.get("lastBooks") or r.get("bookOdds") or (r.get("priced") or {}).get("bookOdds") or {}
            best = r.get("lastBest") or r.get("best") or (max(books.values()) if books else None)
            bb = r.get("bestBook") if not r.get("lastBest") else (max(books, key=books.get) if books else None)
            out[k] = {"p": r.get("pick"), "o": odds_, "b": best, "bb": bb, "h": books.get(CARD_BOOK),
                      "n": len(books) or r.get("n") or None, "t": r.get("lastAt") or r.get("pricedAt"), "past": True,
                      # 19 Nov 2026: the other side's and the draw's last price too, for
                      # the Bookies line under the bar on a started Daily List row
                      "opp": r.get("lastOpp") or r.get("opp"), "draw": r.get("draw"), "pk": r.get("pick"),
                      **({"f": f} if (f := r.get("fair") if r.get("fair") is not None else (r.get("priced") or {}).get("fair")) is not None else {}),
                      # 1 Dec 2026: Lopsided as the row stood at its first real price, so a
                      # game started today or yesterday keeps its mark
                      **({"lop": 1} if lopsided(_pool_priced(r)) else {})}
    return out

def list_books_page(L, dates, now=None):
    """{sport|home|away: mark} for every Daily List pick still to start (this
    build's legs) and today's and yesterday's started ones (the pool archive),
    for the page's chip on each list row."""
    now = now or datetime.now(timezone.utc)
    out = {}
    today = now.astimezone(ZoneInfo("Europe/London")).date()
    for d in sorted({(today + timedelta(days=i)).isoformat() for i in (-1, 0)} | set(dates)):
        try:
            with gzip.open(os.path.join(ARCHIVE, f"pool-{d}.json.gz"), "rt", encoding="utf-8") as f:
                rows = json.load(f).get("legs") or []
        except (OSError, ValueError):
            rows = []
        for r in rows:
            if r.get("list"): out[_lb_key(r.get("sport"), *_lb_sides(r))] = _lb_mark(r)
    for l in L:
        if l.get("list"): out[_lb_key(l["sport"], *_lb_sides(l))] = _lb_mark(l)
    return out

def list_at_book(idx, now=None, pool_dir=None):
    """The Daily List's settled picks from LIST_BOOK_FROM, split by whether
    CARD_BOOK priced them before the start: landed, quoted (the model's
    chance) and, at the book, the return on a flat stake at its price. The
    last LIST_BOOK_DAYS days keep a mark per pick for the page (the price; 0
    when UK books price it and this one does not; -1 when a UK slate was read
    and did not list it; absent when none was read)."""
    now = now or datetime.now(timezone.utc)
    pool_dir = pool_dir or ARCHIVE
    keep_from = (now.date() - timedelta(days=LIST_BOOK_DAYS)).isoformat()
    blank = lambda: {"n": 0, "won": 0, "quoted": 0.0, "staked": 0, "returned": 0.0}
    groups = {"atBook": blank(), "notAtBook": blank(), "unchecked": blank()}
    by_sport, picks = {}, {}
    names = name_indexes(idx)
    # 13 Nov 2026: one row a fixture (pool_rows), not a moved fixture twice
    for d, r in pool_rows(pool_dir):
        if d < LIST_BOOK_FROM: continue
        if not r.get("list"): continue
        books, checked = _lb_books(r)
        hill = books.get(CARD_BOOK)
        home, away = _lb_sides(r)
        if d >= keep_from and checked:
            # the price; 0: UK books price it, not this one; -1: no UK book listed it
            picks[f"{_lb_key(r.get('sport'), home, away)}|{d}"] = hill or (0 if books else -1)
        leg = dict(r)
        if leg.get("sport") == "football" and not leg.get("side"):
            leg["side"] = "h" if leg.get("pick") == leg.get("home") else "a"
        # 11 Nov 2026: settle_pool, not settle: most US-sport rows were first
        # archived before `id` joined POOL_KEYS, so settle left them pending
        # and the tally read 1 settled pick of 40 (#235)
        try: st, _ = settle_pool(leg, idx, names)
        except (KeyError, TypeError): continue
        if st not in ("won", "lost"): continue
        g = "atBook" if hill else "notAtBook" if checked else "unchecked"
        for t in (groups[g], by_sport.setdefault(r.get("sport"), {k: blank() for k in groups})[g]):
            t["n"] += 1; t["won"] += st == "won"; t["quoted"] += r.get("pModel") or 0
            if hill:
                t["staked"] += 1; t["returned"] += hill if st == "won" else 0
    def done(t):
        out = {"n": t["n"], "won": t["won"]}
        if t["n"]:
            out["rate"] = round(t["won"] / t["n"], 4); out["quoted"] = round(t["quoted"] / t["n"], 4)
        if t["staked"]:
            out["returned"] = round(t["returned"], 2); out["ret"] = round(t["returned"] / t["staked"] - 1, 4)
        return out
    return {"book": CARD_BOOK, "from": LIST_BOOK_FROM, **{k: done(v) for k, v in groups.items()},
            "bySport": {sp: {k: done(v) for k, v in t.items()} for sp, t in sorted(by_sport.items())},
            "picks": picks}

def card_legs_by_sport(days, rule=None):
    """The Card's settled legs by sport over the full rule (not wide, not
    late), each pick once a day: landed against the bookmakers' quote in
    standard errors. 9 Nov 2026 (CLAUDE.md, the delegated decisions): the
    rule for taking a sport off the Card is the Daily List's, under quote by
    CARD_FLOOR_Z standard errors or more on CARD_FLOOR_N+ legs; the tally
    carries that test as `tripwire` so the page and the build sessions read
    it from the record rather than recount it. A tally of the scoreboard,
    nothing fitted (Rule 1).

    14 Nov 2026: a sport with its own floor (CARD_SPORT_MIN, tennis at 85%
    since CARD_RULE 10) is judged on the legs today's floor would admit
    (`atFloor`: the leg's chance at the floor or more), because every one of
    the 41 tennis legs in the record was priced under 85% (30 of them under
    rule 1, before even the 75% floor) and none has reached the Card since.
    The top-level figures stay every leg, shown as before; `tripwire` reads
    `atFloor` where a floor exists (`tripwireAll` keeps the every-leg test).
    claude/card-tripwire-at-floor-2026-11-14.md.

    19 Nov 2026: `rule` limits the tally to groups built under one CARD_RULE
    (the live rule's own line on the Bets scoreboard, `cardLiveLegsBySport`)."""
    def tally():
        return {"legs": 0, "landed": 0, "expected": 0.0, "var": 0.0}
    def add(t, l):
        t["legs"] += 1; t["landed"] += l["status"] == "won"
        t["expected"] += l["p"]; t["var"] += l["p"] * (1 - l["p"])
    def read(t):
        z = round((t["landed"] - t["expected"]) / math.sqrt(t["var"]), 2) if t["var"] > 0 else None
        out = {"legs": t["legs"], "landed": t["landed"], "expected": round(t["expected"], 2),
               "rate": round(t["landed"] / t["legs"], 4) if t["legs"] else None,
               "quoted": round(t["expected"] / t["legs"], 4) if t["legs"] else None, "z": z}
        out["tripwire"] = bool(z is not None and t["legs"] >= CARD_FLOOR_N and z <= CARD_FLOOR_Z)
        return out
    by, at = {}, {}
    for d in days:
        seen = set()
        for g in d["groups"]:
            if not (is_card(g["name"]) and not g.get("wide") and not g.get("late")): continue
            if rule is not None and g.get("rule") != rule: continue
            for l in g["legs"]:
                k = (l["event"], l["pick"])
                if l["status"] not in ("won", "lost") or k in seen: continue
                seen.add(k)
                add(by.setdefault(l["sport"], tally()), l)
                floor = CARD_SPORT_MIN.get(l["sport"])
                if floor is not None and l["p"] >= floor:
                    add(at.setdefault(l["sport"], tally()), l)
    out = {}
    for sp, t in sorted(by.items(), key=lambda kv: (-kv[1]["legs"], kv[0])):
        out[sp] = read(t)
        floor = CARD_SPORT_MIN.get(sp)
        if floor is not None:
            a = read(at.get(sp) or tally())
            out[sp].update({"floor": floor, "atFloor": a, "tripwireAll": out[sp]["tripwire"],
                            "tripwire": a["tripwire"]})
    return out

def r13_leg(g, l):
    """A leg of a rule 13 Card group (not the wider rule, not late) with what
    rule 12_fault needs to read it."""
    return (is_card(g.get("name")) and g.get("rule") == 13 and not g.get("wide") and not g.get("late")
            and l.get("pModel") is not None)

def card_rule13_split(days, tally):
    """17 Nov 2026 (CARD_RULE 13, the Card on the model alone): the rule 13
    Card groups split by what rule 12 would have said of their picks, from
    each leg's `rule12Fault` as built. `rule12`: every pick rule 12 admits
    too (the groups the old rule would also have put forward); `rule13only`:
    at least one pick only rule 13 admits; `unknown`: a group with a leg
    built before the field. `legs` tallies each settled pick once a day,
    landed against the model's chance, each way. The 30 Nov review reads
    this beside the `rule12` replay: if `rule13only` lands under its chance
    while `rule12` holds, the switch is costing money. A tally of the
    scoreboard, nothing fitted (Rule 1).
    claude/card-rule13-split-2026-11-17.md."""
    cand = [g for d in days for g in d["groups"]
            if is_card(g["name"]) and not g.get("wide") and not g.get("late") and g.get("rule") == 13]
    known = [g for g in cand if g["legs"] and all(l.get("r12") for l in g["legs"])]
    r12 = [g for g in known if all(l.get("rule12Fault") is None for l in g["legs"])]
    r13 = [g for g in known if any(l.get("rule12Fault") is not None for l in g["legs"])]
    ids = {id(g) for g in known}
    legs = {"rule12": {"legs": 0, "landed": 0, "expected": 0.0}, "rule13only": {"legs": 0, "landed": 0, "expected": 0.0}}
    for d in days:
        seen = set()
        for g in d["groups"]:
            if id(g) not in ids: continue
            for l in g["legs"]:
                k = (l["event"], l["pick"])
                if l["status"] not in ("won", "lost") or k in seen: continue
                seen.add(k)
                t = legs["rule12" if l.get("rule12Fault") is None else "rule13only"]
                t["legs"] += 1; t["landed"] += l["status"] == "won"; t["expected"] += l["p"]
    for t in legs.values(): t["expected"] = round(t["expected"], 2)
    return {"rule12": tally(r12), "rule13only": tally(r13), "unknown": len(cand) - len(known), "legs": legs,
            # 18 Nov 2026: groups whose verdict was read from the frozen legs (r12 "derived")
            "derived": sum(1 for g in known if any(l.get("r12") == "derived" for l in g["legs"]))}

def card_picks(L, date, now):
    """The day's picks that pass the Card's rule before the context check, not
    yet started, each with its context verdict (an "against" one marked as
    kept off). For the page only: what the model backs today and what the
    context check made of it, whether or not they make a group."""
    out = []
    for l in L:
        s_ = uk_slot(l)
        if not s_ or s_[0] != date: continue
        if (parse(l.get("when") or "") or now) <= now: continue
        cx = l.get("context") or {}
        f = card_fault(l)
        if f is not None and not ((cx.get("verdict") == "against" or slips_fault(l)) and "context check" in f): continue
        out.append({k: l.get(k) for k in ("pick", "event", "sport", "comp", "when", "odds", "pModel", "fair", "bookOdds", "est", "context")})
    return sorted(out, key=lambda x: x.get("when") or "9")

def card_cands(L, date, now, used=()):
    """The day's picks the Card could group this build: placed on `date` by
    UK start, not held by another day's group (`used`), clear of card_fault,
    starting 20+ minutes out; one a fixture, most likely first (as_card).
    card_short reads these; so does the empty-day log (25 Nov 2026)."""
    after = now + timedelta(minutes=20)
    c = [as_card(l) for l in L if (uk_slot(l) or (None,))[0] == date and l["event"] not in used
         and card_fault(l) is None and (parse(l.get("when") or "") or after) >= after]
    seen, cands = set(), []
    for l in sorted(c, key=lambda l: -l["p"]):
        if l["event"] in seen: continue
        seen.add(l["event"]); cands.append(l)
    return cands

def card_short(L, date, now, used=()):
    """13 Nov 2026: why a day with no Card group has none, for the page. The
    day's picks that pass the Card's rule and have not started (the ones
    best_card could use), and what stopped them making a group of the first
    kind built: "few" (under CARD_LEGS' minimum), "spread" (enough picks but
    too many from one competition, COMP_MAX), "long" (every allowed set pays
    over the band's top, so `best` is the cheapest), "short" (every set under
    its bottom, `best` the dearest) or "chance" (sets in the band, all under
    the chance floor). None when a group could be built. Display only: the
    page said "too few picks" on 13 Nov when three qualified and paid 3.51
    together, over the 2x band's 3.00."""
    name = built_kinds()[0][0]
    lo, hi = CARD_RANGE[name]
    cands = card_cands(L, date, now, used)
    out = {"kind": name, "band": [lo, hi], "picks": len(cands), "comps": len({l.get("comp") for l in cands}),
           "need": min(CARD_LEGS), "best": None, "why": "few"}
    if len(cands) < min(CARD_LEGS): return out
    prices, inband = [], False
    for k in CARD_LEGS:
        for combo in itertools.combinations(cands[:CARD_POOL], k):
            if mult_combo(combo, 0, float("inf")) is None: continue
            o = math.prod(l["odds"] for l in combo); prices.append(o)
            if lo <= o <= hi:
                if math.prod(l["p"] for l in combo) >= MIN_CHANCE[name]: return None
                inband = True
    if not prices: out["why"] = "spread"
    elif inband: out["why"] = "chance"
    elif min(prices) > hi: out.update(why="long", best=round(min(prices), 2))
    elif max(prices) < lo: out.update(why="short", best=round(max(prices), 2))
    else: out["why"] = "chance"      # sets on both sides of the band, none inside it
    return out

# 25 Nov 2026: the page's own read of each Card day, build by build. The
# pool replay reads every leg at its first real price, written days apart,
# so on 23 and 24 Nov it built groups (Hammarby IF, Oklahoma City Thunder,
# San Antonio Spurs; Boston Celtics, Salisbury, Torquay) the page never
# published, and nothing kept what the page saw at each build to say why.
# Each build appends, for every day it builds, the picks clear of the Card's
# rule at that build's prices and whether a group stood (or card_short's
# reason), only when that changed since the last entry.
# claude/card-short-log-2026-11-25.md
SHORT_LOG = "card-short.json"
SHORT_LOG_DAYS = 30        # days of entries kept
SHORT_LOG_KEEP = 40        # entries kept a day

def short_entry(L, date, now, groups, used=(), short=False):
    """One build's read of a Card day: `built` (the Card groups standing, each
    its picks) or card_short's `why`, and the picks clear of the rule.
    `short`, when given, is card_short's answer already worked this build."""
    cards = [g for g in groups or [] if is_card(g.get("name")) and not g.get("wide")]
    e = {"at": iso(now)}
    if cards:
        e["why"] = "built"
        e["groups"] = [sorted(l.get("pick") for l in g.get("legs") or []) for g in cards]
    else:
        s_ = (card_short(L, date, now, used=used) if short is False else short) or {}
        e["why"] = s_.get("why") or "none"
        if s_.get("best") is not None: e["best"] = s_["best"]
    e["clear"] = [[l.get("pick"), l.get("odds"), round(l.get("pModel") or l.get("p") or 0, 3)]
                  for l in card_cands(L, date, now, used)]
    return e

def _short_same(a, b):
    return {k: v for k, v in a.items() if k != "at"} == {k: v for k, v in b.items() if k != "at"}

def log_short(entries, now, archive=None):
    """Append {date: entry} to groupings-archive/card-short.json when a day's
    read changed, trimmed to SHORT_LOG_DAYS days and SHORT_LOG_KEEP entries a
    day. Returns the log. Never raises: a log is not worth a failed build."""
    path = os.path.join(archive or ARCHIVE, SHORT_LOG)
    try:
        with open(path) as f: log = json.load(f)
        if not isinstance(log, dict): log = {}
    except Exception:
        log = {}
    for d, e in entries.items():
        day = log.setdefault(d, [])
        if day and _short_same(day[-1], e): continue
        day.append(e); del day[:-SHORT_LOG_KEEP]
    cut = (now.date() - timedelta(days=SHORT_LOG_DAYS)).isoformat()
    log = {d: v for d, v in sorted(log.items()) if d >= cut}
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f: json.dump(log, f, separators=(",", ":"))
    except Exception as ex:
        print(f"groupings: card-short log not written ({type(ex).__name__}: {ex})", file=sys.stderr)
    return log

def context_record(idx, pool_dir=None):
    """11 Nov 2026 (CARD_CONTEXT): the context check graded forward. Every
    pool leg the check read (`context`, archived with the pool), settled, by
    verdict: landed against the model's own number and the bookmakers'
    chance. The test the veto has to pass: "against" picks landing under the
    model's number by more than chance, "clear" ones not. Each pick once a
    day, the last verdict before the start. A tally, nothing fitted (Rule 1)."""
    pool_dir = pool_dir or ARCHIVE
    names = name_indexes(idx); by, seen = {}, set()
    by2 = {}     # 6 Dec 2026: the committed rubric's calls (context_review.RULE 2), tallied apart
    # 13 Nov 2026: one row a fixture (pool_rows), the last placement's verdict
    for _, row in pool_rows(pool_dir):
        v = (row.get("context") or {}).get("verdict")
        k = (row.get("date"), row.get("event"), row.get("pick"))
        if not v or k in seen: continue
        l = dict(row)
        if l.get("sport") == "football" and not l.get("side"): l["side"] = "h" if l["pick"] == l.get("home") else "a"
        st, _ = settle_pool(l, idx, names)
        if st not in ("won", "lost"): continue
        seen.add(k)
        pm = row.get("pModel") or 0
        fr = row.get("fair") if not row.get("est") else (row.get("priced") or {}).get("fair")
        r2 = ((row.get("context") or {}).get("rule") or 1) >= 2
        for tally in ((by, by2) if r2 else (by,)):
            t = tally.setdefault(v, {"legs": 0, "landed": 0, "model": 0.0, "var": 0.0, "fair": 0.0, "nFair": 0})
            t["legs"] += 1; t["landed"] += st == "won"; t["model"] += pm; t["var"] += pm * (1 - pm)
            if fr is not None: t["fair"] += fr; t["nFair"] += 1
    def rows(tally):
        o = {}
        for v in ("clear", "caution", "against"):
            t = tally.get(v)
            if not t: continue
            o[v] = {"legs": t["legs"], "landed": t["landed"], "rate": round(t["landed"] / t["legs"], 4),
                    "model": round(t["model"] / t["legs"], 4),
                    "fair": round(t["fair"] / t["nFair"], 4) if t["nFair"] else None,
                    "zModel": round((t["landed"] - t["model"]) / math.sqrt(t["var"]), 2) if t["var"] > 0 else None}
        return o
    out = rows(by)
    # banker (clear), doubt (caution), avoid (against) since 6 Dec 2026: the test
    # the new calls have to pass is doubts and avoids landing under the model's
    # number and bankers at or above it
    if by2: out["rule2"] = rows(by2)
    return out

def withdrawn_record(archive=None, ledger_path=None, today_=None):
    """12 Dec 2026: the Card groups the page published and took off before
    their first pick started (the publication log's `gone`, from 26 Nov), in
    the record's tally shape, for the Bets tab's More numbers. The record
    never grades them (the re-check withdrew them), yet a reader who backed
    one when it was shown still holds it: to 11 Dec, 11 such groups, 3 of 10
    settled won v 4.03 expected, -29% at the page's stakes, which the nightly
    review printed and the page did not. Read with the review's own function
    (card_review_post.withdrawn_tally) on the committed results ledger, so the
    two never disagree. A tally of what the page showed, nothing fitted and
    nothing added to the record (Rule 1). None when it cannot be read."""
    try:
        sys.path.insert(0, os.path.join(HERE, "tools"))
        import card_review_post as crp
        rows = crp._ledger_rows(ledger_path or os.path.join(HERE, "results-ledger.json.gz"))
        t = crp.withdrawn_tally(archive or ARCHIVE, today_=today_, ledger=rows)
        return {k: t.get(k) for k in ("groups", "settled", "won", "expected", "unitsStaked", "unitsReturned")} | {"from": crp.WITHDRAWN_FROM}
    except Exception as e:
        print(f"  withdrawn Card groups not read: {type(e).__name__}: {e}")
        return None

def grade(now=None):
    now = now or datetime.now(timezone.utc)
    idx = results_index(); days = []
    # day archives only (YYYY-MM-DD.json): briefed.json (notify.py, 10 Nov 2026) shares the folder and has no groups
    files = sorted(f for f in os.listdir(ARCHIVE) if DAY_FILE.match(f)) if os.path.isdir(ARCHIVE) else []
    files = files[-60:]
    try:
        dead = dead_fixtures({f[:-5] for f in files} | {l["date"] for f in files for g in json.load(open(os.path.join(ARCHIVE, f)))["groups"]
                                                     for l in g["legs"] if l.get("sport") == "football" and l.get("date")})
    except Exception:
        dead = set()
    for f in files:
        a = json.load(open(os.path.join(ARCHIVE, f))); gs = []
        for g in a["groups"]:
            legs = []
            for l in g["legs"]:
                st, res = settle(l, idx, dead)
                lp = l.get("lockPrice") or {}
                legs.append({"pick": l["pick"], "event": l["event"], "sport": l["sport"], "comp": l.get("comp"), "when": l.get("when"),
                             "odds": l["odds"], "best": max(l.get("best") or l["odds"], l["odds"]), "lastOdds": l.get("lastOdds"),
                             "lockOdds": lp.get("odds"), "lockBest": lp.get("best"), "lockBook": lp.get("book"),
                             "est": bool(l.get("est")), "p": l["p"], "status": st, "result": res, "opp": l.get("opp"),
                             # 17 Nov 2026: what rule 12 said of the pick as built under
                             # rule 13 (None: rule 12 took it too); r12 False when the leg
                             # was built before the field existed (card_rule13_split)
                             # 18 Nov 2026: a rule 13 Card leg archived without the field
                             # (the re-check dropped it) is read from the leg as frozen,
                             # marked "derived" (rule12_fault)
                             **({"rule12Fault": l.get("rule12Fault"), "r12": True} if "rule12Fault" in l
                                else {"rule12Fault": rule12_fault(l), "r12": "derived"} if r13_leg(g, l)
                                else {"rule12Fault": None, "r12": False})})
            # 25 Oct 2026: a football leg still without a result VOID_AFTER
            # after kick-off, while every other leg has settled, was postponed
            # or abandoned without the source saying so. It is void and drops
            # out of the price, as a bookmaker settles it, so the group pays on
            # its remaining legs instead of sitting pending for ever.
            for l in legs:
                t = parse(l.get("when"))
                if l["status"] != "pending" or l["sport"] != "football" or not t: continue
                others = [x for x in legs if x is not l]
                if (now - t).total_seconds() >= VOID_AFTER and all(x["status"] != "pending" for x in others):
                    l["status"], l["result"] = "void", "no result"
            sts = [l["status"] for l in legs]
            status = "lost" if "lost" in sts else "won" if all(x in ("won", "void") for x in sts) else "pending"
            live = [l for l in legs if l["status"] != "void"]
            paid = math.prod(l["odds"] for l in live) if status == "won" else 0
            paid_best = math.prod(l["best"] for l in live) if status == "won" else 0
            # 25 Oct 2026 (bug 10): the return at the price at lock, only when
            # every paying leg has one; a group without is left out of that tally.
            at_lock = all(l["lockOdds"] for l in live) if live else False
            paid_lock = (math.prod(l["lockOdds"] for l in live) if status == "won" else 0) if at_lock else None
            # 25 Oct 2026 (review bug 1): wide, late, locked and lockAt were
            # dropped here, so wider-rule and post-lock groups were tallied as
            # the full Card. They travel with the graded row and are tallied apart.
            gs.append({"name": g["name"], "rank": g.get("rank", "main"), "window": g.get("window"), "seq": g.get("seq"), "rule": g.get("rule"),
                       # 11 Nov 2026: the wider rule's own version (groups before it carry none: version 1)
                       "wideRule": (g.get("wideRule") or 1) if g.get("wide") else None,
                       "odds": g["odds"], "p": g["p"], "status": status,
                       # 11 Nov 2026: the stake the page showed when the group was
                       # published (CARD_STAKE from 29 Oct; one unit before, and for
                       # every other kind), so the record reads at the page's stakes too.
                       "stake": g.get("stake") or 1,
                       "wide": bool(g.get("wide")), "late": bool(g.get("late")), "locked": bool(g.get("locked")), "lockAt": g.get("lockAt"),
                       # 15 Nov 2026: the two days of a two-day group (CARD_SPAN) and
                       # the group's basis travel too. span was dropped here, so
                       # cardSpan tallied 0 groups with 14 Nov's two-day group on file.
                       "span": g.get("span"), "basis": g.get("basis"),
                       "paid": round(paid, 2), "paidBest": round(paid_best, 2),
                       "paidLock": round(paid_lock, 2) if paid_lock is not None else None,
                       "legsWon": sts.count("won"), "legsLost": sts.count("lost"),
                       "legsPending": sts.count("pending"), "legs": legs})
        days.append({"date": a["date"], "published": a.get("published"), "groups": gs})
    days.sort(key=lambda d: d["date"], reverse=True)
    def tally(groups):
        done = [g for g in groups if g["status"] != "pending"]
        legs = [l for g in groups for l in g["legs"] if l["status"] in ("won", "lost")]
        # closing line: each leg once (a leg can sit in more than one group)
        seen, clv = set(), []
        for g in groups:
            for l in g["legs"]:
                k = (l["event"], l["pick"])
                if k in seen or not l.get("lastOdds") or l.get("est"): continue
                seen.add(k); clv.append(l["odds"] / l["lastOdds"] - 1)
        exp = sum(g["p"] for g in done); var = sum(g["p"] * (1 - g["p"]) for g in done)
        z = round((sum(g["status"] == "won" for g in done) - exp) / math.sqrt(var), 2) if var > 0 else None
        return {"groups": len(groups), "settled": len(done), "won": sum(g["status"] == "won" for g in done),
                # 29 Oct 2026: landed against expected in standard errors, the floor test
                "z": z,
                "lost": sum(g["status"] == "lost" for g in done), "pending": len(groups) - len(done),
                "legs": len(legs), "legsWon": sum(l["status"] == "won" for l in legs),
                "returned": round(sum(g["paid"] for g in done), 2), "staked": len(done),
                "returnedBest": round(sum(g.get("paidBest", g["paid"]) for g in done), 2),
                # 25 Oct 2026 (bug 10): at the price at lock, over the settled
                # groups that have one (stakedLock), so it reads against its own stake.
                "returnedLock": round(sum(g["paidLock"] for g in done if g.get("paidLock") is not None), 2),
                "stakedLock": sum(1 for g in done if g.get("paidLock") is not None),
                "expected": round(sum(g["p"] for g in done), 2),
                # 11 Nov 2026: the same groups at the stakes the page showed
                # (two units on a Card 2x, one on a 3x, CARD_STAKE), so a reader
                # who staked as told sees their own return; staked/returned stay
                # one unit a group, the like-for-like line with the replays.
                "unitsStaked": sum(g.get("stake", 1) for g in done),
                "unitsReturned": round(sum(g.get("stake", 1) * g["paid"] for g in done), 2),
                "unitsReturnedBest": round(sum(g.get("stake", 1) * g.get("paidBest", g["paid"]) for g in done), 2),
                # 25 Oct 2026: published price v the last price before kick-off.
                # Positive = the price shortened after we published (beat the close).
                "clv": {"n": len(clv), "shortened": sum(1 for x in clv if x > 0.005),
                        "drifted": sum(1 for x in clv if x < -0.005),
                        "mean": round(sum(clv) / len(clv), 4) if clv else None}}
    allg = [g for d in days for g in d["groups"]]
    out = {"graded": iso(datetime.now(timezone.utc)), "overall": tally(allg),
           # 9 Nov 2026: the Card's legs by sport, the test for taking a sport
           # off the Card (CLAUDE.md, the delegated decisions: tennis first).
           "cardLegsBySport": card_legs_by_sport(days),
           # 19 Nov 2026 (Douglas: "any data viz just specific to rule 8"): the
           # live rule's own groups and legs, the Bets scoreboard's headline
           "cardLive": tally([g for g in allg if is_card(g["name"]) and not g.get("wide") and not g.get("late") and g.get("rule") == CARD_RULE]),
           "cardLiveRule": CARD_RULE,
           "cardLiveLegsBySport": card_legs_by_sport(days, rule=CARD_RULE),
           # 17 Nov 2026: rule 13's groups, those rule 12 would have built apart
           # from those holding a pick only rule 13 admits (card_rule13_split)
           "cardRule13Split": card_rule13_split(days, tally),
           # 10 Nov 2026: the Daily List at William Hill (list_at_book)
           "listAtBook": list_at_book(idx),
           # 11 Nov 2026: the context check by verdict (context_record)
           "cardContext": context_record(idx),
           "byBand": {n: tally([g for g in allg if g["name"] == n])
                      for n in [c[0] for c in CARD_KINDS] + [b[0] for b in BANDS + WIDE_BANDS] + [m[0] for m in MULT_KINDS] + RETIRED
                      if n in [c[0] for c in CARD_KINDS] or any(g["name"] == n for g in allg)},
           # 25 Oct 2026: the Card is what the site puts forward; the older kinds
           # are no longer built and stay in the record under their names.
           "current": [c[0] for c in CARD_KINDS],
           "retired": RETIRED + [b[0] for b in BANDS + WIDE_BANDS] + [m[0] for m in MULT_KINDS],
           # 22 Oct 2026: the record headline is the groups the tab builds now,
           # strict and Wider apart; the retired kinds keep their own lines.
           "strict": tally([g for g in allg if g["name"] in LEGS_IN and not is_wide(g["name"])]),
           "wider": tally([g for g in allg if is_wide(g["name"])]),
           "multiplier": tally([g for g in allg if is_mult(g["name"])]),
           # The Card record is the full rule, locked on time. Wider-rule groups
           # (cardWide) and groups added after a window's lock (cardLate, any
           # rule) are tallied on their own lines and never count toward it.
           "card": tally([g for g in allg if is_card(g["name"]) and not g.get("wide") and not g.get("late")]),
           "cardWide": tally([g for g in allg if is_card(g["name"]) and g.get("wide") and not g.get("late")]),
           # 12 Nov 2026: two-day groups (CARD_SPAN), also in the Card record
           "cardSpan": tally([g for g in allg if is_card(g["name"]) and g.get("span") and not g.get("late")]),
           # 11 Nov 2026: the wider rule by version (CARD_WIDE_RULE)
           "cardWideByRule": {str(r): tally([g for g in allg if is_card(g["name"]) and g.get("wide") and not g.get("late") and g.get("wideRule") == r])
                              for r in sorted({g.get("wideRule") for g in allg if is_card(g["name"]) and g.get("wide") and g.get("wideRule")})},
           "cardLate": tally([g for g in allg if is_card(g["name"]) and g.get("late")]),
           # 12 Dec 2026: Card groups the page showed and withdrew before their
           # first start, never in the record above (withdrawn_record)
           "cardWithdrawn": withdrawn_record(),
           # 31 Oct 2026: the Model card, the model's own picks on paper, its own line
           "cardModel": tally([g for g in allg if is_model(g["name"])]),
           # 16 Nov 2026: the List 2x, the Daily List's own picks on paper, its own line
           "cardList": tally([g for g in allg if is_list(g["name"]) and not is_list_long(g["name"]) and not is_daily(g["name"])]),
           # 17 Nov 2026: the Daily 2x, one slip a day, its own line
           # 30 Dec 2026: under the rule it is built by now; rule 1's record stays beside it
           "cardDaily": tally([g for g in allg if is_daily(g["name"]) and g.get("rule") == DAILY_RULE]),
           "cardDailyV1": tally([g for g in allg if is_daily(g["name"]) and g.get("rule") != DAILY_RULE]),
           "dailyRule": DAILY_RULE,
           # 17 Nov 2026: the List long, the same picks at any price to 2x, its own line
           "cardListLong": tally([g for g in allg if is_list_long(g["name"])]),
           # 29 Oct 2026: each Card rule version on its own line, so a change to the
           # rule is judged against the rules before it rather than blended in.
           "cardByRule": {str(r): tally([g for g in allg if is_card(g["name"]) and not g.get("wide") and not g.get("late") and g.get("rule") == r])
                          for r in sorted({g.get("rule") for g in allg if is_card(g["name"]) and g.get("rule") is not None})},
           "cardByWindow": {w: tally([g for g in allg if is_card(g["name"]) and not g.get("wide") and not g.get("late") and g.get("window") == w])
                            for w in [w for w, _, _ in CARD_WINDOWS] + sorted({g["window"] for g in allg if is_card(g["name"]) and g.get("window")} - {w for w, _, _ in CARD_WINDOWS})},
           "firstChoice": tally([g for g in allg if g["rank"] == "main"]), "days": days}
    json.dump(out, open(os.path.join(HERE, "groupings-record.json"), "w"), indent=1, ensure_ascii=False)
    return out

def timing_page():
    """12 Nov 2026: the price-timing read for the playbook's "Place once"
    habit (tools/price_timing.page_read), from the committed pool archives.
    Display only; None when it cannot be read, and the page then makes no
    claim about first v last price."""
    try:
        sys.modules.setdefault("groupings", sys.modules[__name__])
        tools = os.path.join(HERE, "tools")
        if tools not in sys.path: sys.path.insert(0, tools)
        import price_timing
        return price_timing.page_read()
    except Exception as e:
        print(f"groupings: price timing read skipped ({type(e).__name__}: {e})", file=sys.stderr)
        return None

def write_page(out, record):
    page = dict(out, record=record, timing=timing_page())
    with open(os.path.join(HERE, "groupings-data.js"), "w") as f:
        f.write("window.__GROUPINGS__=" + json.dumps(page, separators=(",", ":")).replace("</", "<\\/") + ";")

def main():
    if "--grade" in sys.argv:
        rec = grade()
        cur = load("groupings.json")
        if cur:
            pool = cur.pop("pool", None) or {}
            write_page(dict(cur, check=check_pool([l for v in pool.values() for l in v])), rec)
        print(f"groupings record: {rec['overall']}", file=sys.stderr); return
    probe = "--probe" in sys.argv
    now = datetime.now(timezone.utc)
    # Days are the board's own dates (UK days on the football board).
    today = now.astimezone(ZoneInfo("Europe/London")).date()
    dates = [(today + timedelta(days=i)).isoformat() for i in range(DAYS_AHEAD + 1)]
    XL = []      # 10 Dec 2026: list and reserve picks with no tested rate, for the context check alone (context_only)
    L = legs(set(dates), extra=XL)
    report = price(L, set(dates))
    settle_legs(L)
    if probe:
        print(json.dumps(report, indent=1)); return
    prev = previous()
    # 26 Nov 2026: the cards also hold the day before until its window ends,
    # and any earlier day with a group still open (card_dates)
    cdates = card_dates(dates, now, prev)
    # 11 Nov 2026 (CARD_CONTEXT): read every pick the Card's rule admits before
    # the Card is built, so an "against" pick is never put forward
    try:
        import context_review as CX
        cands = []
        for l in L + XL:
            s_ = uk_slot(l)
            if not s_ or s_[0] not in cdates: continue
            card = CARD_ON and not l.get("cxOnly") and card_fault(l) is None
            # 12 Nov 2026 (Douglas): Daily List picks at 75%+ are read too,
            # within the daily cap, after the Card's (context_review.priority)
            # 6 Dec 2026: and every list or reserve pick a bookmaker prices (cx_wanted)
            api = card or cx_wanted(l) or (CX_LIST_MIN is not None and l.get("list") and (l.get("pModel") or 0) >= CX_LIST_MIN)
            # 6 Dec 2026 (evening): and every list or reserve pick at 70%+ takes the desk's read (cx_desk);
            # the API is never asked for one that is only the desk's
            if api or cx_desk(l):
                l["ukDate"] = s_[0]; l["cxCard"] = card; l["cxNoApi"] = not api; cands.append(l)
        CX.review(cands, now, report, desk=CX.desk_load)
        # 20 Dec 2026: whether the desk is still pushing reads (desk_freshness)
        report.setdefault("context", {})["deskFresh"] = CX.desk_freshness(now)
        for l in cands: l.pop("ukDate", None); l.pop("cxCard", None); l.pop("cxNoApi", None)
    except Exception as e:
        report.setdefault("errors", []).append(f"context: {type(e).__name__}: {str(e)[:120]}")
    # 15 Nov 2026: the first day also respects the day before's two-day group
    before = (datetime.fromisoformat(cdates[0]).date() - timedelta(days=1)).isoformat()
    days, span_taken = [], span_held(cdates[0], prev=(prev.get(before) or {}).get("groups"))
    short_log = {}
    for d in cdates:
        dl = [l for l in L if l["date"] == d]
        pd = prev.get(d) or {}
        log = list(pd.get("log") or [])
        # 25 Oct 2026: the Card replaces the older kinds as what is put forward.
        # Legs are placed by UK kick-off, so a day takes legs from every board date.
        span_taken_in = set(span_taken)
        groups = (build_card(L, d, now, prev=pd.get("groups"), log=log, taken=span_taken) if CARD_ON
                  else card_held(d, now, prev=pd.get("groups")))
        # 12 Nov 2026 (CARD_SPAN): the next day's picks a two-day group holds
        span_taken = {l["event"] for g in groups if g.get("span") for l in g["legs"]}
        # 25 Nov 2026: what the page saw of this Card day at this build (log_short)
        short = None if not CARD_ON or any(is_card(g.get("name")) for g in groups) else card_short(L, d, now, used=span_taken_in)
        try:
            if CARD_ON: short_log[d] = short_entry(L, d, now, groups, used=span_taken_in, short=short)
        except Exception as e: report.setdefault("errors", []).append(f"card-short: {type(e).__name__}: {str(e)[:120]}")
        # 11 Nov 2026: under CARD_RULE 7 the Card is the model's own picks, so the paper Model card stops
        if not CARD_MODEL_RULE: groups += build_model_card(L, d, now, prev=pd.get("groups"))
        # 16 Nov 2026: the List 2x on paper beside the Card (cardList)
        groups += build_list_card(L, d, now, prev=pd.get("groups"))
        live = [g for g in groups if g.get("status") != "underway"]
        core = [l for l in dl if not l.get("multOnly")]   # the counts the page has always shown
        days.append({"date": d, "legs": len(core), "priced": sum(1 for l in core if not l.get("est")),
                     "safe": sum(1 for l in core if safe_leg(l)), "multLegs": sum(1 for l in dl if mult_leg(l)),
                     "groups": groups,
                     "checked": iso(now), "log": log[-LOG_KEEP:],
                     "windows": card_windows(d, groups),
                     "cardLegs": sum(1 for l in L if uk_slot(l) and uk_slot(l)[0] == d and card_fault(l) is None),
                     # 11 Nov 2026 (Douglas, on the context verdicts: "I can't see those"):
                     # every pick the Card's rule admits this day, with its context
                     # verdict, shown when they make no group (or more than the groups use)
                     "cardPicks": card_picks(L, d, now) if CARD_ON else [],
                     # 13 Nov 2026: why a day has no group, said plainly on the page
                     "cardShort": short,
                     "review": {s: sum(1 for g in groups if g.get("status") == s)
                                for s in ("new", "holding", "replacement", "underway", "locked", "late")},
                     "previously": len(pd.get("groups") or []) if pd else None,
                     "avoid": avoid_list(dl),
                     "dropped": sum(1 for e in log if e["at"] == iso(now))})
        report.setdefault("review", {})[d] = days[-1]["review"]
    prices = {**past_prices(set(), now), **board_prices(L)}
    out = {"generated": iso(now), "bands": BANDS,
           "kinds": [{"name": n, "legs": k, "minChance": f, "risk": RISK.get(n)} for n, k, f, _, _ in GROUP_KINDS + WIDE_KINDS]
                    + [{"name": n, "legs": list(MULT_LEGS), "minChance": f, "risk": RISK.get(n), "target": lo}
                       for n, lo, _, f in MULT_KINDS]
                    + [{"name": n, "legs": list(CARD_LEGS), "minChance": f, "risk": RISK.get(n), "target": lo}
                       for n, lo, _, f in CARD_KINDS],
           "rules": {"minReturn": MIN_RETURN, "minN": MIN_N, "minHit": MIN_HIT, "legMin": LEG_MIN, "maxAboveBook": MAX_ABOVE_BOOK,
                     "minGroups": MIN_GROUPS, "wideMin": WIDE_MIN, "wideAboveBook": WIDE_ABOVE_BOOK,
                     "wideEstMin": WIDE_EST_MIN,
                     "mult": {"odds": list(MULT_ODDS), "fairMin": MULT_FAIR_MIN, "modelMin": MULT_MODEL_MIN,
                              "aboveBook": MULT_ABOVE_BOOK, "legs": list(MULT_LEGS), "perDay": MULT_PER_DAY},
                     "card": {"on": CARD_ON, "stopped": None if CARD_ON else CARD_STOPPED, "odds": list(CARD_ODDS), "fairMin": CARD_FAIR_MIN, "modelMin": MULT_MODEL_MIN, "book": CARD_BOOK, "bench": CARD_BENCH,
                              "coreOnly": CARD_CORE_ONLY, "coreNudge": CARD_CORE_NUDGE, "underMarket": CARD_UNDER_MARKET, "underMax": CARD_UNDER_MAX, "oppMin": CARD_OPP_MIN, "legs": list(CARD_LEGS), "floorZ": CARD_FLOOR_Z, "floorN": CARD_FLOOR_N,
                              "maxGroups": CARD_MAX_GROUPS, "stake": CARD_STAKE, "rule": CARD_RULE, "modelRule": CARD_MODEL_RULE, "build": list(CARD_BUILD),
                              "modelEdge": CARD_MODEL_EDGE, "modelOppMin": CARD_MODEL_OPP_MIN,
                              "sportsOff": sorted(CARD_SPORTS_OFF), "sportMin": CARD_SPORT_MIN,
                              "wideOdds": list(CARD_WIDE_ODDS), "wideFairMin": CARD_WIDE_FAIR_MIN, "wideRule": CARD_WIDE_RULE, "filler": CARD_FILLER, "span": CARD_SPAN, "wideLegs": list(CARD_WIDE_LEGS),
                              "aboveBook": MULT_ABOVE_BOOK, "legs": list(CARD_LEGS), "context": CARD_CONTEXT,
                              "windows": [list(w) for w in CARD_WINDOWS]}},
           "sources": report, "days": days,
           # 10 Nov 2026: each list pick's William Hill mark, for the page
           "listBooks": list_books_page(L, dates, now),
           # 11 Nov 2026: a bookmaker price for every priced game, every sport
           "prices": prices,
           # 14 Dec 2026: the build's estimate for a game no source priced, marked
           # Est on the row and never read as a price (board_estimates)
           "estPrices": board_estimates(L + XL, prices),
           # 12 Nov 2026: the context check's verdict on every read pick, keyed like
           # listBooks, for the Daily List, Starred and the slip checker (display only)
           "contexts": context_page(L + XL),
           # 15 Dec 2026: whether a doubt is Not for slips (CARD_CONTEXT_DOUBT);
           # the page and the email read it, so one switch moves every slip
           "cxDoubt": CARD_CONTEXT_DOUBT,
           # 14 Nov 2026: when the context check is paused for the API's usage
           # limit, the time it resumes, so the page says no pick is being read
           "contextPaused": (report.get("context") or {}).get("paused")}
    # The full priced pool goes in the JSON only (the page does not need it),
    # so the office can regroup later in the day from games still to start.
    full = dict(out, pool={d: [l for l in L if l["date"] == d] for d in dates})
    json.dump(full, open(os.path.join(HERE, "groupings.json"), "w"), separators=(",", ":"))
    # 25 Oct 2026: the record is the locked Card, archived as each window locks.
    for d in days: archive_locked(d, out["generated"])
    log_short(short_log, now)
    archive_pool(L, now, dates)
    update_closing(L, now, [(today + timedelta(days=i)).isoformat() for i in (-1, 0, 1)])
    record = grade()
    write_page(dict(out, check=check_pool(L)), record)
    print(f"groupings: {sum(len(d['groups']) for d in days)} groups over {len(days)} days; "
          f"{report['priced']} of {report['legs']} legs priced", file=sys.stderr)
    # 11 Nov 2026: what each price source did this build, so the log answers
    # "is Betfair / SportsGameOdds working?" without the published JSON
    def _src(name): return price_source_line(name, report.get(name))
    srcs = [x for x in (_src(n) for n in ("football", "espn", "espn_soccer", "apiSports", "pinnwire", "oddsApi", "sgo", "betfair", "matchbook", "oddsApiFootball", "oddsApiList")) if x]
    print("  prices: " + " | ".join(srcs), file=sys.stderr)
    # 3 Dec 2026: what The Odds API left unread for the tennis and rugby legs
    # (no key for the tournament, or the day's cap spent), so an estimate on
    # a Card-grade leg can be traced to its cause from the log
    oa = report.get("oddsApi")
    if isinstance(oa, dict) and (oa.get("skipped") or oa.get("noKey")):
        print(f"  Odds API unread: capped {', '.join(oa.get('skipped') or []) or 'none'}; "
              f"no key {', '.join(oa.get('noKey') or []) or 'none'}"[:1500], file=sys.stderr)
    ou = report.get("otherCardUnpriced")
    if isinstance(ou, dict):
        print(f"  Card unpriced, other sports: {ou['cardUnpriced']}"
              + (" (" + ", ".join(f"{k} {v}" for k, v in ou["bySport"].items()) + ")" if ou["bySport"] else "")
              + f", {ou['near']} within {CARD_UNPRICED_NEAR_H}h of the start" + (": " + "; ".join(
            f"{m['comp']}: {m['event']} ({m['pModel']:.0%}" + (f", {m['hours']:.0f}h out" if m.get("hours") is not None else "")
            + (", UK slate read" + UK_SLATE_WORDS.get(m.get("ukSlate"), "") if m["uk"] else ", not asked of The Odds API") + ")"
            for m in ou["legs"])[:1500] if ou["legs"] else ""), file=sys.stderr)
    # 20 Dec 2026: what each slate held, beside the legs it left unpriced
    for r in (oa, report.get("oddsApiList")):
        sline = odds_api_slate_line(r)
        if sline: print(sline + (" (list pass)" if r is report.get("oddsApiList") else ""), file=sys.stderr)
    # 4 Dec 2026: the API-Sports legs no game matched, with the games beside
    # them, so a spelling can be mapped from the log (apisports_miss_line)
    ml = apisports_miss_line(report.get("apiSports"))
    if ml: print(ml, file=sys.stderr)
    # 5 Dec 2026: the same for Pinnacle, and the union keys The Odds API
    # carries, so "UK slate read" on a rugby leg can be told from a slate
    # that does not hold its competition
    pl = pinnwire_miss_line(report.get("pinnwire"))
    if pl: print(pl, file=sys.stderr)
    pw = pinnwire_why_line(report.get("pinnwire"))
    if pw: print(pw, file=sys.stderr)
    if isinstance(oa, dict) and isinstance(ou, dict) and ou.get("bySport", {}).get("rugby"):
        print(f"  Odds API rugby keys: {', '.join(oa.get('rugbyKeys') or []) or 'none active'}"[:800], file=sys.stderr)
    # 1 Dec 2026 (night): the soccer keys The Odds API carries that no league
    # here maps to, and those the country fallback tried (_country_keys)
    oaf = report.get("oddsApiFootball")
    if isinstance(oaf, dict) and (oaf.get("soccerKeys") or oaf.get("countryKeys")):
        print(f"  Odds API football: tried by country {', '.join(oaf.get('countryKeys') or []) or 'none'}; "
              f"unmapped soccer keys {', '.join(oaf.get('soccerKeys') or []) or 'none'}"[:2000], file=sys.stderr)
    ol = oaf_miss_line(oaf)
    if ol: print(ol, file=sys.stderr)
    # 14 Nov 2026: why football legs stayed unpriced, and where, so a session
    # can tell a name API-Football spells another way (noFixture) from a game
    # it lists with no odds (noOdds) without the published JSON
    fm = report.get("football") if isinstance(report.get("football"), dict) else {}
    if fm.get("miss"):
        print("  football unpriced: " + "; ".join(
            f"{w} {n} (" + ", ".join(f"{c} {k}" for c, k in fm["missComps"].get(w, [])[:3]) + ")"
            for w, n in sorted(fm["miss"].items(), key=lambda kv: -kv[1])), file=sys.stderr)
    if fm.get("noFixture"):
        print("  football noFixture: " + "; ".join(
            f"{m['date']} {m['comp']}: {m['home']} v {m['away']}" + (f" (near: {', '.join(m['near'])})" if m["near"] else "")
            for m in fm["noFixture"])[:2000], file=sys.stderr)
    if fm.get("moved"):
        print("  football moved: " + "; ".join(
            f"{m['comp']}: {m['home']} v {m['away']} on {m['date']}, API-Football {m['afDate']}"
            for m in fm["moved"])[:2000], file=sys.stderr)
    if fm.get("kickoff"):
        print("  football kickoff: " + "; ".join(
            f"{m['date']} {m['comp']}: {m['home']} v {m['away']} board {m['board'] or '?'} UTC, API-Football "
            + "/".join(m["af"]) + (" (Card-reachable)" if m["card"] else "")
            for m in fm["kickoff"])[:2000], file=sys.stderr)
    if "cardUnpriced" in fm:
        near = fm.get("cardUnpricedNear")
        print(f"  football Card unpriced: {fm['cardUnpriced']}"
              + (f" ({near} within {CARD_UNPRICED_NEAR_H}h of the start)" if near is not None else "") + (": " + "; ".join(
            f"{m['date']} {m['comp']}: {m['home']} v {m['away']} ({m['pModel']:.0%}"
            + (f", {m['hours']:.0f}h out" if m.get("hours") is not None else "") + ")"
            for m in fm.get("cardUnpricedLegs") or [])[:1500] if fm.get("cardUnpricedLegs") else ""), file=sys.stderr)
    if fm.get("timed"):
        print(f"  football timed: {fm['timed']} leg(s) with no board kick-off took API-Football's", file=sys.stderr)
    # 11 Nov 2026: SportsGameOdds matched none of 128 games on its first build;
    # how far its legs got and what a game looked like, on its own line
    sg = report.get("sgo")
    if isinstance(sg, dict) and not sg.get("matched"):
        print("  sgo miss: " + json.dumps({k: sg[k] for k in ("named", "noSide", "noBooks", "oddKeys", "sample") if k in sg})[:1500], file=sys.stderr)
    errs = [e for e in report.get("errors", []) if any(k in e for k in ("betfair", "matchbook", "sgo", "price_"))]
    if errs: print("  price errors: " + "; ".join(errs)[:800], file=sys.stderr)
    cx = report.get("context") or {}
    print(f"  context check: {('paused until ' + cx['paused'] + ' (API usage limit)') if cx.get('paused') else 'on' if cx.get('on') else 'off (no ANTHROPIC_API_KEY)'}, {cx.get('calls', 0)} reads this build, "
          f"{cx.get('read', 0)} picks with a verdict ({cx.get('listRead', 0)} off the Card, {cx.get('desk', 0)} from the desk), {cx.get('banker', 0)} banker, {cx.get('doubt', 0)} doubt, {cx.get('against', 0)} avoid, "
          f"{cx.get('today', 0)} of {cx.get('dailyCap', 0)} units spent today ({cx.get('listToday', 0)} of {cx.get('listShare', 0)} on list reads); "
          + "; ".join(e for e in report.get("errors", []) if e.startswith("context"))[:600], file=sys.stderr)
    if cx.get("deskFresh"):
        try:
            import context_review as CX
            line = CX.desk_fresh_line(cx["deskFresh"])
            if line:
                # the ::warning:: must start a line of stdout for GitHub to annotate it
                head, _, warn = line.partition("\n")
                print(head, file=sys.stderr)
                if warn: print(warn, flush=True)
        except Exception:
            pass
    for d in days:
        r = d["review"]
        print(f"  {d['date']}: {r['holding']} holding, {r['replacement']} replaced, {r['new']} new, "
              f"{r['underway']} underway" + "".join(f"\n    dropped {e['name']} ({e['rank']}): {'; '.join(e['why'])}"
                                                   for e in d["log"] if e["at"] == d["checked"]), file=sys.stderr)

if __name__ == "__main__":
    main()
