#!/usr/bin/env python3
"""
The learning loop (9 Dec 2026, Douglas: "I need this platform to be able to
learn from itself continuously and iteratively improve the accuracy of
predictions", then "Build all and merge and push live").

    python3 learn.py            read the graded record, write learning.json
    python3 learn.py --print    the same read, printed, nothing written

Every build, after ledger.py, this reads what the site published and what
happened, and answers three questions per sport family:

  1. Tags. Every mark and group the site puts on a pick (list, reserve, the
     football blind-spot flag, home or away, each confidence band, the context
     check's calls): how many landed against how many the quoted numbers said
     would. A tally with a z-score and a tripwire state, never a fit.

  2. The live correction. Does the model run hot or cold for this family? One
     number in the log-odds of the model's pick, damped hard (RIDGE), learnt
     from the family's own graded picks.

  3. The bookmakers' weight. Where a pick had a bookmaker's fair chance on it
     before the start, how much of the rating should be the bookmakers' number
     and how much the model's? One weight per family.

Nothing learnt here is trusted on sight. Each correction is replayed walk-
forward on the family's own record: every past day is rated using only the
days before it, and the corrected number is scored against the model's own on
that day's results. A correction is switched on only when that replay passes
the site's gates (MIN_N picks judged, log loss better by MIN_GAIN, a day-
resampled p(worse) of MAX_P_WORSE or less), on every pick AND on the picks the
model rates TOP or better (the end readers bet), today AND as the record stood
a week ago (rule 5's two passes, read from the record itself, so no pending
file). It switches itself off the same way. One exception, Douglas's call on
24 Dec 2026: the NBA's bookmakers' weight, on before MIN_N games (EARLY).

What is applied: sports.py reads learning.json and rates its games through
`rate` (the Elo sports: NFL, NBA, college sports, rugby, baseball); since
30 Dec 2026 build.py rates football's league games through `rate3`, the
bookmakers' weight alone. Football's cups and tennis are learnt and reported
here but have no hook: `applied` says so per family. The model's own number is kept beside every learnt rating
(`model`), and this file always learns from that, never from its own output.

Douglas's decisions this rests on (9 Dec 2026), each one reversed by a
constant below:
  - Rule 1 ("nothing is ever fitted on record.json") stands for every model
    constant. This file is the one stated exception: a damped, gated
    correction learnt from the published record, applied on top. LIVE = False
    switches the live correction off everywhere.
  - "No bookmaker input into any model" stands for the models. The rating a
    reader sees may now lean on the bookmakers' number where the record shows
    it is the better forecast. MARKET = False switches that off everywhere.

Standard library only.
"""
import glob, gzip, json, math, os, random, sys
from datetime import date, datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
LEDGER = os.path.join(HERE, "results-ledger.json.gz")
SPORTS_GRADED = os.path.join(HERE, "sports-graded.json")
PRED_DIR = os.path.join(HERE, "predictions")
GROUPS_RECORD = os.path.join(HERE, "groupings-record.json")
OUT = os.path.join(HERE, "learning.json")

RULE = 1
LIVE = True            # the live correction may be applied (False: learnt and reported only)
MARKET = True          # the bookmakers' weight may be applied (False: learnt and reported only)
# Families a pipeline takes its rating from this file for. sports.py is the
# only hook so far; a family not here is learnt and reported, never applied.
HOOKED = {"nfl", "nba", "wnba", "mlb", "ncaab", "cfb", "rugby"}
# 30 Dec 2026 (Douglas: "Yes, all four"): football's league games take the bookmakers'
# weight too (build.py, `rate3`), never the live correction, which he was not asked about.
# Domestic and continental cups and internationals (football-cups) did not pass and have
# no hook. claude/bookmaker-corrected-football-2026-12-30.md
MARKET_HOOKED = {"football-core", "football-wider"}

# Families whose bookmakers' weight Douglas switched on before MIN_N priced
# games were judged (24 Dec 2026: "Fine, just for NBA"). `early_on`: on while
# the replay's gain is at or over MIN_GAIN on every game and at TOP+, off the
# day it is not. Once both of the gate's passes hold MIN_N games the ordinary
# gate decides alone. Take a family out of here to put it back behind the gate.
EARLY = {"nba"}

# Gates, as tune.py and sports.py.
MIN_N, MAX_P_WORSE, MIN_GAIN = 250, 0.30, 0.0005
TOP = 0.60             # the bettable end: a correction must pass there too
WARM = 100             # picks a family needs on file before its replay starts judging
WEEK = 7               # the second pass is the same read as the record stood this many days ago
RIDGE = 60.0           # damping on the live correction, in units of sum p(1-p): about 300 picks
TOP_GAP = 0.01         # at 65%+, quoted minus landed may not widen by more than a point
STALE_DAYS = 3         # a learning.json this old is not applied: the loop has stopped running
WEIGHTS = [i / 20 for i in range(21)]
# The model alone holds the rating until the bookmakers' number has beaten it
# by this much summed log loss, scaled by the weight squared: a head start.
HEAD_START = 1.5
LOOK_DAYS = 200        # football archive days read for the bookmakers' weight
BOOT = 1000
# Tags: a tag is called under or over its quote at TRIP_Z standard errors on
# TRIP_N picks, the site's rule for taking a sport off the list.
TRIP_N, TRIP_Z = 50, 2.0
RECENT_DAYS = 28
# Two money lines are a market only if their implied chances sum to a
# bookmaker's book: a little over 1. Outside this the line is a feed fault
# (one side stale, both sides the same sign) and the game keeps the model.
BOOK_SUM = (1.0, 1.2)


def _logit(p):
    p = min(max(p, 1e-4), 1 - 1e-4)
    return math.log(p / (1 - p))


def _sig(x):
    return 1 / (1 + math.exp(-max(min(x, 30), -30)))


def _load(path):
    try:
        if path.endswith(".gz"):
            with gzip.open(path, "rt", encoding="utf-8") as f:
                return json.load(f)
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError, EOFError):
        return {}


def family(sport, comp=None, tour=None):
    """The family a pick is learnt in: football by the three families the site
    already treats apart, tennis by tour, every other sport by itself."""
    if sport == "football":
        code = str(comp or "")
        if code.startswith("af."): return "football-wider"
        try:
            import trustmap
            return {"football": "football-core"}.get(trustmap._family_football(code), "football-cups")
        except Exception:
            return "football-core"
    if sport == "tennis":
        return "tennis-" + (str(tour or "").lower() or "other")
    return str(sport)


# ---------------------------------------------------------------------------
# the record, as rows
# ---------------------------------------------------------------------------

def published_rows(ledger=None):
    """One row a graded pick as published: what the tags are tallied on."""
    L = _load(LEDGER) if ledger is None else ledger
    out = []
    for r in L.get("rows") or []:
        if r.get("result") not in ("won", "lost") or not r.get("conf") or not r.get("date"): continue
        out.append({"date": r["date"], "sport": r["sport"], "fam": family(r["sport"], r.get("comp"), r.get("tour")),
                    "p": float(r["conf"]), "y": 1 if r["result"] == "won" else 0,
                    "list": bool(r.get("list")), "reserve": bool(r.get("reserve")),
                    "celtic": bool(r.get("celtic")), "side": r.get("side"), **_own_call(r)})
    return out


def _own_call(r):
    """The model's own pick on a football ledger row the bookmakers' weight
    re-rated: {"mp": its chance, "my": did it win}, or {} for every other row."""
    if r.get("sport") != "football" or r.get("modelConf") is None or not r.get("modelSide") or not r.get("score"): return {}
    try:
        hs, as_ = (int(x) for x in str(r["score"]).split("-")[:2])
    except ValueError:
        return {}
    return {"mp": float(r["modelConf"]), "my": int(("h" if hs > as_ else "a" if as_ > hs else "d") == r["modelSide"])}


def _american(x):
    """An American money line as an implied chance, or None."""
    try:
        x = float(x)
    except (TypeError, ValueError):
        return None
    if x == 0: return None
    return 100 / (x + 100) if x > 0 else -x / (-x + 100)


def fair_home(line):
    """The bookmakers' fair chance of a home win from ESPN's two money lines
    (the margin shared out in proportion), or None without both."""
    if not isinstance(line, dict): return None
    a, b = _american(line.get("mlH")), _american(line.get("mlA"))
    if not a or not b or not (BOOK_SUM[0] <= a + b <= BOOK_SUM[1]): return None
    return a / (a + b)


def model_rows(ledger=None, sports_graded=None):
    """One row a graded pick as THE MODEL called it: what the live correction
    is learnt on. Football and tennis from the ledger (their published number
    is the model's, or a re-rated football row's own call beside it); the Elo sports from sports-graded.json, where a row rated
    by this file keeps the model's own number under `model`."""
    out = []
    for r in published_rows(ledger):
        if r["sport"] in ("football", "tennis"):
            out.append({"date": r["date"], "fam": r["fam"], "p": r.get("mp", r["p"]), "y": r.get("my", r["y"])})
    G = _load(SPORTS_GRADED) if sports_graded is None else sports_graded
    for g in G.get("graded") or []:
        ph = (g.get("model") or {}).get("pHome", g.get("pHome"))
        w = g.get("winner")
        if ph is None or w not in (g.get("home"), g.get("away")) or not g.get("when"): continue
        home_won = w == g["home"]
        p = max(ph, 1 - ph)
        out.append({"date": g["when"][:10], "fam": family(g.get("sport")), "p": p,
                    "y": 1 if home_won == (ph >= 0.5) else 0})
    return out


def market_rows(ledger=None, sports_graded=None, pred_dir=None, today=None):
    """One row a graded game that had a bookmaker's fair chance on it before
    the start: the model's chances, the bookmakers', and what happened.
    Football from the prediction archive's `market` (the latest copy published
    before kick-off) with the ledger's score; the Elo sports from ESPN's money
    lines kept on the graded row."""
    out = []
    L = _load(LEDGER) if ledger is None else ledger
    res = {}
    for r in L.get("rows") or []:
        if r.get("sport") != "football" or r.get("result") not in ("won", "lost") or not r.get("score"): continue
        try:
            hs, as_ = (int(x) for x in str(r["score"]).split("-")[:2])
        except ValueError:
            continue
        res[(r["home"], r["away"], r["date"])] = (0 if hs > as_ else 1 if hs == as_ else 2, r.get("comp"))
    pred_dir = PRED_DIR if pred_dir is None else pred_dir
    today = today or date.today()
    first = (today - timedelta(days=LOOK_DAYS)).isoformat()
    latest = {}
    for path in sorted(glob.glob(os.path.join(pred_dir, "*.json"))):
        if os.path.basename(path)[:10] < first: continue
        try:
            with open(path, encoding="utf-8") as f:
                day = json.load(f)
        except (OSError, ValueError):
            continue
        for r in day if isinstance(day, list) else []:
            m, p = r.get("market") or {}, r.get("p") or {}
            if len(m.get("p") or []) != 3 or not all(k in p for k in "hda"): continue
            if r.get("kickoff") and r.get("published") and r["published"] >= r["kickoff"]: continue
            k = (r.get("home"), r.get("away"), r.get("date"))
            if k in res: latest[k] = r
    for k, r in latest.items():
        outcome, comp = res[k]
        r = {**r, "p": model_p3(r)}
        out.append({"date": k[2], "fam": family("football", comp or r.get("league")),
                    "pm": [r["p"]["h"], r["p"]["d"], r["p"]["a"]], "pk": list(r["market"]["p"]), "out": outcome})
    G = _load(SPORTS_GRADED) if sports_graded is None else sports_graded
    for g in G.get("graded") or []:
        fh = fair_home(g.get("line"))
        ph = (g.get("model") or {}).get("pHome", g.get("pHome"))
        w = g.get("winner")
        if fh is None or ph is None or w not in (g.get("home"), g.get("away")) or not g.get("when"): continue
        out.append({"date": g["when"][:10], "fam": family(g.get("sport")),
                    "pm": [ph, 1 - ph], "pk": [fh, 1 - fh], "out": 0 if w == g["home"] else 1})
    return out


# ---------------------------------------------------------------------------
# the gate: a day-resampled, paired read of corrected v the model's own number
# ---------------------------------------------------------------------------

def gate(judged, seed="", top=None):
    """judged: [(date, loss of the model's number, loss of the corrected one,
    the model's confidence in its pick)]. Returns the gate's read on every
    pick, or on those at `top` or better."""
    by = {}
    for d, a, b, conf in judged:
        if top is not None and conf < top: continue
        by.setdefault(d, []).append((a, b))
    n = sum(len(v) for v in by.values())
    if not n:
        return {"n": 0, "gain": None, "pWorse": None, "pass": False}
    days = sorted(by)
    sums = [(sum(a for a, _ in by[d]), sum(b for _, b in by[d]), len(by[d])) for d in days]
    A, B = sum(s[0] for s in sums), sum(s[1] for s in sums)
    gain = (A - B) / n
    rng = random.Random(f"learn|{seed}|{top}")
    worse = 0
    for _ in range(BOOT):
        a = b = 0.0
        for _ in sums:
            s = sums[rng.randrange(len(sums))]
            a += s[0]; b += s[1]
        worse += b >= a
    pw = worse / BOOT
    return {"n": n, "gain": round(gain, 4), "pWorse": round(pw, 3),
            "pass": bool(n >= MIN_N and gain >= MIN_GAIN and pw <= MAX_P_WORSE)}


def _by_day(rows, until=None):
    by = {}
    for r in rows:
        if until and r["date"] > until: continue
        by.setdefault(r["date"], []).append(r)
    return [(d, by[d]) for d in sorted(by)]


# ---------------------------------------------------------------------------
# 2. the live correction
# ---------------------------------------------------------------------------

def shift(p, off):
    """The model's confidence in its pick moved by `off` in the log-odds. A
    pick at evens or better never drops under evens: the correction re-rates
    a pick, it does not turn it round. (A football pick can sit under evens
    with the draw in play; that one is simply moved.)"""
    q = _sig(_logit(p) + off)
    return max(q, 0.5) if p >= 0.5 else q


def learn_offset(rows, until=None, seed=""):
    """Walk the family's picks day by day: each day's picks are corrected by
    the offset learnt from the days before (a one-step estimate, damped by
    RIDGE), and both numbers are scored on the day. Returns the offset to
    use next and the gate's read."""
    a = b = 0.0
    n = 0
    judged, top_rows = [], []
    for d, group in _by_day(rows, until):
        if n >= WARM:
            off = a / (b + RIDGE)
            for r in group:
                q = shift(r["p"], off)
                judged.append((d, -math.log(max(r["p"] if r["y"] else 1 - r["p"], 1e-9)),
                               -math.log(max(q if r["y"] else 1 - q, 1e-9)), r["p"]))
                if r["p"] >= 0.65: top_rows.append((r["p"], q, r["y"]))
        for r in group:
            a += r["y"] - r["p"]; b += r["p"] * (1 - r["p"]); n += 1
    off = a / (b + RIDGE) if n else 0.0
    g_all, g_top = gate(judged, seed + "|off"), gate(judged, seed + "|off", TOP)
    # honesty guard, as sports.py: the strongest calls may not end up quoted
    # further from what they land
    guard = True
    if top_rows:
        k = len(top_rows)
        landed = sum(y for _, _, y in top_rows) / k
        guard = abs(sum(q for _, q, _ in top_rows) / k - landed) <= abs(sum(p for p, _, _ in top_rows) / k - landed) + TOP_GAP
    return {"value": round(off, 4), "picks": n, "all": g_all, "top": g_top, "guard": guard,
            "pass": bool(g_all["pass"] and g_top["pass"] and guard)}


# ---------------------------------------------------------------------------
# 3. the bookmakers' weight
# ---------------------------------------------------------------------------

def pool(pm, pk, w):
    """The model's chances and the bookmakers', pooled in the logs: w is the
    weight on the bookmakers (0 the model alone, 1 the bookmakers alone)."""
    q = [math.exp((1 - w) * math.log(max(a, 1e-4)) + w * math.log(max(b, 1e-4))) for a, b in zip(pm, pk)]
    s = sum(q)
    return [x / s for x in q]


def learn_weight(rows, until=None, seed=""):
    """Walk the family's priced games day by day: each day is rated with the
    weight that had the lowest log loss on the days before (the model alone
    keeps a head start), and scored beside the model's own number."""
    tot = [0.0] * len(WEIGHTS)
    n = 0
    judged = []

    def best():
        return WEIGHTS[min(range(len(WEIGHTS)), key=lambda i: tot[i] + HEAD_START * WEIGHTS[i] ** 2)]
    for d, group in _by_day(rows, until):
        if n >= WARM:
            w = best()
            for r in group:
                q = pool(r["pm"], r["pk"], w)
                judged.append((d, -math.log(max(r["pm"][r["out"]], 1e-4)), -math.log(q[r["out"]]), max(r["pm"])))
        for r in group:
            for i, w in enumerate(WEIGHTS):
                tot[i] += -math.log(pool(r["pm"], r["pk"], w)[r["out"]])
            n += 1
    g_all, g_top = gate(judged, seed + "|mkt"), gate(judged, seed + "|mkt", TOP)
    return {"w": best() if n else 0.0, "priced": n, "all": g_all, "top": g_top,
            "pass": bool(g_all["pass"] and g_top["pass"])}


def early_on(fam, now, then):
    """True while a family in EARLY takes its bookmakers' weight ahead of the
    gate: today's read or last week's still holds under MIN_N judged games (on
    every game or at TOP+), and today's gain is MIN_GAIN or better on both."""
    if fam not in EARLY: return False
    if min(g[k]["n"] for g in (now, then) for k in ("all", "top")) >= MIN_N: return False
    return all((now[k]["gain"] or 0) >= MIN_GAIN for k in ("all", "top"))


# ---------------------------------------------------------------------------
# 1. tags
# ---------------------------------------------------------------------------

def _tally(rows):
    n = len(rows)
    if not n: return None
    won = sum(r["y"] for r in rows); q = sum(r["p"] for r in rows); v = sum(r["p"] * (1 - r["p"]) for r in rows)
    z = (won - q) / math.sqrt(v) if v > 0 else 0.0
    state = "thin" if n < TRIP_N else "under" if z <= -TRIP_Z else "over" if z >= TRIP_Z else "on quote"
    return {"n": n, "landed": round(won / n, 4), "quoted": round(q / n, 4), "z": round(z, 2), "state": state}


def tags(rows, today=None, groups_record=None):
    """Every tag the ledger can tell apart, landed v quoted, on the whole
    record and on the last RECENT_DAYS days. Picks at 55%+ unless the tag says
    otherwise (a Lean or better: what the page calls a read)."""
    today = today or date.today()
    recent = (today - timedelta(days=RECENT_DAYS)).isoformat()
    read = [r for r in rows if r["p"] >= 0.55]
    sets = [("Daily List picks", [r for r in rows if r["list"]]),
            ("Reserve picks", [r for r in rows if r["reserve"]])]
    for fam in sorted({r["fam"] for r in read}):
        fr = [r for r in read if r["fam"] == fam]
        sets.append((f"{fam}: every pick at 55%+", fr))
        for lo, hi in ((0.55, 0.65), (0.65, 0.75), (0.75, 0.85), (0.85, 1.01)):
            sets.append((f"{fam}: {int(lo * 100)}-{min(int(hi * 100), 100)}%", [r for r in fr if lo <= r["p"] < hi]))
        sets.append((f"{fam}: on the Daily List", [r for r in rows if r["fam"] == fam and r["list"]]))
        sets.append((f"{fam}: in the reserve", [r for r in rows if r["fam"] == fam and r["reserve"]]))
        if fam.startswith("football"):
            sets.append((f"{fam}: home picks", [r for r in fr if r["side"] == "h"]))
            sets.append((f"{fam}: away picks", [r for r in fr if r["side"] == "a"]))
            sets.append((f"{fam}: blind-spot flag", [r for r in fr if r["celtic"]]))
    out = []
    for name, rs in sets:
        t = _tally(rs)
        if not t: continue
        t["tag"] = name
        late = _tally([r for r in rs if r["date"] >= recent])
        if late: t["recent"] = {k: late[k] for k in ("n", "landed", "quoted", "z")}
        out.append(t)
    # the context check's calls, from the groups record (graded there, read here)
    R = _load(GROUPS_RECORD) if groups_record is None else groups_record
    for key, name in (("clear", "banker"), ("caution", "doubt"), ("against", "avoid")):
        c = ((R.get("cardContext") or {}).get("rule2") or {}).get(key)
        if not c or not c.get("legs"): continue
        n = c["legs"]
        out.append({"tag": f"Context check: {name}", "n": n, "landed": c.get("rate"), "quoted": c.get("model"),
                    "z": c.get("zModel"),
                    "state": "thin" if n < TRIP_N else "under" if (c.get("zModel") or 0) <= -TRIP_Z
                    else "over" if (c.get("zModel") or 0) >= TRIP_Z else "on quote"})
    return out


# ---------------------------------------------------------------------------
# the whole read
# ---------------------------------------------------------------------------

def learn(today=None, ledger=None, sports_graded=None, pred_dir=None, groups_record=None):
    today = today or date.today()
    week_ago = (today - timedelta(days=WEEK)).isoformat()
    L = _load(LEDGER) if ledger is None else ledger
    G = _load(SPORTS_GRADED) if sports_graded is None else sports_graded
    mrows = model_rows(L, G)
    krows = market_rows(L, G, pred_dir, today)
    fams = {}
    for fam in sorted({r["fam"] for r in mrows} | {r["fam"] for r in krows}):
        fm = [r for r in mrows if r["fam"] == fam]
        fk = [r for r in krows if r["fam"] == fam]
        off_now, off_then = learn_offset(fm, seed=fam), learn_offset(fm, until=week_ago, seed=fam)
        w_now, w_then = learn_weight(fk, seed=fam), learn_weight(fk, until=week_ago, seed=fam)
        hooked, m_hooked = fam in HOOKED, fam in HOOKED or fam in MARKET_HOOKED
        off_on = bool(LIVE and off_now["pass"] and off_then["pass"])
        early = early_on(fam, w_now, w_then)
        w_on = bool(MARKET and ((w_now["pass"] and w_then["pass"]) or early) and w_now["w"] > 0)
        fams[fam] = {
            "offset": {**off_now, "passWeekAgo": off_then["pass"], "on": off_on, "applied": bool(off_on and hooked)},
            "market": {**w_now, "passWeekAgo": w_then["pass"], "on": w_on, "applied": bool(w_on and m_hooked),
                       "early": bool(w_on and early)},
            "hooked": m_hooked}
    return {"generated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "rule": RULE,
            "asOf": today.isoformat(),
            "gates": {"minN": MIN_N, "maxPWorse": MAX_P_WORSE, "minGain": MIN_GAIN, "top": TOP, "ridge": RIDGE,
                      "live": LIVE, "market": MARKET, "early": sorted(EARLY)},
            "families": fams, "tags": tags(published_rows(L), today, groups_record)}


# ---------------------------------------------------------------------------
# the hook: what a pipeline calls
# ---------------------------------------------------------------------------

def load(path=None, now=None):
    """learning.json, or {} (then `rate` hands every number back unchanged):
    {} for another RULE's file, an unreadable one, or one older than
    STALE_DAYS. The loop switches a correction off by rewriting this file, so
    a file nothing has rewritten is not trusted: if learn.py stops running,
    every rating goes back to the model."""
    d = _load(path or OUT)
    if not isinstance(d, dict) or d.get("rule") != RULE: return {}
    try:
        made = datetime.strptime(d.get("generated") or "", "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except ValueError:
        return {}
    if (now or datetime.now(timezone.utc)) - made > timedelta(days=STALE_DAYS): return {}
    return d


def model_p3(g):
    """A football row's chances as the model alone made them."""
    return (g.get("model") or {}).get("p") or g.get("p") or {}


def rate3(fam, p, fair, cfg=None):
    """The rating for a football league game: ({h, d, a}, how). `p` is the
    model's own three chances, `fair` the bookmakers' [h, d, a] with the margin
    out. `how` is None when the model's numbers stand."""
    mk = (((cfg or {}).get("families") or {}).get(fam) or {}).get("market") or {}
    if not (MARKET and fam in MARKET_HOOKED and mk.get("applied") and mk.get("w")): return p, None
    try:
        fair = [float(x) for x in fair]
    except (TypeError, ValueError):
        return p, None
    if len(fair) != 3 or not all(0 < x < 1 for x in fair) or abs(sum(fair) - 1) > 0.02: return p, None
    q = pool([p[k] for k in "hda"], fair, mk["w"])
    return ({k: round(x, 4) for k, x in zip("hda", q)},
            {"fair": [round(x, 4) for x in fair], "w": mk["w"], "by": "bookmakers" if mk["w"] >= 0.995 else "blend"})


def rate(fam, p_home, fair=None, cfg=None):
    """The rating for a two-way game: (chance of a home win, how). `p_home` is
    the model's own number; `fair` the bookmakers' fair chance of a home win
    when one is on the game. `how` is None when the model's number stands,
    else what moved it: {"model", "offset"?, "fair"?, "w"?, "by"}."""
    f = ((cfg or {}).get("families") or {}).get(fam) or {}
    q, how = p_home, {}
    off = f.get("offset") or {}
    if LIVE and off.get("applied") and off.get("value"):
        # the correction re-rates the model's pick and never hands it to the
        # other side: an away pick cut to evens stays a shade under 50% home
        conf = max(shift(max(q, 1 - q), off["value"]), 0.5 + 1e-6)
        q = conf if q >= 0.5 else 1 - conf
        how["offset"] = off["value"]
    mk = f.get("market") or {}
    if MARKET and mk.get("applied") and mk.get("w") and fair is not None and 0 < fair < 1:
        q = pool([q, 1 - q], [fair, 1 - fair], mk["w"])[0]
        how.update(fair=round(fair, 4), w=mk["w"])
    if not how or abs(q - p_home) < 5e-5:
        return p_home, None
    how["model"] = round(p_home, 4)
    # what the rating is: the bookmakers' number outright, a blend of the two, or the model's corrected
    how["by"] = "bookmakers" if how.get("w", 0) >= 0.995 else "blend" if how.get("w") else "model"
    return q, how


# ---------------------------------------------------------------------------

HELD = ("on", "applied", "early")


def hold(out, prev):
    """One decision a day. The site builds about seven times a day and the
    record moves a little each time; a family near a gate could switch on and
    off between builds, and a weight step moves every lined game's rating.
    So what the first build of a day decided (on or off, the offset, the
    weight) stands for that day: later builds refresh the evidence beside it
    and say `held`. A new day, a new RULE, a change to EARLY, a family
    given a hook since or no earlier file decides afresh."""
    if not isinstance(prev, dict) or prev.get("rule") != out["rule"] or prev.get("asOf") != out["asOf"]:
        return out
    if (prev.get("gates") or {}).get("early", []) != (out.get("gates") or {}).get("early", []):
        return out
    for fam, f in out["families"].items():
        p = (prev.get("families") or {}).get(fam)
        if not p or bool(p.get("hooked")) != bool(f.get("hooked")): continue
        for part, value in (("offset", "value"), ("market", "w")):
            if part not in p: continue
            for k in HELD + (value,):
                if k in p[part]: f[part][k] = p[part][k]
            f[part]["held"] = True
    return out


def lines(out):
    """The read as text: the build log and the nightly review."""
    yield f"learning loop, rule {out['rule']}, as of {out['asOf']}"
    for fam, f in out["families"].items():
        o, m = f["offset"], f["market"]
        def read(g):
            return "no picks judged" if not g["n"] else f"{g['n']} judged, {g['gain']:+.4f}, p(worse) {g['pWorse']:.2f}"
        state = lambda x: "ON (early, the owner's call)" if x["applied"] and x.get("early") else "ON" if x["applied"] else "passes, no hook yet" if x["on"] else "off"
        yield (f"  {fam}: live correction {o['value']:+.3f} on {o['picks']} picks ({read(o['all'])}; "
               f"{int(TOP * 100)}%+ {read(o['top'])}) -> {state(o)}")
        if m["priced"]:
            yield (f"  {fam}: bookmakers' weight {m['w']:.2f} on {m['priced']} priced ({read(m['all'])}; "
                   f"{int(TOP * 100)}%+ {read(m['top'])}) -> {state(m)}")
    trip = [t for t in out["tags"] if t["state"] in ("under", "over")]
    yield f"  tags: {len(out['tags'])} tallied, {len(trip)} off their quote by {TRIP_Z:g}+ standard errors on {TRIP_N}+ picks"
    for t in trip:
        yield f"    {t['tag']}: {t['landed']:.1%} landed v {t['quoted']:.1%} quoted on {t['n']} (z {t['z']:+.2f}, {t['state']})"


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    out = hold(learn(), _load(OUT))
    for line in lines(out):
        print(line)
    if "--print" in argv:
        return 0
    # written whole or not at all: a half-written file would read as "no learning"
    tmp = OUT + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1, sort_keys=True)
        f.write("\n")
    os.replace(tmp, OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
