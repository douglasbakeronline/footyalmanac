#!/usr/bin/env python3
"""
Build the dashboard payload.

    python3 build.py --days 4 --top 50

Reads openfootball, rates every team, prices every upcoming fixture, keeps the
top N by confidence per day, writes data.json next to index.html.
"""
import argparse, concurrent.futures as cf, json, math, os, sys, time
from collections import defaultdict
from datetime import date, datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E
import sources as S
from bands import band_rate
import rankings as RK
import shots as X
import agree as AG
import learn as LN

# The global split-year season, from today's date (engine.current_season;
# 25 Oct 2026, bug 6). ALMANAC_SEASON still overrides it for a replay.
SEASON = os.environ.get("ALMANAC_SEASON") or E.current_season("en.1")
PREV = E.season_prev(SEASON)
CODES = [c for c in E.LEAGUES if c not in E.AF_DUPLICATES]

# Manual per-team adjustment on expected goals. 1.0 = no change.
# The model reads last season's results and nothing else, so it is blind to
# transfers, injuries and managerial change. This is the hook for that.
# Example: "Liverpool": {"att": 0.95, "def": 1.05, "why": "Slot sacked, squad unsettled"}
ADJUSTMENTS = {}
_HERE = os.path.dirname(os.path.abspath(__file__))
_ADJ_FILE = os.path.join(_HERE, "adjustments.json")
if os.path.exists(_ADJ_FILE):
    ADJUSTMENTS = json.load(open(_ADJ_FILE))

# Unavailable players, entered by hand. See absences.json and
# engine.absence_factors for how a squad list becomes a rating adjustment.
ABSENCES = {}
_ABS_FILE = os.path.join(_HERE, "absences.json")
if os.path.exists(_ABS_FILE):
    ABSENCES = {k: v for k, v in json.load(open(_ABS_FILE)).items()
                if not k.startswith("_")}


# The Daily List: the fixtures obvious enough to serve on their own. The model's
# number and nothing else, no bookmaker input, so it stays an independent read.
#
# Why 75%: on the walk-forward (predictability.py, re-run 27 Sep 2026 with the
# current calibration.json), league fixtures the model rated 75%+ landed 78.9%
# of the time in 2025/26 (242 games) and 76.2% in 2026/27 so far (21).
# Raising it further buys little: the model's most extreme numbers are its
# least well calibrated. So the bar is set where hit rate stops climbing, and
# the rest of the selection is about removing games the model cannot see.
# Internationals are rated by a separate fit (tune_international.py); on its
# 2026 holdout, calibrated calls at 75%+ landed 81.6% (49 games).
# The shared rule (sports.list_threshold): the lowest confidence at which
# calls landed 75%+ in every test window with 30+ such calls. League
# fixtures: 75% (2025/26 78.9% of 242; 2026/27 76.2% of 21, too few to count
# yet). Internationals: 55%, where the 2026 holdout landed 75.7% of 177, since
# the international fit under-quotes itself.
# Raised to 80% on 29 Sep 2026 at Douglas's request after Burundi 2-2 Algeria:
# the list is for the strongest calls in the world, so every pick must come
# from a level whose calls landed at least four in five (LIST_MIN_HIT 0.80),
# not three in four. By the same rule on the same bands: leagues 80% (2025/26
# 84.0% of 131; 2026/27 has 10, too few), internationals 75% (2026 81.6% of
# 49), ranked internationals 75% (2026 84.3% of 89; 2022-24 82.6% of 483).
# 26 Dec 2026, Douglas: "The daily list has to be near guaranteed winners from
# all sports fixtures", with no bookmaker input: 85% for every football pick
# (leagues were 80%, internationals 75%, the wider leagues 75%). The published
# record to 25 Dec at 85%+: 77 of 83, against 72 of 85 at 80-85% and 83 of 110
# at 75-80%. The core leagues' replay does not back it up: 85%+ landed 24 of 36
# and 5 of 6 there, no better than 80%+, so football is the sport where a high
# number is worth least and its picks are for reading, not trusting blind.
# What drops out goes to the reserve. claude/near-certain-2026-12-26.md.
LIST_MIN = {"league": 0.85, "intl": 0.85,
            # an international adjusted by the FIFA ranking (rankings.py): the
            # ranking model's own test, 60%+ landed 77.8% of 536 in 2025 and
            # 75.3% of 190 in 2026. An out-of-time check (29 Sep 2026, weights
            # frozen, Oct 2022 - Oct 2024, the years FIFA's public history
            # covers) landed 73.7% of 949 at 60%+ and 76.5% of 791 at 65%+,
            # so at the old 75% target the bar was 65%; at 80% it is 75%.
            "intlRanked": 0.85}
RANK_OWN_MIN = 0.75      # what a ranked international needs on the model's own number
# A ranked international must also clear the unranked bar on the model's own
# number, before the FIFA ranking moved it. Where both reads agreed at 75%+,
# 88.2% of 288 landed (ranktest.py, 2022-24); where only the ranking carried
# the pick over, 74.4% of 195. Burundi v Algeria was 57% before the ranking.
LIST_BACKTEST = {"fit": {"season": "2025-26", "n": 242, "hit": 0.789},
                 "check": {"season": "2026-27", "n": 21, "hit": 0.762},
                 "intl": {"season": "2026", "n": 49, "hit": 0.816}}

# How calls at each level landed on games the model was never tuned on, shown
# on every row so a reader can weigh the number: "calls at 70%+ landed 78%".
# League: 2026/27 where a band has 30+ games, else 2025/26. Internationals:
# the 2026 holdout. Same walk-forward as above.
ACCURACY_BANDS_RANKED = [{"from": 0.55, "hit": 0.7436, "n": 234, "quoted": 0.7148}, {"from": 0.6, "hit": 0.7526, "n": 190, "quoted": 0.7475}, {"from": 0.65, "hit": 0.7986, "n": 144, "quoted": 0.787}, {"from": 0.7, "hit": 0.8235, "n": 119, "quoted": 0.8099}, {"from": 0.75, "hit": 0.8427, "n": 89, "quoted": 0.8377}, {"from": 0.8, "hit": 0.8387, "n": 62, "quoted": 0.8652}, {"from": 0.85, "hit": 0.9394, "n": 33, "quoted": 0.9006}]
ACCURACY_BANDS = {"league": {"check": [{"from": 0.45, "hit": 0.5498, "n": 733, "quoted": 0.5504}, {"from": 0.5, "hit": 0.597, "n": 474, "quoted": 0.5921}, {"from": 0.55, "hit": 0.6714, "n": 280, "quoted": 0.639}, {"from": 0.6, "hit": 0.7459, "n": 181, "quoted": 0.6755}, {"from": 0.65, "hit": 0.7767, "n": 103, "quoted": 0.7145}, {"from": 0.7, "hit": 0.7347, "n": 49, "quoted": 0.7605}, {"from": 0.75, "hit": 0.7619, "n": 21, "quoted": 0.8041}, {"from": 0.8, "hit": 0.8, "n": 10, "quoted": 0.8354}], "fit": [{"from": 0.45, "hit": 0.5564, "n": 4371, "quoted": 0.5599}, {"from": 0.5, "hit": 0.6032, "n": 2916, "quoted": 0.6028}, {"from": 0.55, "hit": 0.6524, "n": 1910, "quoted": 0.6447}, {"from": 0.6, "hit": 0.6879, "n": 1163, "quoted": 0.6904}, {"from": 0.65, "hit": 0.7287, "n": 726, "quoted": 0.7315}, {"from": 0.7, "hit": 0.778, "n": 419, "quoted": 0.775}, {"from": 0.75, "hit": 0.7893, "n": 242, "quoted": 0.8127}, {"from": 0.8, "hit": 0.8397, "n": 131, "quoted": 0.8471}]}, "intl": [{"from": 0.45, "hit": 0.6756, "n": 299, "quoted": 0.6093}, {"from": 0.5, "hit": 0.7118, "n": 229, "quoted": 0.6508}, {"from": 0.55, "hit": 0.7571, "n": 177, "quoted": 0.6877}, {"from": 0.6, "hit": 0.7687, "n": 134, "quoted": 0.725}, {"from": 0.65, "hit": 0.7822, "n": 101, "quoted": 0.7581}, {"from": 0.7, "hit": 0.7971, "n": 69, "quoted": 0.7983}, {"from": 0.75, "hit": 0.8163, "n": 49, "quoted": 0.8255}, {"from": 0.8, "hit": 0.8667, "n": 30, "quoted": 0.8581}]}


def solve_goals(grid, pick, target):
    """The grid whose `pick` ("home" / "away") probability is `target`, found by
    scaling that side's expected goals by k and the other side's by 1/k."""
    def at(k):
        return grid(k, 1 / k) if pick == "home" else grid(1 / k, k)
    lo, hi = 0.25, 4.0
    if not (at(lo)[pick] <= target <= at(hi)[pick]):
        return None
    for _ in range(40):
        mid = math.sqrt(lo * hi)
        if at(mid)[pick] < target:
            lo = mid
        else:
            hi = mid
    return at(math.sqrt(lo * hi))


# English step 3 (API-Football, sources.AF), replayed 30 Sep 2026 with the
# live calibration curve: harder to call than the leagues above (log loss
# 1.034 v ~1.016), and no level lands 80% with 30+ calls (75%+: 78.6% of 56;
# 80%+: 88.0% of 25), so no Daily List place under the shared rule. Its rows
# show these bands, its own, and may reach the reserve.
ACCURACY_BANDS_STEP3 = [{"from": 0.45, "hit": 0.5277, "n": 1103, "quoted": 0.5622}, {"from": 0.5, "hit": 0.5664, "n": 768, "quoted": 0.6001}, {"from": 0.55, "hit": 0.6116, "n": 502, "quoted": 0.6409}, {"from": 0.6, "hit": 0.657, "n": 309, "quoted": 0.6834}, {"from": 0.65, "hit": 0.7303, "n": 178, "quoted": 0.7285}, {"from": 0.7, "hit": 0.7905, "n": 105, "quoted": 0.766}, {"from": 0.75, "hit": 0.7857, "n": 56, "quoted": 0.8028}, {"from": 0.8, "hit": 0.88, "n": 25, "quoted": 0.8395}]
NO_LIST = set(S.AF_BOARD_ONLY)   # replayed and below the bar: board and reserve only
# A club with no prior season stays flagged under Celtic's Law until it has
# this many games this season (25 Oct 2026, bug 11). Matches the point at
# which engine.blend has mostly stopped leaning on the (absent) prior.
NO_PRIOR_GAMES = 6


def no_prior_reason(name, prow, played):
    """The Celtic's Law reason for a club with no prior season and fewer than
    NO_PRIOR_GAMES games this season, or None. (A side with nothing played
    at all is "unrated" and never reaches the board.)"""
    if prow is not None or not played or played >= NO_PRIOR_GAMES:
        return None
    return f"{name} has no prior season on file, rated from {played} game{'' if played == 1 else 's'} this season"
# New competitions not yet replayed: on their board, off the Daily List and
# the reserve (the standing rule for a new league).
NEW_BOARD_ONLY = {"en.faq"} | set(S.AF_NEW)   # AF_NEW: Croatia, Hungary, Serbia, Ukraine, Korea (21 Oct 2026)

# The discovery-replay leagues (engine.AF_EXTRA): their own bands, from the
# 2025 replay, and their own list bar by the shared rule: 75%+ landed 82.3%
# of 2,236 (2025) and 80.0% of 765 (2026 so far); 70%+ 79.1% / 75.8% fails.
ACCURACY_BANDS_AFX = [{"from": 0.45, "hit": 0.5838, "n": 29687, "quoted": 0.5709}, {"from": 0.5, "hit": 0.6261, "n": 20677, "quoted": 0.6132}, {"from": 0.55, "hit": 0.6695, "n": 13872, "quoted": 0.657}, {"from": 0.6, "hit": 0.7121, "n": 9156, "quoted": 0.7003}, {"from": 0.65, "hit": 0.7483, "n": 5916, "quoted": 0.7425}, {"from": 0.7, "hit": 0.7908, "n": 3662, "quoted": 0.7849}, {"from": 0.75, "hit": 0.8229, "n": 2236, "quoted": 0.8239}, {"from": 0.8, "hit": 0.853, "n": 1272, "quoted": 0.8628}, {"from": 0.85, "hit": 0.8997, "n": 628, "quoted": 0.9036}]
LIST_MIN_AFX = 0.85     # 0.75 until 26 Dec 2026, see LIST_MIN
# A league rated on shots (shots.py): 88%, where five replayed seasons landed 169
# of 189 (89%, quoted 91%); 85%+ landed 86%. claude/shots-rating-2026-12-26.md.
LIST_MIN_SHOTS = 0.88
# How those leagues' calls landed on the same five seasons (2022-23 to 2026-27).
ACCURACY_BANDS_SHOTS = [{"from": 0.45, "hit": 0.5737, "n": 16966, "quoted": 0.57}, {"from": 0.5, "hit": 0.6184, "n": 11676, "quoted": 0.613}, {"from": 0.55, "hit": 0.6627, "n": 7886, "quoted": 0.656}, {"from": 0.6, "hit": 0.7056, "n": 5153, "quoted": 0.7}, {"from": 0.65, "hit": 0.7516, "n": 3342, "quoted": 0.741}, {"from": 0.7, "hit": 0.7916, "n": 2102, "quoted": 0.781}, {"from": 0.75, "hit": 0.8237, "n": 1282, "quoted": 0.818}, {"from": 0.8, "hit": 0.852, "n": 716, "quoted": 0.853}, {"from": 0.85, "hit": 0.8605, "n": 337, "quoted": 0.888}]


def accuracy_for(conf, intl, ranked=False, league=None):
    """The tested rate for a pick at this confidence: its own band
    (bands.band_rate), not every call above it (6 Oct 2026)."""
    def tag(b, season):
        return dict(b, season=season) if b else None
    if league in S.AF_CUPS:
        return None                      # no replay yet: no backtest band to quote
    meta = E.LEAGUES.get(league) or {}
    if league is not None and meta.get("cup") and not meta.get("international"):
        # Native cups and continental ties (FA Cup, EFL Trophy, eu.*, UWCL,
        # CAF CL...) were quoting the core-league rate, which was never
        # measured on them; cup favourites land far under it (56.5% v 69.7%,
        # 19 Oct 2026). No family of its own, no rate (25 Oct 2026, bug 12).
        return None
    if league in S.AF_NEW:
        return None                      # new competitions, no replay yet (NEW_BOARD_ONLY)
    if league in S.AF_EXTRA:
        return tag(band_rate(conf, ACCURACY_BANDS_AFX), "2025, wider leagues")
    if league in X.ACTIVE:
        return tag(band_rate(conf, ACCURACY_BANDS_SHOTS), "2022-26, shots and goals")
    if league in NO_LIST:
        return tag(band_rate(conf, ACCURACY_BANDS_STEP3), "2025-26, step 3")
    if intl and ranked:
        return tag(band_rate(conf, ACCURACY_BANDS_RANKED), "2026, with FIFA ranking")
    if intl:
        return tag(band_rate(conf, ACCURACY_BANDS["intl"]), "2026")
    c = band_rate(conf, ACCURACY_BANDS["league"]["check"])
    if c and c["n"] >= 30:
        return tag(c, "2026-27")
    return tag(band_rate(conf, ACCURACY_BANDS["league"]["fit"]), "2025-26")


def shot_ratings(prior_used, played_rows, fetch=None):
    """({league: last season's ratings}, {league: this season's}) from shots as
    well as goals, and X.ACTIVE set to the leagues that have both. Each league
    passes or fails whole (shots.league), and says which in the build log. A
    fault here only ever puts a league back on goals."""
    prior, cur = {}, {}
    X.ACTIVE.clear()
    if not X.ON:
        return prior, cur
    fetch = fetch or X.fetch
    codes = [c for c in X.CODES if c in prior_used]
    def read(c):
        try:
            return c, fetch(c, prior_used[c][0]), fetch(c, E.LEAGUES[c].get("season", SEASON)), None
        except Exception as e:
            return c, [], [], f"not read ({type(e).__name__})"
    with cf.ThreadPoolExecutor(max_workers=4) as pool:
        got = list(pool.map(read, codes))
    off = []
    for c, last_rows, now_rows, why in got:
        last, now = prior_used[c][1], played_rows.get(c, [])
        pp, cp, conv, no = X.league(c, last, now, last_rows, now_rows)
        why = why or no
        if why:
            off.append(f"{c} ({why})")
            continue
        prior[c] = E.strength_from_table(X.add(E.build_table(last), last, pp, conv), k=X.SHRINK, shots=True)
        cur[c] = E.strength_from_table(X.add(E.build_table(now), now, cp, conv), k=X.SHRINK, shots=True) if now else {}
        X.ACTIVE.add(c)
        print(f"  shots {c}: {len(pp)} of {len(last)} last season, {len(cp)} of {len(now)} this season", file=sys.stderr)
    print(f"  shots: {len(X.ACTIVE)} league(s) rated on shots and goals"
          + (f"; on goals alone: {', '.join(off)}" if off else ""), file=sys.stderr)
    return prior, cur


def list_eligible(g):
    """Whether a fixture is obvious enough for the Daily List.

    A win pick, never a draw, at LIST_MIN or above, and nothing the model is
    blind to: no Celtic's Law flag, no unrated side, and every club rated from
    a prior season on file. That last condition is not on the board: a club in
    a league with no history gets a rating from its first few games and counts
    as rated there, which is exactly how a mislabelled feed (El Salvador as
    Slovenia, Sep 2026) produced confident-looking rows. National teams carry
    no domestic table, so their gate is simply having a rating at all.
    """
    return list_reason(g) is None


UNRATED_KEEP = 40     # competitions named on the build log's "unrated sides:" line


def unrated_line(named, keep=UNRATED_KEEP):
    """The build log's line naming every side a fixture was dropped for (no
    rating on file), by competition, most first (10 Dec 2026). Until then
    only the count was printed (79 to 81 a build), so a club spelt another
    way by a source than in its table would vanish from the board unseen,
    against rule 6. A name here that is a known club is a spelling for
    sources.LIVE_NAMES; a cup's lower-league or reserve side is expected."""
    by = {}
    for code, name, *_ in named:
        by.setdefault(code, []).append(name)
    parts = []
    for code, names in sorted(by.items(), key=lambda kv: (-len(kv[1]), kv[0])):
        uniq = sorted(set(names))
        parts.append(f"{code} {len(names)}: " + ", ".join(uniq[:6]) + (f" (+{len(uniq) - 6})" if len(uniq) > 6 else ""))
    shown = parts[:keep]
    more = f"; and {len(parts) - keep} more competition(s)" if len(parts) > keep else ""
    return "  unrated sides: " + "; ".join(shown) + more


UNRATED_WHY_KEEP = 30  # sides named on the "unrated why:" line
WHY_GROUP_MIN = 4      # sides of one competition with one reason read as one entry


def unrated_why(src, prior_name, cur_name, team):
    """13 Dec 2026: why a club side came out unrated, from what team_block
    resolved. "no division" when no league on file fits the club under its
    own name or a fuzzy match (domestic_of found nothing); otherwise the
    division it was rated in and the name the prior season was asked for,
    so a spelling miss shows which side of the match failed."""
    if not src:
        return "no division"
    asked = prior_name if prior_name and prior_name != team else "its own name"
    where = "not in its table" if not cur_name else "0 played"
    return f"{src}: no prior as {asked}, {where}"


def fdx_next_line(fixtures, start, end, info, fdx=None, keep=8):
    """14 Dec 2026: the football-data.co.uk leagues' fixtures this run, one
    line: per league the season's played rows and its unplayed rows inside
    the window, then what the next-round file held (rows, how many are ours,
    its columns when Country or League is missing, and the Country / League
    pairs when none is ours). Log only."""
    fdx = S.FDX if fdx is None else fdx
    lo, hi = start.isoformat(), end.isoformat()
    parts = []
    for c in sorted(fdx):
        rows = fixtures.get(c) or []
        played = sum(1 for r in rows if r.get("hg") is not None)
        ahead = sum(1 for r in rows if r.get("hg") is None and lo <= (r.get("date") or "") <= hi)
        parts.append(f"{c} {played} played, {ahead} in window")
    f = info or {}
    if not f:
        return "  football-data next round: " + "; ".join(parts) + "; file not read"
    if not f.get("bytes"):
        return "  football-data next round: " + "; ".join(parts) + "; file empty or unreachable"
    ours = {(v[1], v[2]) for v in fdx.values()}
    mine = sum(n for k, n in f.get("pairs", {}).items() if k in ours)
    tail = f"; file {f.get('rows', 0)} rows ({f.get('bytes', 0)} bytes), {mine} ours"
    flds = f.get("fields") or []
    if "Country" not in flds or "League" not in flds:
        tail += ", columns: " + ", ".join(flds[:12])
    if f.get("rows") and not mine:
        seen = sorted(f.get("pairs", {}).items(), key=lambda kv: (-kv[1], kv[0]))
        tail += "; pairs: " + "; ".join(f"{k[0]}|{k[1]} {n}" for k, n in seen[:keep])
    return "  football-data next round: " + "; ".join(parts) + tail


def unrated_why_line(named, keep=UNRATED_WHY_KEEP):
    """13 Dec 2026: the reason beside each unrated side outside the
    API-Football wider leagues (one source each, found by exact name, so a
    Thai or Luxembourg side with no table is expected). NEC Nijmegen (KNVB
    Beker), FC Lugano and Universitatea Craiova (Conference League) were
    named on the 13 Dec "unrated sides:" line with no way to tell a missing
    division from a spelling (rule 6). None when there is nothing to say."""
    seen, groups = set(), {}
    for item in named:
        # 19 Dec 2026: only the wider leagues ("af.") are skipped. The test
        # had been startswith("af"), which took API-Football's domestic cups
        # ("afc.") out too, so the 19 Dec builds dropped 32 Israel State Cup
        # sides (afc.384) and 12 QSL Cup sides (afc.677) with no reason given.
        if len(item) < 3 or not item[2] or str(item[0]).startswith("af."):
            continue
        code, name, why = item[0], item[1], item[2]
        if (code, name) in seen:
            continue
        seen.add((code, name))
        groups.setdefault((code, why), []).append(name)
    if not groups:
        return None
    out = []
    for (code, why), names in groups.items():
        if len(names) >= WHY_GROUP_MIN:
            # a whole cup round with one reason reads as one entry, so it
            # cannot push every other competition past the line's keep
            shown = ", ".join(names[:3]) + f" (+{len(names) - 3})"
            out.append(f"{len(names)} sides [{code}] ({why}): {shown}")
        else:
            out.extend(f"{n} [{code}] ({why})" for n in names)
    more = f"; and {len(out) - keep} more" if len(out) > keep else ""
    return "  unrated why: " + "; ".join(out[:keep]) + more


# Why a fixture is not on the Daily List, one short code, archived with it so
# each day's coverage line can say what the list was chosen from and what the
# rules kept off (7 Oct 2026, Douglas: the list must be drawn from every
# fixture of the day). None means it is on the list. Same tests, same order,
# as list_eligible always made.
WHY = {"step3": "English step 3 (replayed, below the bar)", "cup": "domestic cup (replay has not passed)",
       "new": "new competition (no replay yet)", "u21": "under-21 side or competition",
       "draw": "draw pick", "below": "below the list bar", "celtic": "Celtic's Law flag",
       "unrated": "unrated side", "rankOnly": "only the ranking makes it confident",
       "thin": "a club with no prior season on file",
       "doubt": "the bookmakers rate it under 80%", "unpriced": "no bookmaker price yet"}


def list_reason(g, floor=None):
    """`floor` reads the same rules at one bar for every league: agree.py's
    MODEL_MIN, the model's half of the list's rule since 30 Dec 2026. A cup
    keeps its own bar, which its replay set."""
    p = g["p"]
    pick = max(("h", "d", "a"), key=lambda k: p[k])
    intl = bool(E.LEAGUES[g["league"]].get("international"))
    if g["league"] in NO_LIST:
        return "step3"                   # board only until a replay passes
    cup = g["league"] in S.AF_CUPS
    if cup and (not CUP_LIST.get("pass") or cup_other(g["league"], g["home"]["name"], g["away"]["name"])):
        return "cup"                     # replay has not passed, or a women's / youth tie
    if g["league"] in NEW_BOARD_ONLY:
        return "new"
    if E.LEAGUES[g["league"]].get("u21") or g.get("u21Side"):
        return "u21"
    bar = LIST_MIN["intlRanked" if g.get("rankAdjusted") else ("intl" if intl else "league")]
    if g["league"] in S.AF_EXTRA:
        bar = LIST_MIN_AFX
    if g.get("shots"):
        bar = LIST_MIN_SHOTS
    if floor is not None:
        bar = floor
    if cup:
        bar = max(CUP_LIST["bar"], LIST_MIN["league"])
    if pick == "d":
        return "draw"
    if p[pick] < bar:
        return "below"
    if g["celtic"]:
        # A cup tie whose only flag is the cross-division one may list when
        # the replay passed those ties too, at their own bar.
        rs = g["celtic"].get("reasons") or []
        cross_only = cup and rs and all(r.startswith(CUP_CROSS) for r in rs)
        if not (cross_only and CUP_LIST.get("cross") and p[pick] >= max(CUP_LIST["crossBar"], LIST_MIN["league"])):
            return "celtic"
    if g["unrated"]:
        return "unrated"
    if g.get("rankAdjusted") and (g.get("modelConfidence") or 0) < RANK_OWN_MIN:
        return "rankOnly"
    for t in (g["home"], g["away"]):
        if t["played"] is not None and not t["last"]:
            return "thin"
    return None


# The reserve (30 Sep 2026, Douglas): the Daily List fills out to LIST_TARGET
# picks a day from games that miss the bar but are otherwise clean, shown
# below a divider and graded as their own group, by strength tag. The floor
# is Firm (62%, the tier ladder). A ranked international must be Firm on the
# model's own number too, so the ranking alone never promotes a coin flip.
RESERVE_MIN = 0.62


def list_reserve(g):
    if g["list"] or g["league"] in S.AF_CUPS or g["league"] in NEW_BOARD_ONLY \
            or E.LEAGUES[g["league"]].get("u21") or g.get("u21Side"):
        return False
    p = g["p"]
    pick = max(("h", "d", "a"), key=lambda k: p[k])
    if pick == "d" or p[pick] < RESERVE_MIN or g["celtic"] or g["unrated"]:
        return False
    if g.get("rankAdjusted") and (g.get("modelConfidence") or 0) < RESERVE_MIN:
        return False
    for t in (g["home"], g["away"]):
        if t["played"] is not None and not t["last"]:
            return False
    return True


def load_json_or_none(path):
    """A bot-written file that is missing or half-written must not stop a
    build: the page has an empty state for every one of them."""
    if not os.path.exists(path):
        return None
    try:
        with open(path) as f:
            return json.load(f)
    except Exception:
        return None


# What the page needs from the records before first paint (26 Oct 2026): the
# football lede, the tier ladder, the list record in the stat strip, the
# "Recent list results" under the Daily List and which sport tabs to show.
# A few KB. Everything per fixture stays in record-data.js, loaded when a
# reader opens "How it went".
SUMMARY_KEYS = ("generated", "graded", "overall", "settled", "celtic", "tiers",
                "ladder", "list", "reserve", "reserveTiers", "bands", "range", "edge")
LIST_RECENT = 30
LIST_RECENT_KEYS = ("league", "home", "away", "pick", "actual", "confidence", "tier",
                    "k", "result", "ok", "won", "drawRead")


TIE_DAYS = 8   # as tools/card_ties.TIE_DAYS (tests/test_tie_marks.py keeps them equal)


def tie_marks(games, rows_by_league, days=TIE_DAYS):
    """27 Nov 2026: mark the legs of two-legged ties and play-off series.

    A fixture is a tie leg when its league's fixture list (played and to
    come) holds the reverse fixture 1 to `days` days away, the rule
    tools/card_ties.py uses on the archive. The model rates each leg as a
    league game and cannot see the aggregate: Cruz Azul v León on 30 Nov
    showed 67% with Cruz Azul already 4-0 up from the first leg. A second leg
    whose first leg is played carries that score and the pick's standing.
    Display only: no pick, rule, grade or Card condition reads it.

    `games` are the build's day rows (g["league"], g["date"], g["home"]["name"],
    g["away"]["name"], g["pick"]); `rows_by_league` maps a league to dicts with
    date, home, away, hg, ag. Sets g["tie"] on each tie leg; returns the count."""
    rev = {}
    for code, rows in rows_by_league.items():
        for r in rows or []:
            if r.get("date") and r.get("home") and r.get("away"):
                rev.setdefault((code, r["home"], r["away"]), {})
                # a played copy of a date wins over an unplayed one
                old = rev[(code, r["home"], r["away"])].get(r["date"])
                if old is None or (old.get("hg") is None and r.get("hg") is not None):
                    rev[(code, r["home"], r["away"])][r["date"]] = r
    n = 0
    for g in games:
        try:
            h, a, d = g["home"]["name"], g["away"]["name"], date.fromisoformat(g["date"])
        except (KeyError, TypeError, ValueError):
            continue
        best = None
        for od, r in (rev.get((g.get("league"), a, h)) or {}).items():
            try: gap = (date.fromisoformat(od) - d).days
            except ValueError: continue
            if 1 <= abs(gap) <= days and (best is None or abs(gap) < abs(best[0])):
                best = (gap, od, r)
        if not best:
            continue
        gap, od, r = best
        mark = {"leg": 1 if gap > 0 else 2, "other": od}
        if mark["leg"] == 2 and r.get("hg") is not None and r.get("ag") is not None:
            # the earlier meeting had this row's away side at home
            mark["first"] = f"{a} {r['hg']}-{r['ag']} {h}"
            pick = g.get("pick")
            if pick in ("h", "a"):
                mine, theirs = (r["ag"], r["hg"]) if pick == "h" else (r["hg"], r["ag"])
                mark["lead"] = [mine, theirs]
        g["tie"] = mark
        n += 1
    return n


# 30 Nov 2026: MLS's first round is best of three, and its sources list game 3
# "if necessary" until it is struck off. Four series ended 2-0 on 28 Nov, yet
# their game 3 stayed on the board for 3 Dec: Nashville v FC Cincinnati and
# Vancouver Whitecaps v Real Salt Lake at 68%, in the reserve and reachable by
# the Card (the price log's "football Card unpriced" named both; API-Football
# lists neither, as neither will be played).
SERIES_DAYS = 14   # game 1 to game 3 in MLS's 2026 first round: 9 to 12 days


def decided_series(fixtures, season_so_far, start, days=SERIES_DAYS):
    """Drop an unplayed game 3 of a best-of-three series one side has already
    won 2-0. A row from `start` on is dropped only when its pair met exactly
    twice in the `days` before it, the first meeting at this row's home ground
    and the second at the other's (the best-of-three order), both won, and by
    the same club. A drawn meeting (a penalty shoot-out the score cannot read),
    a series at 1-1, a game 2 still to play, a two-legged tie (two meetings,
    never a third) and cups are left alone. Mutates `fixtures`; returns
    [(code, date, home, away, series winner)] for the build log."""
    out = []
    for c, rows in fixtures.items():
        m = E.LEAGUES.get(c, {})
        if m.get("cup") or m.get("international"):
            continue
        played = {}
        for x in list(rows) + list((season_so_far or {}).get(c) or []):
            if x.get("hg") is not None and x.get("ag") is not None and x.get("date"):
                played[(x["date"], x["home"], x["away"])] = x
        by_pair = defaultdict(list)
        for x in played.values():
            by_pair[frozenset((x["home"], x["away"]))].append(x)
        keep = []
        for x in rows:
            drop = None
            if x.get("hg") is None and x.get("date", "") >= start.isoformat():
                try:
                    d = date.fromisoformat(x["date"])
                    met = sorted((y for y in by_pair.get(frozenset((x["home"], x["away"])), [])
                                  if 1 <= (d - date.fromisoformat(y["date"])).days <= days),
                                 key=lambda y: y["date"])
                except ValueError:
                    met = []
                if (len(met) == 2 and met[0]["home"] == x["home"] and met[1]["home"] == x["away"]
                        and all(y["hg"] != y["ag"] for y in met)):
                    wins = {y["home"] if y["hg"] > y["ag"] else y["away"] for y in met}
                    if len(wins) == 1:
                        drop = wins.pop()
            if drop:
                out.append((c, x["date"], x["home"], x["away"], drop))
            else:
                keep.append(x)
        rows[:] = keep
    return out


SERIES_OVER = "series-over.json"   # in current/, read by daylist.pinned
SERIES_KEEP_DAYS = 60


def keep_series_over(dropped, cur_dir, today_):
    """Merge this build's dropped game 3s into current/series-over.json, so
    the Daily List's archive reader (daylist.pinned) does not pin a copy the
    build wrote before the series ended. Keys as daylist.football_item's:
    "f|league|date|home|away" -> the series winner. Entries older than
    SERIES_KEEP_DAYS are let go. Returns the merged map."""
    path = os.path.join(cur_dir, SERIES_OVER)
    try:
        old = json.load(open(path))
    except (OSError, ValueError):
        old = {}
    cut = (today_ - timedelta(days=SERIES_KEEP_DAYS)).isoformat()
    out = {k: v for k, v in old.items() if (k.split("|") + [""] * 3)[2] >= cut}
    for c, d, h, a, w in dropped:
        out[f"f|{c}|{d}|{h}|{a}"] = w
    if out != old:
        with open(path, "w") as f:
            json.dump(out, f, indent=1, sort_keys=True, ensure_ascii=False)
    return out


def edge_tested(path=None):
    """{season label: edgeAccas} from card-legs-history.json, or {}: what the
    Bets tab's Edge section quotes for singles, doubles and whole-day
    accumulators of the flag's legs (10 Nov 2026)."""
    path = path or os.path.join(os.path.dirname(os.path.abspath(__file__)), "card-legs-history.json")
    try:
        h = json.load(open(path))
    except (OSError, ValueError):
        return {}
    out = {}
    for split, res in (h.get("seasons") or {}).items():
        ea = res.get("edgeAccas")
        if ea: out[res.get("season") or split] = {k: {x: v.get(x) for x in ("n", "won", "landed", "expected", "avgOdds", "roi", "roiBest")} for k, v in ea.items()}
    return out


# The caution mark on fixture rows (21 Nov 2026, Douglas: "Any fixture that is
# from a league that has proven unpredictable ... a little caution emoji").
# A league qualifies on its own graded record: CAUTION_MIN_N picks or more
# whose top pick landed CAUTION_Z standard errors or more under the model's
# number. Douglas chose 1.5 over the site's usual 2 (the sport-off rule),
# knowing some marks will be noise: across 123 leagues with 50+ picks the
# spread is about what chance alone makes. Recomputed every build from
# record.json's byLeague, so a league earns the mark and loses it on its record.
# Display only: nothing ranks, prices or grades differently.
CAUTION_MIN_N = 50
CAUTION_Z = -1.5


def unpredictable_leagues(by_league, min_n=CAUTION_MIN_N, z_max=CAUTION_Z):
    """{league code: {"n", "won", "quoted", "z"}} for leagues whose graded
    picks landed z_max standard errors or more under the model's number."""
    out = {}
    for code, v in (by_league or {}).items():
        n, q, won = v.get("n") or 0, v.get("quoted"), v.get("won")
        if n < min_n or q is None or won is None or not 0 < q < 1:
            continue
        z = (won - q * n) / (n * q * (1 - q)) ** 0.5
        if z <= z_max:
            out[code] = {"n": n, "won": won, "quoted": round(q, 4), "z": round(z, 2)}
    return out


def list_recent_all(record, sports=None, tennis=None, n=LIST_RECENT, off=None):
    """The Daily List's last results across every sport, newest first (24 Nov
    2026, Douglas: "Why is this just football games shown?": Recent list
    results read football's record alone). One compact row a graded list pick:
    d (UK day), s (sport), pick, opp, c (confidence), w (won), sc (the score
    from the pick's side; tennis its sets). Voids are left out, and since 30 Dec
    2026 the picks the page left off (`off`, daylist.was_left_off)."""
    import re
    rows = []
    for day in (record or {}).get("listDays") or []:
        for g in day.get("games") or []:
            h = g.get("pick") == "h"
            res = g.get("result") or [None, None]
            won = g.get("won") if g.get("won") is not None else bool(g.get("ok") and not g.get("drawRead"))
            rows.append((day.get("date"), g.get("kickoff") or "", {
                "d": day.get("date"), "s": "football", "pick": g["home"] if h else g["away"],
                "opp": g["away"] if h else g["home"], "c": g.get("confidence"), "w": bool(won),
                "sc": f"{res[0 if h else 1]}–{res[1 if h else 0]}" if None not in res else ""}))
    for day in (sports or {}).get("days") or []:
        for g in day.get("games") or []:
            if not g.get("list") or g.get("void") or g.get("ok") is None or (off and off(g)):
                continue
            h = g.get("pick") == g.get("home")
            sc = g.get("score") or []
            rows.append((day.get("date"), g.get("when") or "", {
                "d": day.get("date"), "s": g.get("sport"), "pick": g.get("pick"),
                "opp": g.get("away") if h else g.get("home"), "c": g.get("confidence"), "w": bool(g.get("ok")),
                "sc": f"{sc[0 if h else 1]}–{sc[1 if h else 0]}" if len(sc) == 2 else ""}))
    for day in (tennis or {}).get("days") or []:
        for g in day.get("games") or []:
            if not g.get("list") or g.get("void") or g.get("ok") is None:
                continue
            a = g.get("pick") == g.get("playerA")
            sets = re.findall(r"\b(\d+)-(\d+)", g.get("note") or "")
            # the note gives the winner's games first; turn them to the pick's side
            sets = [f"{x}-{y}" if g.get("ok") else f"{y}-{x}" for x, y in sets]
            rows.append((day.get("date"), g.get("start") or "", {
                "d": day.get("date"), "s": "tennis", "pick": g.get("pick"),
                "opp": g.get("playerB") if a else g.get("playerA"), "c": g.get("confidence"),
                "w": bool(g.get("ok")), "sc": " ".join(sets)}))
    rows.sort(key=lambda r: (r[0] or "", r[1][:16]), reverse=True)
    return [r[2] for r in rows[:n]]


def left_off_page(here):
    """daylist.was_left_off on this build's ledger; None without one."""
    try:
        import daylist
        prices = daylist.ledger_prices(here)
        return (lambda g: daylist.was_left_off(g, prices)) if prices else None
    except Exception as e:
        print(f"::warning::recent list results: left-off picks not read ({e})", file=sys.stderr)
        return None


def record_summary(record, sports=None, tennis=None, off=None):
    """The inlined slice of record.json (plus the list records of the sports
    and tennis files) that index.html reads on first paint."""
    if not record and not sports and not tennis:
        return None
    out = {}
    if record:
        for k in SUMMARY_KEYS:
            if k in record:
                out[k] = record[k]
        recent = []
        for day in record.get("listDays") or []:
            for g in day.get("games") or []:
                row = {k: g[k] for k in LIST_RECENT_KEYS if k in g}
                row["d"] = day.get("date")
                recent.append(row)
                if len(recent) >= LIST_RECENT:
                    break
            if len(recent) >= LIST_RECENT:
                break
        out["listRecent"] = recent
        out["caution"] = unpredictable_leagues(record.get("byLeague"))
    rows = list_recent_all(record, sports, tennis, off=off)
    if rows:
        out["listRecentAll"] = rows
    if sports:
        # the reserve's record beside the list's: each tier's heading quotes its own (24 Dec 2026)
        out["sports"] = {"list": sports.get("list"), **({"reserve": sports["reserve"]} if sports.get("reserve") else {}),
                         "bySport": {k: ({"n": v.get("n"), "correct": v.get("correct")} if isinstance(v, dict) else v)
                                     for k, v in (sports.get("bySport") or {}).items()}}
    if tennis:
        out["tennis"] = {"list": tennis.get("list"), **({"reserve": tennis["reserve"]} if tennis.get("reserve") else {})}
    return out


def archive_predictions(path, flat, now=None):
    """Merge this build's predictions into the day's archive file.

    A build later in the day (any push to main deploys) used to rewrite the
    file outright: a game already under way was re-priced and archived, and a
    game finished since the morning vanished from today's file, so score.py
    fell back to yesterday's price. Now, with `start` the known kick-off or,
    when there is none, the earliest instant the fixture's date exists
    anywhere (sources.earliest_start):

      - once `start` has passed, a fixture keeps whatever price was archived
        before it, and no new entry is accepted (a first price for a past or
        possibly-started fixture is refused). If a known kick-off moved, the
        archived kick-off is corrected so score.py judges the kept price
        against the real start;
      - before `start`, this build's price replaces the earlier one.

    Times are timezone-aware UTC (sources.parse_utc); a kick-off with no zone
    counts as unknown. Every new entry carries "published" (UTC). Existing
    entries, legacy ones included, are never rewritten except for that
    kick-off correction.
    """
    from datetime import datetime, timezone
    now = now or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    now_dt = S.parse_utc(now)
    key = lambda g: (g["league"], g["date"], g["home"], g["away"])
    try:
        with open(path) as f:
            old = {key(g): g for g in json.load(f)}
    except Exception:
        old = {}
    out = dict(old)
    for g in flat:
        k, prev = key(g), old.get(key(g))
        ko = S.parse_utc(g.get("kickoff"))
        start = ko or S.earliest_start(g["date"])
        if start <= now_dt:
            if ko and prev and prev.get("kickoff") != g.get("kickoff"):
                out[k] = {**prev, "kickoff": g.get("kickoff")}   # price kept, start corrected
            continue
        out[k] = {**g, "published": now}
    with open(path, "w") as f:
        json.dump(list(out.values()), f, separators=(",", ":"))
    return out


def drop_current_from_prior(code, ms, newer_ms, current_rows):
    """(prior, newer prior, warning or None). Removes from the prior any match
    that is also in this season's results, and reports a prior that still
    runs past this season's first match."""
    played = [r for r in current_rows if r.get("hg") is not None]
    if not played:
        return ms, newer_ms, None
    keys = {(r["date"], r["home"], r["away"]) for r in played}
    first = min(r["date"] for r in played)
    kept = [m for m in ms if (m[0], m[1], m[2]) not in keys]
    kept_newer = [m for m in (newer_ms or []) if (m[0], m[1], m[2]) not in keys]
    dropped = (len(ms) - len(kept)) + (len(newer_ms or []) - len(kept_newer))
    late = sum(1 for m in kept + kept_newer if m[0] >= first)
    if not dropped and not late:
        return ms, newer_ms, None
    msg = f"{code}: prior season overlaps this one (starts {first})"
    if dropped:
        msg += f"; {dropped} match(es) in both dropped from the prior"
    if late:
        msg += f"; {late} other prior match(es) dated on or after it kept, check the source"
    return kept, kept_newer, msg


def prev_of(code):
    return E.LEAGUES[code].get("prev", PREV)


def pick_prior(code, seasons, log=None):
    """The prior season a competition is rated from, and how complete it is.

    Newest first, but only if it is actually a finished season. A partial file
    used to win simply for being non-empty: Norway 2025 has 44 of 240 matches
    and was chosen over a complete 2024, so every Norwegian club was rated off
    four spring fixtures. If nothing clears the bar, the most complete season
    is used and the shortfall is returned so the fixture can say so.

    Returns (season, matches, share, expected, newer_matches). newer_matches
    is the partial, more recent season's rows kept SEPARATE from matches (the
    complete older season) rather than pooled into it — see engine.blend_prior_seasons
    for why: pooling them let a match from fourteen months ago outweigh recent
    form just by there being more of them.

    Returns (None, [], 0.0, 0, []) if nothing usable is on file.
    """
    pv = prev_of(code)
    cands = []
    for i, s in enumerate(pv):
        rows = seasons.get(s) or []
        if not rows:
            continue
        older = seasons.get(pv[i + 1]) if i + 1 < len(pv) else None
        share, expected = S.completeness(rows, older, E.LEAGUES[code].get("games"))
        cands.append((s, rows, share, expected))
        if share >= S.PRIOR_MIN_SHARE:
            if cands[:-1]:
                # A newer season exists but stops short. Keep its matches
                # rather than throwing them away: a club promoted into it has
                # no other top-flight record, and dropping it would turn a
                # thin rating into no rating at all. Kept separate so it can
                # be weighted by recency instead of pooled flat.
                ns, nrows, nshare, nexp = cands[0]
                if log is not None:
                    log.append(f"{code}: {ns} incomplete ({len(nrows)} of ~{nexp}), "
                               f"rated from {s} weighted with those {len(nrows)}")
                return f"{s}+{ns}", rows, share, expected, nrows
            return s, rows, share, expected, []
    if not cands:
        return None, [], 0.0, 0, []
    best = max(cands, key=lambda c: c[2])
    if log is not None:
        log.append(f"{code}: no complete prior, using {best[0]} "
                   f"({len(best[1])} of ~{best[3]} matches)")
    return best + ([],)


def season_label(season, share=1.0):
    """How the prior season reads on a team sheet. "2025-26" -> "2025/26";
    a complete season blended with a partial newer one -> "2024/25 + 2025/26
    so far" (not "Since 2024/25" — that read as one continuous span rather
    than two seasons weighted toward the more recent); a season that is the
    best available but still partial gets "(part)"."""
    if not season:
        return None
    first = season.split("+")[0].replace("-", "/")
    if "+" in season:
        second = season.split("+")[1].replace("-", "/")
        return f"{first} + {second} so far"
    return first if share >= S.PRIOR_MIN_SHARE else f"{first} (part)"


def team_pool(history, fixtures):
    """Work out which competition each team played in last season, so promoted
    and relegated sides can have their ratings carried across divisions.

    Takes whichever prior season actually resolved, not just the most recent
    one. The ratings below already fall back to the older season when the
    newer one is missing, and this did not, so twenty-five competitions ended
    up with ratings computed and no club findable in them: Mexico, Ukraine,
    Czechia, Azerbaijan and the rest all rated every fixture as unrated.
    """
    last_league = {}
    for code, seasons in history.items():
        _, ms, _, _, newer_ms = pick_prior(code, seasons)
        all_ms = ms + newer_ms
        for t in {m[1] for m in all_ms} | {m[2] for m in all_ms}:
            last_league[t] = code
    return last_league


def current_league_of(team, tables, ok):
    """The league whose current-season table holds `team` under that exact
    name with a game played, among the leagues `ok` admits (cups never),
    strongest first (11 Dec 2026). domestic_of read a cup side's division from
    the prior seasons alone, so a club whose league has no prior season on
    file (every women's league: openfootball carries none) came out unrated
    in every cup tie although its league games are rated from this season:
    the 11 Dec builds dropped 22 Women's League Cup and 18 Women's Champions
    League sides (Arsenal, Barcelona). Exact name only: a wrong
    match is worse than a missed one (rule 6)."""
    cands = [c for c, tbl in tables.items()
             if c in E.LEAGUES and not E.LEAGUES[c].get("cup") and ok(c)
             and (tbl.get(team) or {}).get("P")]
    return max(cands, key=lambda c: (E.LEAGUES[c]["strength"], c)) if cands else None


def current_club_of(team, tables, ok):
    """A cup side's division this season and its name in that table, or
    (None, None) (14 Dec 2026). current_league_of first (exact name); then the
    club matcher's own conservative match (S.match_team: one candidate, never
    a bare city, never a youth side for a senior one) over the names in the
    eligible current tables. The API-Football wider leagues stay exact-only,
    as in the prior-season pool. Built for clubs no prior season names under
    a reachable spelling: ESPN's "Maritimo" in the Taça (openfootball's
    "CS Marítimo", promoted to the Primeira Liga this season), and NEC
    Nijmegen, FC Lugano and Universitatea Craiova, unrated in every cup and
    Conference League build since 10 Dec though their leagues are on file."""
    cur = current_league_of(team, tables, ok)
    if cur:
        return cur, team
    where = {}
    for c, tbl in tables.items():
        if c not in E.LEAGUES or E.LEAGUES[c].get("cup") or c in S.AF_EXTRA or not ok(c):
            continue
        for n, row in tbl.items():
            if (row or {}).get("P"):
                where.setdefault(n, set()).add(c)
    alt = S.match_team(team, set(where)) if where else None
    if not alt:
        return None, None
    return max(where[alt], key=lambda c: (E.LEAGUES[c]["strength"], c)), alt


def cup_division(team, prior_name, src, tables, ok):
    """The division a cup side plays in this season (22 Dec 2026, Douglas on
    Barnet v Leicester City). `src` is the division its prior season names.
    A club promoted or relegated in the summer is not in that division's
    table any more, so it was priced and shown on last season alone:
    Leicester, 1.13 points a game in the Championship, with its League One
    season unseen. Returns `src` unless this season's table for `src` has
    started without the club and exactly one other division of the same
    country, in this season's tables, holds it: by exact name, else by the
    matcher's conservative match (current_club_of). Anything unclear stays
    on `src` (rule 6: a wrong match is worse than a missed one)."""
    home = tables.get(src) or {}
    names = [n for n in (team, prior_name) if n]
    if not any((row or {}).get("P") for row in home.values()):
        return src                                 # the new season has not started there
    if any(n in home or S.match_team(n, set(home)) for n in names):
        return src
    land = E.canon_country(E.LEAGUES[src]["country"])
    near = lambda c: (c != src and ok(c) and not E.LEAGUES[c].get("u21")
                      and E.canon_country(E.LEAGUES[c]["country"]) == land)
    exact = {c for c, tbl in tables.items() if c in E.LEAGUES and not E.LEAGUES[c].get("cup") and near(c)
             and any((tbl.get(n) or {}).get("P") for n in names)}
    if exact:
        return exact.pop() if len(exact) == 1 else src
    for n in names:
        cur, _ = current_club_of(n, tables, near)
        if cur:
            return cur
    return src


def cur_matched_line(found, keep=UNRATED_WHY_KEEP):
    """14 Dec 2026: the cup sides current_club_of found under another
    spelling in their division's table, so each join can be checked by eye
    on the first CI build (rule 6: a wrong match is worse than a miss)."""
    parts = [f"{team} as {alt} [{code}, {cup}]"
             for (team, alt, code), cup in sorted(found.items(), key=lambda kv: (kv[1] or "", kv[0]))]
    more = f"; and {len(parts) - keep} more" if len(parts) > keep else ""
    return "  cup sides by their current table: " + "; ".join(parts[:keep]) + more


def team_leagues(history):
    """Every league each name appears in (team_pool keeps only one)."""
    out = defaultdict(set)
    for code, seasons in history.items():
        _, ms, _, _, newer_ms = pick_prior(code, seasons)
        for m in ms + newer_ms:
            out[m[1]].add(code)
            out[m[2]].add(code)
    return out


# ---------------------------------------------------------------------------
# Domestic cups on the Daily List (8 Oct 2026, Douglas: build and test the
# replay so cups that pass can join). cup_replay, inside main, prices every
# played cup tie in the API-Football day files already on disk (no calls) the
# way the board would have priced it on the morning of the tie: each club's
# prior season (finished before the tie, or the tie is skipped) blended with
# its division's results before that date, converted into the shared frame by
# tie_strength. cup_gate then applies the list's own rule: the lowest bar at
# which calls landed at least CUP_MIN_HIT in every window with CUP_MIN_N or
# more calls. Redone once a day, kept in current/af-cup-replay.json. Never
# fitted on record.json; nothing is fitted at all, the model is unchanged.
# ---------------------------------------------------------------------------
CUP_REPLAY_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "current", "af-cup-replay.json")
CUP_REPLAY_VERSION = 7        # 7: the gap between divisions stretched (engine.DOMESTIC_STRETCH); 6: sides that moved rated in this season's division; 4: every priced tie kept ("rows"); 5: gate on cup-calibrated prices
CUP_REPLAY_DAYS = 330          # how far back the day files are read
CUP_BARS = (0.75, 0.80)        # the AF-extra and league bars; never lower
CUP_MIN_N, CUP_MIN_HIT = 30, 0.80
CUP_SPLIT = "-07-01"           # windows: before and after 1 July of the year
CUP_CROSS = "cup tie across divisions"
CUP_LIST = {"pass": False, "cross": False}
# Women's and youth sides: API-Football writes "Arsenal W", and a fuzzy match
# can find the men's club, so such cups and sides are neither replayed nor
# listed (the men's rating is not theirs).
import re as _re
CUP_OTHER_RE = _re.compile(r"\b(w|women'?s?|ladies|fem\w*|reina|wsl|junior\w*|junioren|aspirantes|"
                           r"u-?\d{2}|sub-?\d{2}|youth)\b", _re.I)


def cup_other(cup_code, home, away):
    return bool(CUP_OTHER_RE.search(E.LEAGUES.get(cup_code, {}).get("name", "")) or CUP_OTHER_RE.search(home)
                or CUP_OTHER_RE.search(away) or S._side_marks(home) or S._side_marks(away))


def cup_placeholder(h_src, a_src):
    """Two different divisions, at least one with only the placeholder
    strength every API-Football wider league carries: nothing on file says
    how they compare, so the tie is a cross-division one whatever the gap."""
    return h_src != a_src and (h_src in S.AF_EXTRA or a_src in S.AF_EXTRA)


def cup_windows(rows, bar, allow_cross=False):
    """{window: [hit, n]} for win picks at bar or above, clean rows only
    (allow_cross also admits rows whose only flag is the cross-division one)."""
    out = {}
    for r in rows:
        if r["pick"] == "d" or r["conf"] < bar or r["thin"]:
            continue
        flags = set(r["flags"])
        if flags and not (allow_cross and flags == {"cross"}):
            continue
        w = "H1" if r["date"][5:] < CUP_SPLIT[1:] else "H2"
        w = r["date"][:4] + w
        out.setdefault(w, [0, 0])
        out[w][0] += r["hit"]
        out[w][1] += 1
    return out


def cup_pass(win):
    """The 80% rule: every window with CUP_MIN_N calls lands CUP_MIN_HIT, and
    at least one window has that many; a window too small to judge must not
    be clearly failing (below the bar by more than one call)."""
    big = [v for v in win.values() if v[1] >= CUP_MIN_N]
    if not big or any(h / n < CUP_MIN_HIT for h, n in big):
        return False
    return all(h + 1 >= CUP_MIN_HIT * n for h, n in win.values())


def cup_gate(rows):
    """The list decision from replayed rows; pure, so it is tested alone."""
    doc = {"bars": {}}
    for allow in (False, True):
        key = "cross" if allow else "clean"
        for bar in CUP_BARS:
            win = cup_windows(rows, bar, allow)
            doc["bars"].setdefault(key, {})[str(bar)] = {w: {"hit": round(h / n, 4), "n": n}
                                                        for w, (h, n) in sorted(win.items())}
            if cup_pass(win) and key not in doc:
                doc[key] = bar
    doc["pass"] = "clean" in doc
    doc["bar"] = doc.get("clean")
    doc["crossPass"] = "cross" in doc and doc["pass"]
    doc["crossBar"] = doc.get("cross") if doc["crossPass"] else None
    doc.pop("clean", None); doc.pop("cross", None)
    return doc


def cup_bands(rows):
    """Cumulative bands for clean win picks: quoted against landed."""
    out = []
    for lo in (0.55, 0.6, 0.65, 0.7, 0.75, 0.8, 0.85):
        sel = [r for r in rows if r["pick"] != "d" and not r["flags"] and not r["thin"] and r["conf"] >= lo]
        if sel:
            out.append({"from": lo, "hit": round(sum(r["hit"] for r in sel) / len(sel), 4), "n": len(sel),
                        "quoted": round(sum(r["conf"] for r in sel) / len(sel), 4)})
    return out


def apply_cup_gate(doc):
    CUP_LIST.update({"pass": bool(doc.get("pass")), "bar": doc.get("bar"),
                     "cross": bool(doc.get("crossPass")), "crossBar": doc.get("crossBar")})


def u21_cup_ok(src, comp):
    """A U21 side's Premier League 2 rating may price a tie against a senior
    club only once fit_u21 has set, and passed, PL2's strength."""
    m = E.LEAGUES.get(src) or {}
    if not m.get("u21") or not comp or E.LEAGUES.get(comp, {}).get("u21"):
        return True
    return bool(m.get("u21Fitted"))


U21_FIT_MAX_AGE = 7 * 86400
U21_GRID = [round(0.20 + 0.01 * i, 2) for i in range(61)]     # 0.20 .. 0.80
U21_MIN_TIES = 30
U21_MIN_GAIN = 0.005      # log loss the fit must beat the outcome-share baseline by


def u21_ties(rows, u21_codes, prior_ratings, league_mu, domestic_of, cup="efl.trophy"):
    """Played EFL Trophy ties of one U21 side against one senior club, each
    side with a prior rating: (u21 at home, u21 rating, mu u21, senior
    rating, senior strength, mu senior, outcome h/d/a)."""
    pool = {}
    for c in u21_codes:
        for t in prior_ratings.get(c, {}):
            pool[t] = c
    out = []
    for r in rows:
        if r.get("hg") is None:
            continue
        yh, ya = bool(S._side_marks(r["home"])), bool(S._side_marks(r["away"]))
        if yh == ya:
            continue
        young, old = (r["home"], r["away"]) if yh else (r["away"], r["home"])
        yname = young if young in pool else S.match_team(young, set(pool))
        if not yname:
            continue
        src, pname = domestic_of(old, cup)
        if not src or E.LEAGUES[src].get("u21") or pname not in prior_ratings.get(src, {}):
            continue
        yc = pool[yname]
        res = "h" if r["hg"] > r["ag"] else ("a" if r["hg"] < r["ag"] else "d")
        out.append((yh, prior_ratings[yc][yname], league_mu.get(yc, 1.35),
                    prior_ratings[src][pname], E.LEAGUES[src]["strength"], league_mu.get(src, 1.35), res))
    return out


def u21_log_loss(ties, s_u21, tier=3):
    ll = 0.0
    for yh, ry, my, ro, so, mo, res in ties:
        mu = (my + mo) / 2
        if yh:
            p = E.cup_match(ry, s_u21, ro, so, mu, tier=tier)
        else:
            p = E.cup_match(ro, so, ry, s_u21, mu, tier=tier)
        q = {"h": p["home"], "d": p["draw"], "a": p["away"]}[res]
        ll -= math.log(max(q, 1e-9))
    return ll / len(ties)


def u21_baseline(ties):
    n = len(ties)
    share = {k: sum(1 for t in ties if t[-1] == k) / n for k in "hda"}
    return -sum(math.log(max(share[t[-1]], 1e-9)) for t in ties) / n


def fit_u21(doc, prior_ratings, league_mu, domestic_of, path=None, now=None):
    """Set Premier League 2's strength against the senior game.

    One number, chosen on last season's EFL Trophy ties between a U21 side and
    a League One or Two club, each side rated as the build rates it now (the
    prior season, so the ratings have seen the season the ties were played in;
    one parameter, so the leak is small, and said so in the file). It must beat
    the outcome-share baseline on the same ties by U21_MIN_GAIN, on at least
    U21_MIN_TIES ties, or U21 sides stay unpriced against senior clubs. Kept in
    current/u21-fit.json and redone weekly. Never fitted on record.json."""
    path = path or E.U21_FIT_FILE
    codes = [c for c in S.AF_U21 if c in prior_ratings]
    now = now or time.time()
    fit = E.u21_fit()
    stale = not fit or now - fit.get("fitted", 0) > U21_FIT_MAX_AGE
    trophy = (doc or {}).get("trophy") or {}
    if stale and codes and trophy.get("id"):
        cur = max(int(E.LEAGUES[c]["season"].split("-")[0]) for c in codes)
        year = cur - 1
        rows = S.af_rows_from(S.af_season_by_id(trophy["id"], year))
        if not rows:                   # no data this run (no key, allowance spent): try next build
            print("  U21 fit: no EFL Trophy data this run; U21 sides stay unpriced", file=sys.stderr)
            rows = None
    if stale and codes and trophy.get("id") and rows:
        ties = u21_ties(rows, codes, prior_ratings, league_mu, domestic_of)
        fit = {"note": "Premier League 2 strength for U21 v senior ties, fitted by build.fit_u21 on the "
                       "EFL Trophy season below. Ratings are the build's prior season, so they include "
                       "that season: one parameter, small leak.",
               "season": year, "ties": len(ties), "fitted": int(now)}
        if len(ties) >= U21_MIN_TIES:
            scores = [(u21_log_loss(ties, g), g) for g in U21_GRID]
            best_ll, best = min(scores)
            base = u21_baseline(ties)
            fit.update(strength=best, logLoss=round(best_ll, 4), baseline=round(base, 4),
                       edge=bool(best in (U21_GRID[0], U21_GRID[-1])),
                       **{"pass": best_ll <= base - U21_MIN_GAIN and best not in (U21_GRID[0], U21_GRID[-1])})
        else:
            fit["pass"] = False
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            json.dump(fit, f, indent=1)
        print(f"  U21 fit: {fit['ties']} EFL Trophy ties ({year}); "
              + (f"strength {fit.get('strength')}, log loss {fit.get('logLoss')} v baseline {fit.get('baseline')}, "
                 f"{'PASS' if fit['pass'] else 'fail'}" if "strength" in fit else "too few to fit"),
              file=sys.stderr)
    if fit.get("pass") and fit.get("strength"):
        for c in S.AF_U21:
            E.LEAGUES[c]["strength"] = fit["strength"]
            E.LEAGUES[c]["u21Fitted"] = True
    return fit


def dedupe_cups(fixtures):
    """Drop an API-Football cup tie that a native feed already carries.

    The native cups (FA Cup, Copa del Rey, the ESPN-fed ones) keep their own
    source; API-Football also lists them, under its own spellings. A tie is
    the same tie when a native cup of the same country has a row on the same
    date whose home and away both match (match_team, both ends, as
    score.live_results does). Without this a fixture would be priced twice.
    Returns the number dropped."""
    native = defaultdict(list)
    for c, rows in fixtures.items():
        m = E.LEAGUES[c]
        if m.get("cup") and not m.get("afCup"):
            native[E.canon_country(m["country"])].extend(rows)
    dropped = 0
    for c in [c for c in fixtures if c in S.AF_CUPS]:
        rows = native.get(E.LEAGUES[c]["country"])
        if not rows:
            continue
        by_date = defaultdict(list)
        for r in rows:
            by_date[r["date"]].append(r)
        keep = []
        for r in fixtures[c]:
            same = by_date.get(r["date"], [])
            hp, ap = {x["home"] for x in same}, {x["away"] for x in same}
            h = S.match_team(r["home"], hp) if hp else None
            a = S.match_team(r["away"], ap) if ap else None
            if h and a and any(x["home"] == h and x["away"] == a for x in same):
                dropped += 1
                continue
            keep.append(r)
        fixtures[c] = keep
    if dropped:
        print(f"  {dropped} API-Football cup tie(s) dropped: already on a native feed", file=sys.stderr)
    return dropped


def repeat_pairs(fixtures, max_gap=4):
    """Same ordered pair listed twice in one league on different dates within
    max_gap days (19 Dec 2026: six in API-Football leagues, Cameroon, Voorwaarts
    v Leo Victor). Log only: which date is right cannot be told from the feed,
    so nothing is dropped (rule 6). Returns [(code, home, away, [dates])]."""
    out = []
    for c, rows in fixtures.items():
        seen = defaultdict(set)
        for r in rows:
            seen[(r["home"], r["away"])].add(r["date"])
        for (h, a), ds in seen.items():
            if len(ds) > 1:
                ds = sorted(ds)
                if (date.fromisoformat(ds[-1]) - date.fromisoformat(ds[0])).days <= max_gap:
                    out.append((c, h, a, ds))
    return out


LAG_WINDOW = 21     # days an ESPN result may sit from its scheduled date and still fill it
AHEAD_DAYS = 3      # days into the build window a played match's nominal round date may sit (22 Nov 2026)


def lagging_codes(fixtures, start, gaps):
    """Leagues whose primary source holds unplayed fixtures dated before the
    build window (13 Nov 2026). openfootball's 2026-27 files stopped scoring
    matches after 20 Sep 2026 for every core league, so from October the
    current-season tables behind the Premier League, LaLiga, the Bundesliga
    and twelve more were seven weeks old while the board looked normal.
    Returns {code: day after the last scored fixture (None if none)}."""
    out = {}
    for c, rows in fixtures.items():
        m = E.LEAGUES.get(c, {})
        if (c in gaps or m.get("cup") or m.get("international") or c in S.AF or c in S.FDX
                or not S.ESPN_SLUGS.get(c)):
            continue
        if not any(r["hg"] is None and r["date"] < start.isoformat() for r in rows):
            continue
        played = [r["date"] for r in rows if r["hg"] is not None]
        out[c] = (date.fromisoformat(max(played)) + timedelta(days=1)) if played else None
    return out


def exhausted_codes(fixtures, start, gaps):
    """Leagues whose primary source holds no fixture dated on or after the
    build's first day (14 Nov 2026). openfootball's Belgian 2026-27 file dates
    rounds 1 to 7 only and lists rounds 8 to 34 as "datum TBC", which the
    parser drops (an undated match is not shown rather than shown wrong), so
    from 21 Sep the Belgian Pro League had no fixture on the board, the Daily
    List or the Card, and its results from round 8 had no fixture to fill.
    Same eligibility as lagging_codes. Returns a sorted list of codes."""
    out = []
    for c, rows in fixtures.items():
        m = E.LEAGUES.get(c, {})
        if (c in gaps or m.get("cup") or m.get("international") or c in S.AF or c in S.FDX
                or m.get("ratingsOnly") or not S.ESPN_SLUGS.get(c)):
            continue
        if not any(r["date"] >= start.isoformat() for r in rows):
            out.append(c)
    return sorted(out)


# A league table this many results behind is one the model is blind to
# (14 Nov 2026). openfootball's Czech 2026-27 file stopped scoring after
# 20 Sep and ESPN's cze.1 slug answers nothing for the season, so every Czech
# First League fixture since October was priced on form to 20 Sep and nothing
# on the page said so (one at 86% on 8 Nov). A postponed match leaves one or
# two such rows a league; a source that has stopped leaves dozens.
STALE_MIN = 5       # unplayed fixtures dated before the window
STALE_GRACE = 3     # days: a weekend's results still on their way do not count


def stale_leagues(fixtures, start, min_n=STALE_MIN, grace=STALE_GRACE):
    """Leagues whose table is missing results after the lagging fill
    (14 Nov 2026): `min_n` or more unplayed fixtures dated more than `grace`
    days before the build's first day. Cups and internationals have no table
    to fall behind. Run after fill_lagging, so a league ESPN scored is clear.
    Returns ({code: (missing, first missing date)}, {code: (n, first)}): the
    first for openfootball leagues, which are flagged; the second for
    API-Football and football-data leagues, reported only until their counts
    have been read on a CI build."""
    cut = (start - timedelta(days=grace)).isoformat()
    flag, watch = {}, {}
    for c, rows in fixtures.items():
        m = E.LEAGUES.get(c, {})
        if m.get("cup") or m.get("international"):
            continue
        old = sorted(r["date"] for r in rows if r["hg"] is None and r["date"] < cut)
        if len(old) < min_n:
            continue
        (watch if (c in S.AF or c in S.FDX) else flag)[c] = (len(old), old[0])
    return flag, watch


def stale_reason(code, stale):
    """The Celtic's Law reason for a side rated from a stale table, or None."""
    if code not in stale:
        return None
    n, first = stale[code]
    m, d = E.LEAGUES[code], date.fromisoformat(first)
    return (f"the {m['name']} ({m['country']}) table is missing {n} results from "
            f"{d.day} {d.strftime('%b')} on, as its source has stopped scoring them")


def _map_names(rows, results):
    """ESPN club -> the primary source's spelling, all or nothing (Rule 6).
    Returns (mapping, bad): bad names a club that matches nothing or two ESPN
    clubs that match one."""
    pool = {r["home"] for r in rows} | {r["away"] for r in rows}
    names = sorted({x[k] for x in results for k in ("home", "away")})
    mapping = {n: S.match_team(n, pool) for n in names}
    bad = [n for n, v in mapping.items() if v is None]
    seen = defaultdict(list)
    for n, v in mapping.items():
        if v is not None:
            seen[v].append(n)
    bad += [f"{'/'.join(v)} -> {k}" for k, v in seen.items() if len(v) > 1]
    return mapping, sorted(bad)


def fill_window(rows, espn, window=LAG_WINDOW):
    """Add ESPN's fixtures in the build window to an exhausted league's rows,
    under the primary source's spelling (14 Nov 2026, see exhausted_codes).
    A fixture is added only when the primary source has no row for the same
    home and away clubs within `window` days, so a dated fixture is never
    shown twice. All or nothing on names. Returns (added, unmatched names)."""
    mapping, bad = _map_names(rows, espn)
    if bad:
        return 0, bad
    by_pair = defaultdict(list)
    for r in rows:
        by_pair[(r["home"], r["away"])].append(date.fromisoformat(r["date"]))
    added = 0
    for x in sorted(espn, key=lambda x: (x["date"], x.get("time") or "")):
        pair = (mapping[x["home"]], mapping[x["away"]])
        d = date.fromisoformat(x["date"])
        if any(abs((y - d).days) <= window for y in by_pair[pair]):
            continue
        row = dict(x, home=pair[0], away=pair[1], filledFrom="espn")
        rows.append(row)
        by_pair[pair].append(d)
        added += 1
    return added, []


def fill_lagging(rows, results, before, window=LAG_WINDOW, append=False, source="espn",
                 forward=False, late=False):
    """Score the primary source's unplayed fixtures from ESPN results.

    rows: one league's fixture rows (openfootball spelling), filled in place.
    results: ESPN result rows ({date, home, away, hg, ag}) for the same league.
    A result fills only the unplayed fixture of the same home and away clubs
    dated before the build window and within `window` days (or, since 22 Nov
    2026, dated up to AHEAD_DAYS into the window, a round's nominal date, and
    then re-dated to the day it was played), and never a pair already scored
    nearby (the primary source wins). All or nothing on names
    (Rule 6): one ESPN club that does not match, or two that match the same
    club, fills nothing for the league, and the names come back for the log.
    append=True (an exhausted league, 14 Nov 2026): a result for a pair the
    primary source does not list at all (an undated round) is added as a row
    of its own instead of being dropped; a pair the source lists anywhere is
    never added, so a dated fixture cannot be counted twice.
    source: what the filled rows are marked as coming from (`filledFrom`;
    "apifootball" for the AF_LAG leagues, 18 Nov 2026).
    forward (3 Dec 2026): a result whose pair the source holds once, unplayed
    and dated after the result by more than `window` days, is that game
    brought forward (Real Sociedad v Real Madrid, La Liga Matchday 23, played
    2 Dec, dated 7 Feb 2027): it fills that row and re-dates it to the day
    played (`rescheduledFrom`). Not for split leagues (sources.AF_SPLIT).
    late (6 Dec 2026): the mirror of `forward`, a postponed game played more
    than `window` days after the date the source still holds it under (Braga
    v Gil Vicente, dated 16 Aug, played 19 Oct; Chapecoense v Vasco da Gama,
    dated 29 Jul, played 14 Nov): when the source holds the pair once,
    unplayed and dated before the result, the result fills that row and
    re-dates it (`rescheduledFrom`, `playedLate`). Only a result dated on
    or before the file's last fixture: a league that splits (Scotland,
    Greece, Czechia, Austria, Belgium) repeats pairs after the split, and
    those meetings are not in the file
    (claude/postponed-played-late-2026-12-06.md).
    Returns (filled, unmatched names, results with no fixture to fill)."""
    mapping, bad = _map_names(rows, results)
    if bad:
        return 0, bad, 0
    by_pair = defaultdict(list)
    for r in rows:
        by_pair[(r["home"], r["away"])].append(r)
    cut = before.isoformat()
    season_end = max((r["date"] for r in rows), default="")
    filled = unplaced = 0
    for x in sorted(results, key=lambda x: x["date"]):
        if x.get("hg") is None or x["date"] >= cut:
            continue
        d = date.fromisoformat(x["date"])
        near = [(abs((date.fromisoformat(r["date"]) - d).days), r)
                for r in by_pair.get((mapping[x["home"]], mapping[x["away"]]), [])]
        near = [(gap, r) for gap, r in near if gap <= window]
        if any(r["hg"] is not None for _, r in near):
            continue                       # the primary source already has it
        # 22 Nov 2026: a round's nominal date can sit inside the build window
        # after its match was played (La Liga's Friday 20 Nov game, Athletic
        # Club v Espanyol, dated by openfootball on Sunday 22 Nov): the row
        # stayed unplayed on the board, was asked a price (noFixture) and its
        # result missed the ratings until the round date passed. A result from
        # before the window now also fills that pair's row dated up to
        # AHEAD_DAYS into it; rows before the window are still preferred.
        open_ = sorted(((0 if r["date"] < cut else 1, gap, r["date"], r) for gap, r in near
                        if r["date"] < cut or gap <= AHEAD_DAYS),
                       key=lambda t: t[:3])
        if not open_:
            pair = (mapping[x["home"]], mapping[x["away"]])
            only = by_pair.get(pair, [])
            if (forward and len(only) == 1 and only[0]["hg"] is None
                    and only[0]["date"] > x["date"]):
                r = only[0]
                r["hg"], r["ag"] = x["hg"], x["ag"]
                r["rescheduledFrom"], r["date"] = r["date"], x["date"]
                r["filledFrom"] = source
                filled += 1
                continue
            if (late and len(only) == 1 and only[0]["hg"] is None
                    and only[0]["date"] < x["date"]
                    and x["date"] <= season_end):
                r = only[0]
                r["hg"], r["ag"] = x["hg"], x["ag"]
                r["rescheduledFrom"], r["date"] = r["date"], x["date"]
                r["playedLate"], r["filledFrom"] = True, source
                filled += 1
                continue
            if append and not only:
                row = dict(x, home=pair[0], away=pair[1], filledFrom=source)
                rows.append(row)
                by_pair[pair].append(row)
                filled += 1
                continue
            unplaced += 1
            continue
        r = open_[0][3]
        r["hg"], r["ag"] = x["hg"], x["ag"]
        if r["date"] >= cut or abs((date.fromisoformat(r["date"]) - d).days) > 1:
            r["date"] = x["date"]          # a moved match is dated when it was played
        r["filledFrom"] = source
        filled += 1
    return filled, [], unplaced


def fill_untimed(rows, af, start, window=3, retime=None, postponed_only=False, split=False):
    """Give a league's unplayed rows with no kick-off the date and time
    API-Football lists (19 Nov 2026, #417: La Liga, the Süper Lig and Brazil's
    Serie A come from openfootball dated by round with no time, a day either
    side of the real day, so the board, the Daily List and the archive carried
    the wrong day and no start).

    rows: one league's rows (primary spelling), changed in place. af: its
    API-Football rows ({date, time, home, away}, UTC). A row is changed only
    when it is unplayed, dated `start` or later, has no time, and exactly one
    API-Football fixture of the same two clubs lies within `window` days; the
    row then takes that fixture's date and time (`utc` True, `timeFrom`
    "apifootball"). All or nothing on names (Rule 6): one club that matches
    nothing, or two that match one, changes nothing. A pair listed twice in
    the window is left alone. Returns (changed, unmatched names).

    retime: the league's flag iso (sources.AF_RETIME, 19 Nov 2026) when the
    primary source's times are nominal (the Premier League's every game at
    Saturday 15:00): a timed row then also takes API-Football's date and time
    when its kick-off in UTC differs, under the same rules."""
    # 22 Nov 2026: unplayed rows up to `window` days before the start too. A
    # round dated on its nominal Saturday whose games are played on the Sunday
    # or Monday fell before the window on the Sunday's build and left the board
    # (Liverpool v Manchester United, 22 Nov): such a row moves only to a date
    # in the window, never to another day already past.
    # 22 Nov 2026 (afternoon): a postponed game kept under its first date
    # (Rayo Vallecano v Athletic Club, 10 Oct; Chapecoense v Vasco, 29 Jul)
    # stayed off the board when it was replayed, however far back that date.
    # These leagues play each ordered pair once a season, so an unplayed row
    # older than `window` days whose pair API-Football lists exactly once in
    # the window is that game rescheduled: it moves there, time or not, unless
    # the source already holds a second unplayed row of the pair.
    # postponed_only (22 Nov 2026, evening; sources.AF_RESCHEDULE, the Primeira
    # Liga): only that last step, the rescheduled game, for a league whose own
    # dates and times are real; every row inside the look-back is left alone.
    # split (22 Nov 2026, night; sources.AF_SPLIT): a league that splits after
    # its regular season (Scotland, Greece, Czechia) repeats pairs after the
    # split, which the source's file does not hold yet, so a postponed row
    # never moves past the file's last fixture date.
    # 3 Dec 2026: a game brought forward from a round dated weeks ahead (Real
    # Sociedad v Real Madrid and Barcelona v Atlético, La Liga Matchday 23,
    # played 2 Dec, dated by openfootball on 7 Feb 2027) had no listing near
    # its date and never reached the board. A row dated after the start whose
    # pair the source holds once, unplayed, and API-Football lists once in all
    # it returned, dated from the start and before the row, is that game: it
    # moves there (`rescheduledFrom`, `broughtForward`). Every league here
    # plays each ordered pair once a season; split leagues are left out, as
    # their post-split meetings are not in the file
    # (claude/brought-forward-fixtures-2026-12-03.md).
    first = start.isoformat()
    back = (start - timedelta(days=window)).isoformat()
    season_end = max((r["date"] for r in rows), default=first) if split else None
    unplayed = defaultdict(int)
    held = defaultdict(int)
    for r in rows:
        held[(r["home"], r["away"])] += 1
        if r.get("hg") is None:
            unplayed[(r["home"], r["away"])] += 1
    # 23 Nov 2026: a postponed game dated inside the look-back (Brazil's CA
    # Mineiro v Corinthians and RB Bragantino v Vasco, 21 Nov, on the 23 Nov
    # 00:10 build's unplayed warning) waited until its first date aged past
    # `back` before the rescheduled step saw it, so it sat off the board for
    # up to `window` days. Such a row now takes that step when API-Football
    # lists no game of its pair within `window` days of its date.
    def regular(r):
        return ((not postponed_only and r["date"] >= back and (retime or not r.get("time")))
                or (r["date"] < first and unplayed[(r["home"], r["away"])] == 1))

    def ahead(r):
        return not split and r["date"] > first and held[(r["home"], r["away"])] == 1

    todo = [r for r in rows if r.get("hg") is None and (regular(r) or ahead(r))]
    if not todo or not af:
        return 0, []
    mapping, bad = _map_names(rows, af)
    if bad:
        return 0, bad
    by_pair = defaultdict(list)
    for x in af:
        by_pair[(mapping[x["home"]], mapping[x["away"]])].append(x)
    changed = 0
    for r in todo:
        d = date.fromisoformat(r["date"])
        pair = by_pair.get((r["home"], r["away"]), [])
        close = [x for x in pair if abs((date.fromisoformat(x["date"]) - d).days) <= window]
        if r["date"] < back or (r["date"] < first and not close
                                and unplayed[(r["home"], r["away"])] == 1):
            # postponed: only a single listing in the window
            near = [x for x in pair if x["date"] >= first]
            if len(near) != 1 or not near[0].get("time") or len(by_pair[(r["home"], r["away"])]) != 1:
                continue
            if season_end and near[0]["date"] > season_end:
                continue      # after the regular season: the split's game, not this one
            r["date"], r["time"], r["utc"] = near[0]["date"], near[0]["time"], True
            r["timeFrom"], r["rescheduledFrom"] = "apifootball", d.isoformat()
            changed += 1
            continue
        if not close and ahead(r):
            # brought forward: the pair's one listing, in the window, before the row
            early = [x for x in pair if first <= x["date"] < r["date"]]
            if len(pair) != 1 or len(early) != 1 or not early[0].get("time"):
                continue
            r["date"], r["time"], r["utc"] = early[0]["date"], early[0]["time"], True
            r["timeFrom"], r["rescheduledFrom"] = "apifootball", d.isoformat()
            r["broughtForward"] = True
            changed += 1
            continue
        if not regular(r):
            continue      # a candidate only for the step above
        if postponed_only:
            continue      # a look-back row with a listing close by: the league's own date stands
        near = close
        if len(near) != 1 or not near[0].get("time"):
            continue
        if r["date"] < first and near[0]["date"] < first:
            continue      # before the window and still listed before it: played or postponed
        if r.get("time") and (S.kickoff_utc(r, retime)
                              == f"{near[0]['date']}T{near[0]['time'][:5]}:00Z"):
            continue      # already right
        r["date"], r["time"], r["utc"] = near[0]["date"], near[0]["time"], True
        r["timeFrom"] = "apifootball"
        changed += 1
    return changed, []


def unboarded(rows, af, start, end=None):
    """API-Football fixtures dated from `start` whose pair has no row on the
    board within a day of them, after fill_untimed (3 Dec 2026): the next game
    moved where no rule reaches is named in the build log, not found by a
    reader. A played row counts as on the board. Names that do not map say
    nothing (fill_untimed has already warned). Returns "Home v Away date
    (board D)" lines, the source's spelling, the pair's board dates if any.

    `end` (3 Dec 2026): the board's last day. API-Football is read to end + 3
    days for fill_untimed, but a league filled from ESPN holds rows only to
    end, so the 16:05 UTC build named every de.2, fr.2 and it.2 game of 10 to
    12 Dec "no row" and buried the real warnings. Listings after end are not
    on the board yet by design and are left out."""
    if not af:
        return []
    mapping, bad = _map_names(rows, af)
    if bad:
        return []
    by_pair = defaultdict(list)
    for r in rows:
        by_pair[(r["home"], r["away"])].append(r["date"])
    first = start.isoformat()
    last = end.isoformat() if end else None
    out = []
    for x in sorted(af, key=lambda x: (x["date"], x.get("time") or "")):
        if x["date"] < first or (last and x["date"] > last):
            continue
        pair = (mapping[x["home"]], mapping[x["away"]])
        d = date.fromisoformat(x["date"])
        held = by_pair.get(pair, [])
        if any(abs((date.fromisoformat(h) - d).days) <= 1 for h in held):
            continue
        out.append(f"{pair[0]} v {pair[1]} {x['date']}"
                   + (f" (board {', '.join(sorted(held))})" if held else " (no row)"))
    return out


def unboarded_after_confirm(c):
    """True when league `c`'s unboarded check waits for confirm_moves
    (3 Dec 2026): in an AF_CONFIRM league a row the TV picks moved two days is
    "no row on the board" until confirm_moves moves it, so the 11:05 UTC build
    warned on Hibernian v Rangers and Sporting v Marítimo, both moved a moment
    later. confirm_moves skips AF_UNTIMED and AF_RETIME leagues, so those keep
    the check where it was."""
    return c in S.AF_CONFIRM and c not in S.AF_UNTIMED and c not in S.AF_RETIME


def confirm_codes(fixtures, gaps):
    """The AF_CONFIRM leagues build.confirm_moves reads this build, and the
    ones it leaves out because ESPN is already their board (5 Dec 2026).

    A league openfootball has no file for (a `gap`: es.2, it.2, de.2 and fr.2
    at 5 Dec 2026) takes its window from ESPN, so its kick-offs are ESPN's
    already and confirm_moves can never move one: it needs ESPN to agree with
    API-Football against ESPN's own row. Its rows also hold only the window,
    while API-Football is read from the day before, so Friday's clubs with no
    game later in the window refused de.2 and fr.2 whole on every Saturday
    build ("club names unmatched: Dynamo Dresden; Energie Cottbus; VfL
    Osnabrück"), a false name failure under Rule 6. AF_UNTIMED and AF_RETIME
    leagues stay with fill_untimed, as before.

    Returns (checked, skipped), both sorted."""
    gaps = set(gaps)
    checked, skipped = [], []
    for c in sorted(S.AF_CONFIRM):
        if c not in fixtures or c in S.AF_UNTIMED or c in S.AF_RETIME:
            continue
        (skipped if c in gaps else checked).append(c)
    return checked, skipped


def _utc_at(d, t):
    return datetime.strptime(f"{d} {str(t)[:5]}", "%Y-%m-%d %H:%M")


def _espn_near(pair, espn, emap):
    """ESPN's games with either club of `pair`, in the board's names."""
    near = []
    for y in espn:
        h, a = emap.get(y["home"], y["home"]), emap.get(y["away"], y["away"])
        if h in pair or a in pair:
            near.append(f"{h} v {a} {y['date']} {(y.get('time') or '')[:5]}".rstrip())
    return near


def _espn_beside(pair, espn, emap):
    """What ESPN lists for either club of a pair it does not list (10 Dec 2026:
    FC Twente '65 v Sparta Rotterdam and Saint Johnstone v Rangers refused on
    "ESPN not listed" build after build, with nothing to say whether ESPN has
    the game on another day, the reverse fixture, or neither club at all).
    Names are the board's (emap), so a wrong mapping shows as a pairing that
    makes no sense."""
    near = _espn_near(pair, espn, emap)
    if not near:
        return f" (ESPN lists neither club in its {len(espn)} game(s) read)"
    return " (ESPN has: " + ", ".join(sorted(near)[:4]) + ")"


# 11 Dec 2026: ESPN silent on both clubs (FC Twente '65 v Sparta Rotterdam,
# brought forward to 13 Dec; Saint Johnstone v Rangers, moved to 13 Dec) left
# two core-league, Card-reachable games off the board or on the wrong day on
# every build from 7 Dec, with API-Football's listing never contradicted. The
# Odds API's free event list (no credit; the bookmakers' own kick-offs) is
# read for such a game and stands in for ESPN on the same terms
# (claude/confirm-odds-api-events-2026-12-11.md).
ODDS_EVENTS_TTL = 2 * 3600


def odds_api_events(code, cache_dir=None, fetch=None, now=None):
    """The Odds API's free event list for football league `code` as rows
    ({date, time, utc, home, away}, UTC), or (None, why) when it cannot be read:
    no ODDS_API_KEY, no key for the league (groupings.ODDS_API_FOOTBALL), or an
    error. Cached ODDS_EVENTS_TTL in .afcache. Costs no credit."""
    key = os.environ.get("ODDS_API_KEY")
    if not key:
        return None, "no ODDS_API_KEY"
    import groupings as GR
    sport = GR.ODDS_API_FOOTBALL.get(code)
    if not sport:
        return None, "no Odds API key for the league"
    cache_dir = cache_dir or S.AF_CACHE_DIR
    path = os.path.join(cache_dir, f"oddsapi-confirm-{sport}.json")
    evs = None
    try:
        if (now or time.time()) - os.path.getmtime(path) < ODDS_EVENTS_TTL:
            with open(path) as f:
                evs = json.load(f)
    except (OSError, ValueError):
        evs = None
    if evs is None:
        try:
            evs, _ = (fetch or GR._odds_get)(f"{GR.ODDS_API}/{sport}/events?apiKey={key}")
        except Exception as e:
            return None, f"error {type(e).__name__}"
        if not isinstance(evs, list):
            return None, "unreadable answer"
        try:
            os.makedirs(cache_dir, exist_ok=True)
            with open(path, "w") as f:
                json.dump(evs, f)
        except OSError:
            pass
    out = []
    for ev in evs:
        ct, h, a = str(ev.get("commence_time") or ""), ev.get("home_team"), ev.get("away_team")
        if len(ct) < 16 or not h or not a:
            continue
        out.append({"date": ct[:10], "time": ct[11:16], "utc": True, "home": h, "away": a,
                    "hg": None, "ag": None})
    return out, ""


def confirm_moves(rows, af, espn_for, start, end, iso, close=3, slack=15, gap=90,
                  split=False, second_for=None):
    """Move an unplayed row to the kick-off API-Football lists only when ESPN
    lists the same pair at the same kick-off (3 Dec 2026, sources.AF_CONFIRM:
    TV picks moved Ligue 1, Primeira Liga and Scottish games a day or two off
    openfootball's dates, so the board showed them on the wrong day and never
    priced them). API-Football alone has been wrong on times and once on a
    date, so two sources must agree (claude/confirmed-moves-2026-12-03.md).

    rows: one league's rows (primary spelling), changed in place. af: its
    API-Football rows (UTC). espn_for(dates): ESPN's rows (UTC) around those
    dates, called only when there is a disagreement to check. A row is a
    candidate when it is unplayed, dated from `close` days before `start` to
    `end` (or up to `close` days past it, when the listing below is in the
    window, 6 Dec 2026), the only unplayed row of its ordered pair within
    `close` days, and
    API-Football lists that pair exactly once within `close` days, with a
    time, dated from `start`, `gap`+ minutes from the row's kick-off (or on
    another day, for a row with no time). It moves when ESPN lists the pair
    once within a day of that listing, `slack` minutes or less from it. All or
    nothing on names for each source (Rule 6).

    Brought forward (7 Dec 2026): a row dated further ahead than that, whose
    ordered pair the file holds once (played or not), is a candidate when
    API-Football lists the pair exactly once, with a time, dated inside the
    window; ESPN must agree as above, and it is marked `broughtForward` with
    `rescheduledFrom`. Never in a split league (`split`, sources.AF_SPLIT),
    whose post-split meetings are not in the file
    (claude/brought-forward-confirmed-2026-12-07.md).

    ESPN silent (11 Dec 2026): when ESPN lists neither club of a candidate at
    all (no contradiction, only no word), `second_for()` (The Odds API's free
    event list as rows, or None) is asked once and stands in for ESPN on the
    same terms: the pair once within a day of API-Football's listing, `slack`
    minutes or less from it, all or nothing on its names. Such a row carries
    `confirmedBy` "oddsapi". ESPN listing either club otherwise (the reverse
    fixture, another day, another time) still refuses.

    Returns (moved, unmatched names, refused lines)."""
    first = start.isoformat()
    lo = (start - timedelta(days=close)).isoformat()
    last = end.isoformat()
    # 6 Dec 2026: a row up to `close` days past the end is read too, and moves
    # only into the window (Académico de Viseu v Arouca: API-Football and ESPN
    # 11 Dec, openfootball 13 Dec, so the game was off the board).
    hi = (end + timedelta(days=close)).isoformat()
    todo = [r for r in rows if r.get("hg") is None and lo <= r["date"] <= hi]
    # 7 Dec 2026: FC Twente '65 v Sparta Rotterdam, listed 13 Dec by
    # API-Football, held by openfootball on 6 Feb 2027: a game brought forward
    # by weeks was never read, so a core-league game sat off the board.
    held = defaultdict(int)
    for r in rows:
        held[(r["home"], r["away"])] += 1
    far = [] if split else [r for r in rows if r.get("hg") is None and r["date"] > hi
                            and held[(r["home"], r["away"])] == 1]
    if not (todo or far) or not af:
        return 0, [], []
    mapping, bad = _map_names(rows, af)
    if bad:
        return 0, bad, []
    by_pair = defaultdict(list)
    for x in af:
        by_pair[(mapping[x["home"]], mapping[x["away"]])].append(x)
    open_rows = defaultdict(list)
    for r in rows:
        if r.get("hg") is None:
            open_rows[(r["home"], r["away"])].append(date.fromisoformat(r["date"]))
    cands = []
    for r in todo:
        pair = (r["home"], r["away"])
        d = date.fromisoformat(r["date"])
        if sum(1 for o in open_rows[pair] if abs((o - d).days) <= close) != 1:
            continue
        near = [x for x in by_pair.get(pair, [])
                if abs((date.fromisoformat(x["date"]) - d).days) <= close]
        if len(near) != 1 or not near[0].get("time") or near[0]["date"] < first:
            continue
        if r["date"] > last and near[0]["date"] > last:
            continue        # past the end both ways: not on the board yet by design
        x = near[0]
        at = _utc_at(x["date"], x["time"])
        was = S.kickoff_utc(r, iso)
        if was:
            if abs((at - datetime.strptime(was, "%Y-%m-%dT%H:%M:00Z")).total_seconds()) < gap * 60:
                continue
        elif x["date"] == r["date"]:
            continue
        cands.append((r, x, at, was))
    for r in far:
        pair = by_pair.get((r["home"], r["away"]), [])
        if len(pair) != 1 or not pair[0].get("time") or not first <= pair[0]["date"] <= last:
            continue
        x = pair[0]
        cands.append((r, x, _utc_at(x["date"], x["time"]), S.kickoff_utc(r, iso)))
    if not cands:
        return 0, [], []
    espn = espn_for(sorted({x["date"] for _, x, _, _ in cands})) or []
    emap, ebad = _map_names(rows, espn) if espn else ({}, [])
    if ebad:
        return 0, ebad, []
    e_pair = defaultdict(list)
    for y in espn:
        e_pair[(emap[y["home"]], emap[y["away"]])].append(y)
    moved, refused = 0, []
    second = []          # [rows, mapping, why]: read once, only when ESPN is silent

    def listing(pair, x, by):
        ys = [y for y in by.get(pair, []) if y.get("time")
              and abs((date.fromisoformat(y["date"]) - date.fromisoformat(x["date"])).days) <= 1]
        return ys, (_utc_at(ys[0]["date"], ys[0]["time"]) if len(ys) == 1 else None)

    for r, x, at, was in cands:
        pair = (r["home"], r["away"])
        es, e_at = listing(pair, x, e_pair)
        board = (was[:16].replace("T", " ") if was else r["date"])
        by = "espn"
        if e_at is None and not es and second_for and not _espn_near(pair, espn, emap):
            if not second:
                od = second_for()
                if isinstance(od, tuple):
                    od, why = od
                else:
                    why = ""
                if od:
                    omap, obad = _map_names(rows, od)
                    if obad:
                        second.extend([None, None, "Odds API names unmatched: " + "; ".join(obad[:4])])
                    else:
                        o_pair = defaultdict(list)
                        for y in od:
                            o_pair[(omap[y["home"]], omap[y["away"]])].append(y)
                        second.extend([o_pair, omap, ""])
                else:
                    second.extend([None, None, f"Odds API not read ({why or 'no events'})"])
            if second[0] is not None:
                os_, o_at = listing(pair, x, second[0])
                if o_at is not None and abs((o_at - at).total_seconds()) <= slack * 60:
                    e_at, by = o_at, "oddsapi"
                else:
                    refused.append(f"{pair[0]} v {pair[1]} board {board}, API-Football "
                                   f"{x['date']} {x['time'][:5]}, ESPN not listed"
                                   + _espn_beside(pair, espn, emap) + ", Odds API "
                                   + (o_at.strftime("%Y-%m-%d %H:%M") if o_at else
                                      "listed twice" if os_ else "not listed"))
                    continue
            else:
                refused.append(f"{pair[0]} v {pair[1]} board {board}, API-Football "
                               f"{x['date']} {x['time'][:5]}, ESPN not listed"
                               + _espn_beside(pair, espn, emap) + f"; {second[2]}")
                continue
        if e_at is None or abs((e_at - at).total_seconds()) > slack * 60:
            refused.append(f"{pair[0]} v {pair[1]} board {board}, API-Football "
                           f"{x['date']} {x['time'][:5]}, ESPN "
                           + (e_at.strftime("%Y-%m-%d %H:%M") if e_at else
                              ("listed twice" if es else
                               "not listed" + _espn_beside(pair, espn, emap))))
            continue
        r["movedFrom"] = board
        if any(r is f for f in far):
            r["broughtForward"], r["rescheduledFrom"] = True, r["date"]
        r["date"], r["time"], r["utc"] = x["date"], x["time"][:5], True
        r["timeFrom"], r["confirmedBy"] = "apifootball", by
        moved += 1
    return moved, [], refused


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=4, help="days of fixtures to include")
    # Every fixture is published and archived. --top used to cut each day to
    # the N most confident, which left a league filter showing three of a
    # weekend's ten matches. It now only tells the page how many rows the "All
    # competitions" view shows before its "Show all" button.
    ap.add_argument("--top", type=int, default=50,
                    help="rows the All view shows per day before 'Show all'")
    ap.add_argument("--from", dest="start", default=None, help="YYYY-MM-DD, defaults to today")
    ap.add_argument("--out", default=None)
    ap.add_argument("--cache", default=None, help="directory to cache raw downloads")
    ap.add_argument("--no-odds", action="store_true",
                    help="skip bookmaker prices and the weekly value backtest")
    ap.add_argument("--no-topup", action="store_true",
                    help="skip walking this season for live-sourced competitions")
    args = ap.parse_args()

    start = date.fromisoformat(args.start) if args.start else E.uk_today()   # UK day, not UTC (bug 22)
    end = start + timedelta(days=args.days - 1)

    # The API-Football plan (1 Dec 2026): /status is free, so read it first and
    # say plainly when the Pro plan has lapsed or is about to end, rather than
    # only "allowance used up" (claude/af-plan-lapse-2026-12-01.md).
    af_plan = S.af_status()
    af_plan_warn = S.af_plan_warnings(af_plan, start, S._AF_STATUS.get("why"))
    if af_plan:
        print(f"  API-Football plan: {af_plan.get('plan')}, ends {af_plan.get('end')}, "
              f"{af_plan.get('used')} of {af_plan.get('limitDay')} calls used today", file=sys.stderr)
    elif S._AF_STATUS.get("why"):
        print(f"  API-Football plan: /status gave no plan ({S._AF_STATUS['why']})", file=sys.stderr)
    for w in af_plan_warn:
        print(f"::warning::{w}", file=sys.stderr)

    # Domestic cups on API-Football (6 Oct 2026): refresh the list at most
    # every three days, one call, and use any new cup in this same run.
    cup_log = []
    new_cups = S.register_new_cups(S.af_refresh_cups(log=cup_log))
    CODES.extend(c for c in new_cups if c not in CODES)
    # Premier League 2, for U21 sides' ratings (6 Oct 2026): one call a week.
    u21_doc = S.af_refresh_u21(log=cup_log)
    CODES.extend(c for c in S.register_u21(u21_doc) if c not in CODES)
    # The wider leagues' seasons come from the API, not af-leagues.json
    # (25 Oct 2026, bug 5): one /leagues call every three days.
    season_log = []
    for c, (old, new) in sorted(E.apply_af_seasons(S.af_refresh_seasons(log=season_log)).items()):
        season_log.append(f"{c}: season {old} -> {new} (API-Football current)")
    for line in season_log:
        print(line if line.startswith("WARNING:") else f"  seasons: {line}", file=sys.stderr)
    for line in cup_log:
        print(f"  cups: {line}", file=sys.stderr)

    print(f"fetching {len(CODES)} competitions ...", file=sys.stderr)
    # Not every league runs August-to-May. Brazil and the Nordics use a calendar
    # year, so the season strings are per-competition rather than global.
    # The FIFA world ranking, refreshed when a new release is out (rankings.py).
    rk_log = []
    FIFA = RK.refresh_fifa(log=rk_log)
    for line in rk_log:
        print(f"  {line}", file=sys.stderr)

    history, fixtures, missing = S.fetch_all_seasons(
        {c: (None if E.LEAGUES[c].get("ratingsOnly") else E.LEAGUES[c].get("season", SEASON),
             [] if E.LEAGUES[c].get("cup") or E.LEAGUES[c].get("international")
                else E.LEAGUES[c].get("prev", PREV))
         for c in CODES}, cache_dir=args.cache)
    # A cup with no tie inside the window is not missing data.
    missing = {c for c in missing if c not in S.AF_CUPS and not E.LEAGUES.get(c.split(" ")[0], {}).get("afCup")
               and not c.startswith("afc.")}
    if missing:
        print(f"  no data for: {', '.join(sorted(missing))}", file=sys.stderr)

    # Where openfootball has nothing for a competition, try the live fallback.
    # European competitions are the reason this exists: the repo lags a season
    # behind, so UEFA ties would otherwise never appear.
    gaps = [c for c in CODES if c not in fixtures
            and not E.LEAGUES[c].get("ratingsOnly")]
    if gaps:
        got, tried = [], []
        for c in gaps:
            rows, ok = S.fetch_espn(c, start, end, log=tried, keep=True)
            if ok:
                fixtures[c] = rows
                got.append(f"{c}({len(rows)})")
        # Log every attempt, not just the wins. A silent fallback that returns
        # nothing is indistinguishable from one that was never called, which
        # cost a day of debugging.
        for line in tried:
            print(f"    espn {line}", file=sys.stderr)
        print(f"  live fallback supplied: {', '.join(got) if got else 'nothing'}",
              file=sys.stderr)

    # The fallback above asks only for the fixture window, so every row it
    # returns is a match not yet played and the current-season table for those
    # competitions was built from nothing. Walk the season so far separately
    # and cache it: sixty-one leagues had no idea this season had started.
    season_so_far = {}
    if not args.no_topup:
        live = [c for c in gaps if c in fixtures and not E.LEAGUES[c].get("cup")
                and not E.LEAGUES[c].get("international")]
        if live:
            print(f"  topping up the season so far for {len(live)} "
                  f"competitions ...", file=sys.stderr)
            issues, fetched = [], 0

            def top(c):
                s = E.LEAGUES[c].get("season", SEASON)
                return c, S.topup_current(c, s, until=start - timedelta(days=1),
                                          log=issues)

            # Six at a time. The scoreboard is a public endpoint being asked
            # for a lot of days at once, and politeness costs a minute.
            with cf.ThreadPoolExecutor(max_workers=6) as pool:
                for c, (rows, n) in pool.map(top, live):
                    fetched += n
                    if rows:
                        season_so_far[c] = list(rows.values())
            print(f"  {fetched} day(s) fetched, {len(season_so_far)} "
                  f"competitions with results on file", file=sys.stderr)
            for line in issues[:5]:
                print(f"    topup {line}", file=sys.stderr)

    # Leagues whose primary source has stopped scoring matches (13 Nov 2026):
    # walk ESPN from the day after its last scored fixture and score the
    # fixtures it left blank, under its own spelling, so the table never
    # holds a club twice. Cached in current/ like the top-up above.
    # Leagues whose primary source has run out of dated fixtures (14 Nov
    # 2026, Belgium): their window comes from ESPN under the source's own
    # spelling, and their results with no listed fixture are added below.
    exhausted = exhausted_codes(fixtures, start, set(gaps))
    if exhausted:
        tried = []
        for c in exhausted:
            rows, ok = S.fetch_espn(c, start, end, log=tried, keep=True)
            if not ok:
                continue
            added, bad = fill_window(fixtures[c], rows)
            if bad:
                print(f"::warning::{c}: ESPN fixtures not used, club names unmatched: "
                      + "; ".join(bad[:8]), file=sys.stderr)
            else:
                print(f"    window {c}: {added} fixture(s) from ESPN (its own file has "
                      f"none dated from {start.isoformat()})", file=sys.stderr)
        for line in tried:
            print(f"    espn {line}", file=sys.stderr)

    if not args.no_topup:
        lag = lagging_codes(fixtures, start, set(gaps))
        if lag:
            print(f"  scoring {len(lag)} lagging league(s) from ESPN: {', '.join(sorted(lag))}",
                  file=sys.stderr)
            issues = []

            def lag_top(c):
                s = E.LEAGUES[c].get("season", SEASON)
                return c, S.topup_current(c, s, until=start - timedelta(days=1),
                                          log=issues, since=lag[c])

            with cf.ThreadPoolExecutor(max_workers=6) as pool:
                got = list(pool.map(lag_top, sorted(lag)))
            for c, (rows, n) in got:
                filled, bad, unplaced = fill_lagging(fixtures[c], list(rows.values()), start,
                                                     append=c in exhausted,
                                                     forward=c not in S.AF_SPLIT,
                                                     late=True)
                if bad:
                    print(f"::warning::{c}: ESPN results not used, club names unmatched: "
                          + "; ".join(bad[:8]), file=sys.stderr)
                else:
                    print(f"    lag {c}: {filled} result(s) filled from ESPN ({n} day(s) asked)"
                          + (f", {unplaced} with no fixture to fill" if unplaced else ""),
                          file=sys.stderr)
            for line in issues[:5]:
                print(f"    lag {line}", file=sys.stderr)

    # Lagging leagues ESPN does not score either (18 Nov 2026, Czechia): their
    # results come from the API-Football day pool the build already reads for
    # the wider leagues, under the primary source's spelling, all or nothing
    # on names as above. Nothing is written to current/ (API-Football data is
    # not for redistribution); the next build reads the pool again.
    if not args.no_topup:
        for c in sorted(S.AF_LAG):
            if c not in fixtures or not any(r["hg"] is None and r["date"] < start.isoformat()
                                            for r in fixtures[c]):
                continue
            res, why = S.af_lag_results(c, E.LEAGUES[c].get("season", SEASON))
            if why:
                print(f"::warning::{c}: API-Football results not used, {why}", file=sys.stderr)
                continue
            if not res:
                print(f"    lag {c}: no API-Football results to fill (no key or none in the pool)",
                      file=sys.stderr)
                continue
            # A football-data league's file holds the season's results and the
            # next round only, so a far row to bring forward or an old one
            # played late is not a thing it holds: only the plain fill (20 Dec).
            fdx = c in S.FDX
            filled, bad, unplaced = fill_lagging(fixtures[c], res, start, source="apifootball",
                                                 forward=c not in S.AF_SPLIT and not fdx,
                                                 late=not fdx)
            if bad:
                print(f"::warning::{c}: API-Football results not used, club names unmatched: "
                      + "; ".join(bad[:8]), file=sys.stderr)
            else:
                print(f"    lag {c}: {filled} result(s) filled from API-Football"
                      + (f", {unplaced} with no fixture to fill" if unplaced else ""),
                      file=sys.stderr)

    # Leagues openfootball gives no kick-off (19 Nov 2026, #417), or only a
    # nominal one (AF_RETIME, the Premier League): date and time from
    # API-Football, all or nothing on names, before the window is cut.
    if not args.no_topup and os.environ.get("API_FOOTBALL_KEY"):
        for c in sorted(set(S.AF_UNTIMED) | set(S.AF_RETIME) | set(S.AF_RESCHEDULE)):
            if c not in fixtures:
                continue
            only = c in S.AF_RESCHEDULE
            if only and not any(r.get("hg") is None and r["date"] < start.isoformat()
                                for r in fixtures[c]):
                continue
            rows_af = S.af_untimed_rows(c, start - timedelta(days=1), end + timedelta(days=3))
            n, bad = fill_untimed(fixtures[c], rows_af, start,
                                  retime=E.LEAGUES[c].get("iso") if c in S.AF_RETIME else None,
                                  postponed_only=only, split=c in S.AF_SPLIT)
            if bad:
                print(f"::warning::{c}: API-Football kick-offs not used, club names unmatched: "
                      + "; ".join(bad[:8]), file=sys.stderr)
            elif only:
                print(f"    rescheduled {c}: {n} postponed fixture(s) took API-Football's new date",
                      file=sys.stderr)
            else:
                print(f"    untimed {c}: {n} fixture(s) took API-Football's date and time",
                      file=sys.stderr)
            moved = sum(1 for r in fixtures[c] if r.get("broughtForward"))
            if moved:
                print(f"    brought forward {c}: {moved} fixture(s) moved to API-Football's "
                      f"earlier date", file=sys.stderr)
            if not bad and not unboarded_after_confirm(c):
                missed = unboarded(fixtures[c], rows_af, start, end)
                if missed:
                    print(f"::warning::{c}: API-Football fixture(s) with no row on the board: "
                          + "; ".join(missed[:8]), file=sys.stderr)

        # 3 Dec 2026: games the leagues' TV picks moved a day or two, where the
        # board's source still has the first date and time, move when
        # API-Football and ESPN agree on the new kick-off (sources.AF_CONFIRM).
        confirm, espn_board = confirm_codes(fixtures, gaps)
        if espn_board:
            print(f"    confirm skipped (ESPN is the board): {', '.join(espn_board)}",
                  file=sys.stderr)
        for c in confirm:
            rows_af = S.af_untimed_rows(c, start - timedelta(days=1), end + timedelta(days=3))
            tried = []

            def espn_for(days, c=c, tried=tried):
                lo, hi = date.fromisoformat(days[0]), date.fromisoformat(days[-1])
                # hi + 1 (10 Dec 2026): the match below accepts ESPN a day
                # either side of API-Football's date, so read both sides.
                got, _ = S.fetch_espn(c, lo - timedelta(days=1), hi + timedelta(days=1),
                                      log=tried, clip=False)
                return got

            def second_for(c=c):
                return odds_api_events(c)

            try:
                n, bad, refused = confirm_moves(fixtures[c], rows_af, espn_for, start, end,
                                                E.LEAGUES[c].get("iso"),
                                                split=c in S.AF_SPLIT, second_for=second_for)
            except Exception as e:      # a check, never a reason to lose the build
                print(f"::warning::{c}: moved kick-offs not checked: {type(e).__name__} {e}",
                      file=sys.stderr)
                continue
            if bad:
                print(f"::warning::{c}: moved kick-offs not checked, club names unmatched: "
                      + "; ".join(bad[:8]), file=sys.stderr)
                continue
            n_odds = sum(1 for r in fixtures[c] if r.get("confirmedBy") == "oddsapi")
            if n or refused:
                print(f"    confirmed {c}: {n} fixture(s) moved where API-Football and ESPN agree"
                      + (f" ({n_odds} on The Odds API's kick-off, ESPN listing neither club)"
                         if n_odds else "")
                      + (f"; not moved: {'; '.join(refused[:6])}" if refused else ""),
                      file=sys.stderr)
            for line in tried:
                print(f"    espn {line}", file=sys.stderr)
            missed = unboarded(fixtures[c], rows_af, start, end)
            if missed:
                print(f"::warning::{c}: API-Football fixture(s) with no row on the board: "
                      + "; ".join(missed[:8]), file=sys.stderr)

    try:
        print(fdx_next_line(fixtures, start, end, S.FDX_NEXT.get("file")), file=sys.stderr)
    except Exception as e:                  # a log line never fails the build
        print(f"  football-data next round: unreadable ({e})", file=sys.stderr)

    stale, stale_watch = stale_leagues(fixtures, start)
    if stale:
        print("::warning::table missing results, its fixtures flagged (Celtic's Law): "
              + "; ".join(f"{c} {n} unplayed from {d}" for c, (n, d) in sorted(stale.items())),
              file=sys.stderr)
    if stale_watch:
        print("    stale watch (API-Football / football-data, not flagged): "
              + "; ".join(f"{c} {n} unplayed from {d}" for c, (n, d) in sorted(stale_watch.items())),
              file=sys.stderr)

    # 30 Nov 2026: a best-of-three game 3 after a 2-0 series is not played
    over = decided_series(fixtures, season_so_far, start)
    for c, d, h, a, w in over:
        print(f"    series over: {c} {d} {h} v {a} dropped ({w} won the first two)", file=sys.stderr)
    try:
        keep_series_over(over, os.path.join(os.path.dirname(os.path.abspath(__file__)), "current"), start)
    except OSError as e:
        print(f"series-over file not written: {e}", file=sys.stderr)

    dedupe_cups(fixtures)
    for c, h, a, ds in repeat_pairs(fixtures):
        print(f"    repeat pair: {c} {h} v {a} listed on {', '.join(ds)} (kept, not dropped)", file=sys.stderr)
    last_league = team_pool(history, fixtures)

    # ---- ratings -----------------------------------------------------------
    prior_ratings, prior_tables, league_mu = {}, {}, {}
    partial_prior, prior_log, prior_label = {}, [], {}
    prior_used = {}                    # code -> (season, its matches) when the prior is one season (shots.py)
    prior_end = {}                     # last date in the prior a league is rated from (cup_replay)
    for code, seasons in history.items():
        season_used, ms, share, expected, newer_ms = pick_prior(code, seasons, log=prior_log)
        if not ms:
            continue
        # A prior season must end before this one starts. A backfill window
        # drawn past a mid-July kick-off (mx.1, ru.1, dnk.1, Sep 2026) put this
        # season's opening matches into last season's file too, so they were
        # counted twice. Identical matches are dropped from the prior, loudly;
        # anything else that overlaps is only reported (replay.validate_split
        # excludes such competitions from tuning and backtests).
        ms, newer_ms, overlap = drop_current_from_prior(
            code, ms, newer_ms, list(fixtures.get(code, [])) + season_so_far.get(code, []))
        if overlap:
            prior_log.append(overlap)
        if not ms:
            continue
        prior_label[code] = season_label(season_used, share)
        prior_end[code] = max(str(m[0]) for m in list(ms) + list(newer_ms or []))
        if share < S.PRIOR_MIN_SHARE:
            partial_prior[code] = (len(ms), expected, season_used)
        tbl = E.build_table(ms)
        if newer_ms:
            # Two seasons, weighted by recency rather than pooled flat —
            # see engine.blend_prior_seasons.
            newer_tbl = E.build_table(newer_ms)
            prior_ratings[code] = E.blend_prior_seasons(tbl, newer_tbl)
            # The table shown on a team sheet stays the full combined record
            # (a reader wants to see the whole P/W/D/L window), with any
            # newer-only row added for a club promoted since the older season.
            merged = dict(tbl)
            for team, row in newer_tbl.items():
                if team not in merged:
                    merged[team] = row
            prior_tables[code] = merged
            league_mu[code] = E.league_goal_rate(merged)
        else:
            prior_tables[code] = tbl
            prior_ratings[code] = E.strength_from_table(tbl)
            prior_used[code] = (season_used, ms)
            league_mu[code] = E.league_goal_rate(tbl)
    # Loud, because the whole cost of this fault was that it was silent.
    for line in prior_log:
        print(f"  PRIOR {line}", file=sys.stderr)
    for line in S.PRIOR_FILL_LOG:                    # sources.prior_fill, 12 Dec 2026
        print(f"  PRIOR FILL {line}", file=sys.stderr)

    # current-season tables, from whatever has been played so far
    cur_tables, cur_ratings = {}, {}
    played_rows = {}                   # this season's results by league, in date order (cup_replay)
    for code, rows in fixtures.items():
        # The fixture list carries results for the competitions openfootball
        # supplies as a whole season; for the rest the cache above is the only
        # place this season exists. Merged rather than either/or, so a result
        # that has landed since the last top-up still counts.
        seen, played = set(), []
        for r in list(rows) + season_so_far.get(code, []):
            if r["hg"] is None:
                continue
            key = (r["date"], r["home"], r["away"])
            if key in seen:
                continue
            seen.add(key)
            played.append((r["date"], r["home"], r["away"], r["hg"], r["ag"]))
        played.sort()
        played_rows[code] = played
        tbl = E.build_table(played)
        cur_tables[code] = tbl
        # Shrunk, not raw. A one-match sample must regress hard toward the
        # league average before it is allowed anywhere near a rating.
        cur_ratings[code] = E.strength_from_table(tbl) if played else {}

    # Ratings from shots as well as goals, for league fixtures in the divisions
    # football-data.co.uk counts shots for (shots.py, 26 Dec 2026). Kept apart
    # from the goals ratings, which cups, Europe and every other league still
    # use and were tested on. A league that cannot be paired keeps its goals.
    prior_shots, cur_shots = shot_ratings(prior_used, played_rows)

    # A club stuck on zero games while the rest of its division has moved on
    # is the exact symptom a stale cached fixture file produces: openfootball
    # updates the whole file at once, but this build's own cache of it can
    # predate that update. Every other club in the file shows fine, so this
    # is invisible unless something is actually looking for the gap — this
    # is that something, run every build rather than found by eye per fixture.
    for code, tbl in cur_tables.items():
        if len(tbl) < 4:
            continue
        played_counts = sorted(row["P"] for row in tbl.values())
        median_p = played_counts[len(played_counts) // 2]
        if median_p < 3:
            continue  # too early in the season for a gap to mean anything
        stuck = [name for name, row in tbl.items() if row["P"] == 0]
        if stuck:
            print(f"  STALE? {code}: {', '.join(stuck)} show 0 games played "
                  f"this season while the division median is {median_p} — "
                  f"likely a cached fixture file that predates their results, "
                  f"not a rating problem", file=sys.stderr)

    # The fuzzy matcher bridges two sources' spellings of the same club. The
    # API-Football wider leagues are one source each and always found by exact
    # name, so their clubs stay out of the fuzzy pool: 227 leagues of small
    # clubs made big names ambiguous ("Benfica" v "Benfica Castelo Branco",
    # 30 Sep 2026) and a Champions League side would have come out unrated.
    rated_pool = {t for t, c in last_league.items() if c not in S.AF_EXTRA}
    leagues_of = team_leagues(history)
    _dom_cache = {}
    _cup_div = {}           # 22 Dec 2026: (fixture name, cup) -> its division this season (cup_side)
    cup_tables = dict(cur_tables)      # the whole season's tables: cup_replay swaps cur_tables day by day
    _unrated_why = {}       # 13 Dec 2026: (fixture name, code) -> why it is unrated
    _cur_matched = {}       # 14 Dec 2026: (fixture name, table name, league) -> cup, current_club_of's fuzzy finds

    def domestic_of(team, comp=None):
        """The division a club plays in, under either source's spelling.

        A cup tie has no table of its own, so each side is rated in its own
        division and the two are converted into a shared frame. Resolving that
        division on the raw name alone failed for every club the live source
        spells differently, which is most of them: the tie fell back to the
        cup's own code, both sides came out unrated, and the fixture was priced
        off two placeholder ratings.

        Returns (division code or None, the club under the prior season's
        spelling), so callers that need the resolved name do not have to run
        the match a second time.
        """
        key = (team, comp)
        if key not in _dom_cache:
            ok = (lambda c: E.eligible_league(c, comp)) if comp else (lambda c: True)
            name, cands = team, {c for c in leagues_of.get(team, ()) if ok(c)}
            if not cands:
                # fuzzy only among clubs whose league fits this competition
                pool = {t for t in rated_pool if any(ok(c) for c in leagues_of.get(t, ()))}
                alt = S.match_team(team, pool)
                if alt:
                    name, cands = alt, {c for c in leagues_of.get(alt, ()) if ok(c)}
            if not cands and comp and E.LEAGUES.get(comp, {}).get("cup"):
                # no prior season names the club: its division this season
                # (current_league_of, 11 Dec 2026), by the fixture's own name,
                # or the matcher's conservative match on that table's names
                # (current_club_of, 14 Dec 2026)
                cur, cur_as = current_club_of(team, cur_tables, ok)
                if cur:
                    name, cands = cur_as, {cur}
                    if cur_as != team:
                        _cur_matched[(team, cur_as, cur)] = comp
            if comp in cands and not E.LEAGUES[comp].get("cup"):
                src = comp                         # a league fixture: its own league first
            elif last_league.get(name) in cands:
                src = last_league[name]            # as before, when it fits
            elif cands:
                src = max(cands, key=lambda c: (E.LEAGUES[c]["strength"], c))
            else:
                src = None
            if src and not u21_cup_ok(src, comp):
                src = None                         # unpriced against seniors until fitted
            _dom_cache[key] = (src, name)
        return _dom_cache[key]

    def cup_side(team, comp):
        """(the division a cup side is rated in, the one its prior season names).
        The two differ for a club that moved in the summer: it is rated in its
        new division exactly as in a league fixture, the prior carried across
        (transfer_rating) and this season's games blended in (cup_division)."""
        src, name = domestic_of(team, comp)
        if not src:
            return None, None
        if (team, comp) not in _cup_div:
            now = cup_division(team, name, src, cup_tables, lambda c: E.eligible_league(c, comp))
            # the league route must find the same club in the same country, never
            # a namesake (its prior may be an older season in the new division:
            # Cambridge United, League One in 2024-25 and again now)
            if now != src:
                p_src, p_name = domestic_of(team, now)
                if (p_name != name or not p_src or not u21_cup_ok(now, comp)
                        or E.canon_country(E.LEAGUES[p_src]["country"]) != E.canon_country(E.LEAGUES[src]["country"])):
                    now = src
            _cup_div[(team, comp)] = now
        return _cup_div[(team, comp)], src

    def rating_for(team, code, on_shots=False):
        """Prior (carried across divisions if needed) blended with this season.

        There are two namespaces in play and they are not interchangeable. The
        prior season comes from openfootball and is keyed by its spellings; the
        current season is keyed by whatever supplied the fixture list, which
        for most competitions is now the live source and its own spellings.
        Looking either up with the other's name returns nothing and says so
        silently, so the resolved name travels back out with the rating.
        """
        src, prior_name = domestic_of(team, code)
        if src and src in prior_ratings and prior_name in prior_ratings[src]:
            last = (prior_shots.get(src) or {}).get(prior_name) if on_shots else None
            prior = E.transfer_rating(last or prior_ratings[src][prior_name], src, code)
            carried = (src != code)
        else:
            prior = {"att": 1.0, "def": 1.0}
            carried = None
        # Under either name. A cup tie is rated against the club's DOMESTIC
        # league, but the fixture carried the live source's spelling, and that
        # league's current table is keyed by whatever built it. Asking for
        # "Bayern Munich" in a table keyed "FC Bayern München" returns nothing,
        # played comes back 0, and the blend falls all the way back to last
        # season: every European tie was being priced as though this season had
        # not started.
        ct = cur_tables.get(code, {})
        cur_name = team if team in ct else (prior_name if prior_name in ct else None)
        if cur_name is None and ct:
            # Neither spelling is in the table. A promoted club has no prior
            # season to resolve through, so this is its only chance to be found.
            cur_name = S.match_team(team, set(ct))
        row = ct.get(cur_name) if cur_name else None
        played = row["P"] if row else 0
        cur = (cur_shots if on_shots else cur_ratings).get(code, {}).get(cur_name) if cur_name else None
        return E.blend(prior, cur, played), carried, played, src, prior_name, cur_name

    def team_block(team, code, on_shots=False):
        # prior_name is the club under openfootball's spelling, team is the
        # name the fixture list gave. Using the latter here was marking clubs
        # whose rating had just been resolved successfully as having no season
        # on file, which flagged the fixture, cost it a confidence tier and
        # threw away its form.
        rating, carried, played, src, prior_name, cur_name = rating_for(team, code, on_shots)
        prow = prior_tables.get(src, {}).get(prior_name) if src else None
        if prow is None and played == 0:
            _unrated_why[(team, code)] = unrated_why(src, prior_name, cur_name, team)
        crow = cur_tables.get(code, {}).get(cur_name) if cur_name else None
        fp = E.form_points(crow)
        adj = ADJUSTMENTS.get(team) or ADJUSTMENTS.get(prior_name) or {}
        out = ((ABSENCES.get(team) or ABSENCES.get(prior_name) or {}).get("out")) or []
        abs_att, abs_def = E.absence_factors(out)
        return {
            "name": team,
            "att": round(rating["att"], 3),
            "def": round(rating["def"], 3),
            "played": played,
            # No prior season on file and nothing played yet: the 1.00/1.00
            # rating is a placeholder, not a judgement. Usually a side promoted
            # from a division this build does not cover.
            "unrated": (prow is None and played == 0),
            # No prior season but some games played: the rating is this
            # season's handful of results shrunk toward average, not a
            # judgement, so the fixture stays flagged under Celtic's Law
            # until the side has NO_PRIOR_GAMES behind it (25 Oct 2026,
            # bug 11: one match used to clear the flag).
            "noPrior": (prow is None and 0 < played < NO_PRIOR_GAMES),
            "carriedFrom": src if carried else None,
            # The division these ratings actually come from — distinct from
            # carriedFrom, which is only set when a promoted side's rating
            # crossed divisions. In a cup, every side's rating comes from its
            # own domestic league (there's no table for the cup itself), so
            # this is the one place a reader can see which league a club's
            # stats below actually belong to without already knowing it.
            # Since 22 Dec 2026 a cup side that moved in the summer reads its
            # division this season (code), not last season's (cup_side).
            "league": (E.LEAGUES[code]["name"] if carried and code in E.LEAGUES and not E.LEAGUES[code].get("cup")
                       else E.LEAGUES[src]["name"] if src in E.LEAGUES else None),
            "form": fp,
            "adj": {"att": adj.get("att", 1.0), "def": adj.get("def", 1.0),
                    "why": adj.get("why")} if adj else None,
            "out": ([{"name": p.get("name", "unnamed"), "role": p.get("role", "midfield"),
                      "importance": p.get("importance", "key"), "why": p.get("why")}
                     for p in out] if out else None),
            "outFactors": ([round(abs_att, 3), round(abs_def, 3)] if out else None),
            "lastSeason": prior_label.get(src) if prow else None,
            "last": ({"P": prow["P"], "W": prow["W"], "D": prow["D"], "L": prow["L"],
                      "GF": prow["GF"], "GA": prow["GA"], "GD": prow["GD"],
                      "Pts": prow["Pts"], "PPG": prow["PPG"]} if prow else None),
            "now": ({"P": crow["P"], "W": crow["W"], "D": crow["D"], "L": crow["L"],
                     "GF": crow["GF"], "GA": crow["GA"], "GD": crow["GD"],
                     "Pts": crow["Pts"], "PPG": crow["PPG"]} if crow and crow["P"] else None),
        }, rating

    def international_block(team, display_name=None, women=False):
        # Same return shape as team_block, so every downstream line — Celtic's
        # Law reasons, the row dict, the team-sheet card — reads it without
        # caring which path built it. No domestic table exists here, so
        # "last"/"now"/"carriedFrom"/absences are simply always empty rather
        # than faked from something that doesn't apply. display_name lets a
        # youth fixture look "Germany" up in international.json while still
        # showing "Germany U21" on the row.
        r = E.international_rating(team, women=women)
        return {
            "name": display_name or team,
            "att": round(r[0], 3) if r else 1.0,
            "def": round(r[1], 3) if r else 1.0,
            "played": None,
            "unrated": r is None, "worldRank": None,
            "carriedFrom": None, "league": None, "form": None, "adj": None,
            "out": None, "outFactors": None,
            "lastSeason": None, "last": None, "now": None,
        }, {"att": r[0], "def": r[1]} if r else {"att": 1.0, "def": 1.0}

    def unrated_international(name):
        # A youth fixture that didn't clear AGE_POWER_RATIO, or one where a
        # senior rating for either side doesn't exist at all: same shape as
        # every other unrated side, so it's filtered the same way downstream
        # rather than needing its own special case there.
        return {
            "name": name, "att": 1.0, "def": 1.0, "played": None, "unrated": True,
            "carriedFrom": None, "league": None, "form": None, "adj": None,
            "out": None, "outFactors": None, "lastSeason": None, "last": None, "now": None,
        }, {"att": 1.0, "def": 1.0}

    # ---- price the fixtures ------------------------------------------------
    by_day = defaultdict(list)
    fit_u21(u21_doc, prior_ratings, league_mu, domestic_of)
    _dom_cache.clear()                 # the fit can change what u21_cup_ok allows

    def cup_replay():
        """Replay every played domestic-cup tie on disk, priced as of its own
        morning; see cup_gate. Once a day; costs no API calls."""
        today = date.today()
        try:
            with open(CUP_REPLAY_FILE) as f:
                old = json.load(f)
        except (OSError, ValueError):
            old = None
        if old and old.get("day") == today.isoformat() and old.get("version") == CUP_REPLAY_VERSION:
            apply_cup_gate(old)
            print(f"  cup replay: today's on file, {'PASS at ' + str(old.get('bar')) if old.get('pass') else 'fail'}",
                  file=sys.stderr)
            return old
        ids = {E.LEAGUES[c]["afId"]: c for c in S.AF_CUPS if E.LEAGUES[c].get("afId")}
        ties = []
        for f in S.af_cached_fixtures(today - timedelta(days=CUP_REPLAY_DAYS), today - timedelta(days=1)):
            code = ids.get((f.get("league") or {}).get("id"))
            fx = f.get("fixture") or {}
            ft = (f.get("score") or {}).get("fulltime") or {}
            if not code or (fx.get("status") or {}).get("short") not in S.AF_PLAYED \
                    or ft.get("home") is None or ft.get("away") is None:
                continue
            home = S.clean_name(((f.get("teams") or {}).get("home") or {}).get("name") or "")
            away = S.clean_name(((f.get("teams") or {}).get("away") or {}).get("name") or "")
            if home and away and (fx.get("date") or "")[:10]:
                ties.append((fx["date"][:10], code, home, away, ft["home"], ft["away"]))
        ties.sort()
        skip = defaultdict(int)
        rows = []
        saved_t, saved_r = dict(cur_tables), dict(cur_ratings)
        try:
            day = None
            for d, code, home, away, hg, ag in ties:
                if cup_other(code, home, away):
                    skip["womenYouth"] += 1
                    continue
                (h_src, h_was), (a_src, a_was) = cup_side(home, code), cup_side(away, code)
                if not h_src or not a_src:
                    skip["unrated"] += 1
                    continue
                if any(prior_end.get(x, "") >= d for x in (h_src, a_src, h_was, a_was)):
                    skip["priorAfter"] += 1      # the prior season had not finished
                    continue
                if d != day:
                    day = d
                    cur_tables.clear(); cur_tables.update(saved_t)
                    cur_ratings.clear(); cur_ratings.update(saved_r)
                for x in {h_src, a_src}:
                    if cur_tables.get(x) is saved_t.get(x):
                        before = [m for m in played_rows.get(x, []) if m[0] < d]
                        cur_tables[x] = E.build_table(before)
                        cur_ratings[x] = E.strength_from_table(cur_tables[x]) if before else {}
                hb, hr = team_block(home, h_src)
                ab, ar = team_block(away, a_src)
                if hb["unrated"] or ab["unrated"]:
                    skip["unrated"] += 1
                    continue
                meta = E.LEAGUES[code]
                cup_mu = (league_mu.get(h_src, 1.35) + league_mu.get(a_src, 1.35)) / 2
                s_h, s_a = E.tie_strengths(h_src, a_src, code)
                p = E.cup_match(hr, s_h, ar, s_a, cup_mu,
                                tier=meta["tier"], form_h=E.form_factor(hb["form"]),
                                form_a=E.form_factor(ab["form"]))
                flags = []
                if h_src != a_src and (abs(E.LEAGUES[h_src]["strength"] - E.LEAGUES[a_src]["strength"]) > 0.05
                                       or cup_placeholder(h_src, a_src)):
                    flags.append("cross")
                for t, src in ((hb, h_src), (ab, a_src)):
                    if t["carriedFrom"]:
                        flags.append("moved")
                    if (t["carriedFrom"] or src) in partial_prior:
                        flags.append("partial")
                # raw prices are kept for refitting; the gate reads them as
                # published, after the cup calibration
                raw = [round(p["home"], 4), round(p["draw"], 4), round(p["away"], 4)]
                pc = E.cup_temper(p)
                trip = {"h": pc["home"], "d": pc["draw"], "a": pc["away"]}
                pick = max(trip, key=trip.get)
                res = "h" if hg > ag else ("a" if hg < ag else "d")
                rows.append({"date": d, "cup": code, "conf": round(trip[pick], 4), "pick": pick,
                             "hit": int(pick == res), "flags": sorted(set(flags)), "res": res,
                             "p": raw,
                             "thin": not hb["last"] or not ab["last"],
                             # for reading the misses, not for the gate
                             "tie": f"{home} ({hb['league']}, {domestic_of(home, code)[1]}) v "
                                    f"{away} ({ab['league']}, {domestic_of(away, code)[1]}) {hg}-{ag}",
                             "played": [hb["played"], ab["played"]]})
        finally:
            cur_tables.clear(); cur_tables.update(saved_t)
            cur_ratings.clear(); cur_ratings.update(saved_r)
            _dom_cache.clear()
            _cup_div.clear()
        if not rows:
            # No day files (a local build, a lost cache): keep what is on file.
            if old:
                apply_cup_gate(old)
            print(f"  cup replay: no ties on disk ({len(ties)} read); "
                  f"{'kept the last result' if old else 'cups stay off the list'}", file=sys.stderr)
            return old
        doc = cup_gate(rows)
        doc.update({"note": "Domestic cups (API-Football) replayed by build.cup_replay: each played tie priced as "
                            "of its own morning, prior season finished before the tie. Nothing fitted.",
                    "version": CUP_REPLAY_VERSION, "day": today.isoformat(), "ties": len(ties),
                    "priced": len(rows), "skipped": dict(skip),
                    "cups": len({r["cup"] for r in rows}), "bands": cup_bands(rows),
                    "from": rows[0]["date"], "to": rows[-1]["date"],
                    # the confident clean calls, each with how the clubs were resolved
                    "confident": [{k: r[k] for k in ("date", "cup", "conf", "pick", "hit", "tie", "played")}
                                  for r in rows if r["conf"] >= 0.7 and r["pick"] != "d"
                                  and not r["flags"] and not r["thin"]][:150],
                    # every priced tie, for fitting a cup calibration on one half-year and
                    # checking it on the other (19 Oct 2026): date, cup, p home/draw/away,
                    # result, cross-division, thin
                    "rows": [[r["date"], r["cup"], *r["p"], r["res"], int("cross" in r["flags"]), int(r["thin"])]
                             for r in rows],
                    "byCup": {c: [sum(r["hit"] for r in rows if r["cup"] == c and r["conf"] >= 0.7 and not r["flags"]
                                      and not r["thin"] and r["pick"] != "d"),
                                  sum(1 for r in rows if r["cup"] == c and r["conf"] >= 0.7 and not r["flags"]
                                      and not r["thin"] and r["pick"] != "d")]
                              for c in sorted({r["cup"] for r in rows})}})
        os.makedirs(os.path.dirname(CUP_REPLAY_FILE), exist_ok=True)
        with open(CUP_REPLAY_FILE, "w") as f:
            json.dump(doc, f, indent=1)
        apply_cup_gate(doc)
        c75 = doc["bars"]["clean"]
        print(f"  cup replay: {len(ties)} ties on disk, {len(rows)} priced in {doc['cups']} cups "
              f"({doc['from']} to {doc['to']}); skipped {dict(skip)}", file=sys.stderr)
        for key in ("clean", "cross"):
            for bar, win in doc["bars"][key].items():
                print(f"  cup replay {key} {bar}: " + ", ".join(f"{w} {v['hit']:.1%} of {v['n']}" for w, v in win.items()),
                      file=sys.stderr)
        print(f"  cup replay: {'PASS, list bar ' + str(doc['bar']) if doc['pass'] else 'fail, cups stay off the list'}"
              + (f"; cross-division ties pass at {doc['crossBar']}" if doc["crossPass"] else ""), file=sys.stderr)
        return doc

    try:
        cup_replay()
    except Exception as e:             # advisory: a replay fault must never stop the board
        CUP_LIST.update({"pass": False, "cross": False})
        print(f"::warning::cup replay failed ({type(e).__name__}: {e}); cups stay off the list", file=sys.stderr)

    dropped_unrated = 0
    unrated_named = []      # 10 Dec 2026: (league, the unrated side), so a spelling miss is seen (rule 6)
    # Unplayed fixtures dated before this build's window. openfootball keeps a
    # postponed match on its old date, so these are the games most likely to be
    # on tonight's card while the page shows nothing for them (26 Oct 2026:
    # Sevilla v Osasuna and PSG v Lyon sat on 25 Oct with no kick-off time).
    stale_unplayed = []
    for code, rows in fixtures.items():
        meta = E.LEAGUES[code]
        mu = league_mu.get(code, 1.35)
        for r in rows:
            if r["hg"] is not None:
                continue
            d = date.fromisoformat(r["date"])
            if not (start <= d <= end):
                if d < start:
                    stale_unplayed.append((code, r["date"], r.get("home"), r.get("away")))
                continue
            # In a cup, a side keeps its own division's rating and the two are
            # converted into a shared frame. Rating it "in the cup" would be
            # meaningless: a cup has no table to be average in.
            # A side whose division cannot be resolved has no rating anyway, so
            # fall back to the cup's own code rather than inventing a division.
            # team_block will mark it unrated and the row will say so.
            is_intl = meta.get("international")
            is_youth = meta.get("ageProxy")
            is_women = meta.get("women")
            h_src = cup_side(r["home"], code)[0] if meta.get("cup") else None
            a_src = cup_side(r["away"], code)[0] if meta.get("cup") else None
            h_league = h_src or code
            a_league = a_src or code
            if is_youth:
                # Only ever priced off the senior gap when that gap is wide
                # enough to trust despite being the wrong players — see
                # engine.age_power_gap. Anything closer, or either side
                # missing a senior rating altogether, comes back unrated and
                # is dropped by the no-data filter below rather than shown
                # on a guess.
                ratio, hsr, asr = E.age_power_gap(r["home"], r["away"], women=is_women)
                if ratio is not None and ratio >= E.AGE_POWER_RATIO:
                    hb, hr = international_block(E.senior_of(r["home"]), display_name=r["home"], women=is_women)
                    ab, ar = international_block(E.senior_of(r["away"]), display_name=r["away"], women=is_women)
                else:
                    hb, hr = unrated_international(r["home"])
                    ab, ar = unrated_international(r["away"])
            elif is_intl:
                hb, hr = international_block(r["home"], women=is_women)
                ab, ar = international_block(r["away"], women=is_women)
            else:
                on_shots = code in X.ACTIVE
                hb, hr = team_block(r["home"], h_league, on_shots)
                ab, ar = team_block(r["away"], a_league, on_shots)
            fh = E.form_factor(hb["form"])
            fa = E.form_factor(ab["form"])
            adj_h = hb["adj"] or {}
            adj_a = ab["adj"] or {}
            oh = hb["outFactors"] or [1.0, 1.0]
            oa = ab["outFactors"] or [1.0, 1.0]
            rh = {"att": hr["att"] * adj_h.get("att", 1.0) * oh[0],
                  "def": hr["def"] * adj_h.get("def", 1.0) * oh[1]}
            ra = {"att": ar["att"] * adj_a.get("att", 1.0) * oa[0],
                  "def": ar["def"] * adj_a.get("def", 1.0) * oa[1]}
            if is_intl:
                # No cross-competition transfer here — both sides are already
                # in international.json's own shared frame — and international
                # goes to a *lower* average than club football's ~1.35, which
                # is exactly why this needs its own mu rather than borrowing
                # a club one: fewer settled defences, more cagey qualifiers.
                intl_mu = E.INTERNATIONAL["mu"] if E.INTERNATIONAL else 1.2
                intl_ha = E.INTERNATIONAL["homeAdvantage"] if E.INTERNATIONAL else 1.2
                neutral = bool(r.get("neutral"))
                saved_h, saved_a = E.HOME_MULT.get(meta["tier"]), E.AWAY_MULT.get(meta["tier"])
                def intl_grid(adj_h=1.0, adj_a=1.0):
                    E.HOME_MULT[meta["tier"]] = 1.0 if neutral else intl_ha
                    E.AWAY_MULT[meta["tier"]] = 1.0 if neutral else 1.0 / intl_ha
                    try:
                        return E.match_probabilities(rh["att"], rh["def"], ra["att"], ra["def"],
                                                     intl_mu, tier=meta["tier"], form_h=fh, form_a=fa,
                                                     adj_h=adj_h, adj_a=adj_a)
                    finally:
                        E.HOME_MULT[meta["tier"]], E.AWAY_MULT[meta["tier"]] = saved_h, saved_a
                p = intl_grid()
                # FIFA world ranking (rankings.py): the points gap re-scores the
                # win pick, tested on 2026 internationals (-0.036 log loss,
                # p(worse) 0.00). Senior men's only: the women's and youth
                # sides are rated differently and were not tested.
                if not is_youth and not is_women:
                    fr_h, fr_a = RK.fifa_team(FIFA, r["home"]), RK.fifa_team(FIFA, r["away"])
                    hb["worldRank"] = fr_h[0] if fr_h else None
                    ab["worldRank"] = fr_a[0] if fr_a else None
                    trip = {"home": p["home"], "draw": p["draw"], "away": p["away"]}
                    pk = max(trip, key=trip.get)
                    if pk != "draw" and fr_h and fr_a:
                        fav, opp = (fr_h, fr_a) if pk == "home" else (fr_a, fr_h)
                        new = RK.adjust_fifa(trip[pk], fav, opp)
                        rest = 1 - trip[pk]
                        for k in trip:
                            p[k] = new if k == pk else (trip[k] * (1 - new) / rest if rest > 0 else 0.0)
                        p["confidence"] = max(p["home"], p["draw"], p["away"])
                        p["rankAdjusted"] = True
                        p["modelConfidence"] = trip[pk]
                        # The ranking moves the pick's probability and nothing
                        # else, which left the goals line on the unadjusted
                        # model: Burundi v Algeria (29 Sep 2026) showed Algeria
                        # at 79% over "1-1, 0.96-1.86", which is the model's 57%.
                        # So the goals are re-solved to agree with the row:
                        # the pick's expected goals scaled up and the other
                        # side's down by one factor until the grid gives the
                        # adjusted number. Only xG and the likeliest score
                        # change; the tested split, BTTS and over 2.5 stay.
                        g = solve_goals(intl_grid, pk, new)
                        if g:
                            p["xg_home"], p["xg_away"] = g["xg_home"], g["xg_away"]
                            p["likely_score"] = g["likely_score"]
            elif meta.get("cup"):
                s_h, s_a = E.tie_strengths(h_league, a_league, code)
                cup_mu = (league_mu.get(h_league, 1.35) + league_mu.get(a_league, 1.35)) / 2
                p = E.cup_match(rh, s_h, ra, s_a, cup_mu,
                                tier=meta["tier"], form_h=fh, form_a=fa,
                                frame_k=(E.CONTINENTAL_FRAME_K if E.continental(code) else None))
                if meta.get("afCup"):
                    p = E.cup_temper(p)     # domestic cups: the cup calibration (engine)
            else:
                lh_s, la_s = E.league_home(code)     # home-advantage.json, 1.0 when absent
                p = E.match_probabilities(rh["att"], rh["def"], ra["att"], ra["def"],
                                          mu, tier=meta["tier"], form_h=fh, form_a=fa,
                                          adj_h=lh_s, adj_a=la_s,
                                          cal=X.CALIBRATION if code in X.ACTIVE else None)

            if is_intl:
                # "Evidence" and Celtic's Law both describe things specific to
                # a domestic table (games played this season, a division
                # change) that a national team doesn't have. An unrated side
                # here means no history at all, not a thin one — closer to
                # the domestic "carryover" case than "current" or "mixed".
                evidence = "carryover"
                reasons = []
                for t in (hb, ab):
                    if t["unrated"]:
                        reasons.append(f"{t['name']} has no rating on file")
                if is_youth and not reasons:
                    reasons.append(
                        "priced off senior national team ratings, not actual U21 form — "
                        "shown only because the senior gap is wide enough to trust despite that")
                early = False
            else:
                evidence = "current" if min(hb["played"], ab["played"]) >= 6 else (
                    "mixed" if max(hb["played"], ab["played"]) > 0 else "carryover")

                # Celtic's Law: declared before kick-off, never after.
                #
                # Some fixtures are ones the model is structurally blind to, and it
                # is possible to say which in advance. Backtesting 2025/26: fixtures
                # where a side had changed division hit 47.2% against 50.4% for
                # settled ones, and 43.8% against 48.8% inside the first ten games.
                # The probability is not wrong so much as less trustworthy, so the
                # row is marked rather than hidden.
                #
                # Applied afterwards to whatever the model got wrong, this would
                # explain everything and predict nothing. The flag only counts
                # because it is set before the result is known.
                reasons = []
                # A continental tie between two leagues europe.json has fitted is
                # no longer priced off a guess. On the 2025-26 check season those
                # ties landed at or above the league tiers' own backtest rates
                # (70%+ quoted 77.6%, landed 77.1%), so demoting them a tier would
                # now understate them. Domestic cups, and any tie with a league
                # the fit never saw, still carry the flag.
                fitted_pair = (E.continental(code) and h_src in E.CONTINENTAL_FITTED
                               and a_src in E.CONTINENTAL_FITTED)
                if meta.get("cup") and h_src and a_src and h_src != a_src and not fitted_pair:
                    gap = abs(E.LEAGUES[h_src]["strength"] - E.LEAGUES[a_src]["strength"])
                    # Every API-Football wider league carries the same
                    # placeholder strength (0.5), whatever its level, so a
                    # third-division side looked level with a first-division
                    # one: the cup replay (8 Oct 2026) found such ties quoted
                    # 88-95% for the lower side and lost 0-7 and 4-4.
                    if gap > 0.05 or cup_placeholder(h_src, a_src):
                        reasons.append(
                            f"cup tie across divisions ({E.LEAGUES[h_src]['name']} v "
                            f"{E.LEAGUES[a_src]['name']}), priced entirely off league "
                            f"strength coefficients")
                for side, t in (("home", hb), ("away", ab)):
                    if t["unrated"]:
                        reasons.append(f"{t['name']} has no rating on file")
                    elif t.get("noPrior"):
                        reasons.append(no_prior_reason(t["name"], None, t["played"]))
                    elif t["carriedFrom"]:
                        moved = E.LEAGUES[t["carriedFrom"]]
                        # Same tier is a sideways move (English step 3 clubs are
                        # moved between its four leagues each summer for
                        # geography), not a promotion or relegation.
                        # In a cup the move is judged against the side's own
                        # division, not the cup's tier (22 Dec 2026).
                        into = E.LEAGUES[(h_src if side == "home" else a_src) or code]["tier"]
                        if moved["tier"] == into:
                            reasons.append(f"{t['name']} moved across from the {moved['name']}")
                        else:
                            updown = "up from" if moved["tier"] > into else "down from"
                            reasons.append(f"{t['name']} came {updown} the {moved['name']}")
                    src_code = t["carriedFrom"] or (h_src if side == "home" else a_src) or code
                    if src_code in partial_prior and not t["unrated"]:
                        n, exp, s_used = partial_prior[src_code]
                        reasons.append(f"{t['name']} is rated from a partial season "
                                       f"({n} of ~{exp} matches, {s_used})")
                    if t["adj"]:
                        reasons.append(f"{t['name']} carries a manual override")
                    if t["out"]:
                        n = len(t["out"])
                        big = [p["name"] for p in t["out"] if p["importance"] == "star"]
                        reasons.append(
                            f"{t['name']} {'is' if n == 1 else 'are'} missing {n} player{'' if n == 1 else 's'}"
                            + (f", including {', '.join(big)}" if big else ""))
                for sc in sorted({h_src or code, a_src or code}):
                    why_stale = stale_reason(sc, stale)
                    if why_stale:
                        reasons.append(why_stale)
                early = min(hb["played"], ab["played"]) < 10

            # "Unrated" was a display flag; it's a publish gate now. A
            # fixture where a side has genuinely nothing behind it — no
            # domestic table, no international rating, no senior-proxy gap
            # wide enough to trust — isn't a prediction, it's a coin flip
            # wearing a percentage sign. Better absent from the board than
            # shown and ignored, or worse, mistaken for a real read.
            unrated = hb["unrated"] or ab["unrated"]
            if unrated:
                dropped_unrated += 1
                unrated_named.extend((code, t["name"], _unrated_why.get((t["name"], code))) for t in (hb, ab) if t["unrated"])
                continue

            u21_side = bool(meta.get("cup") and not meta.get("u21") and any(
                E.LEAGUES.get(x, {}).get("u21") for x in (h_league, a_league)))
            by_day[r["date"]].append({
                "u21Side": u21_side,
                "league": code, "leagueName": meta["name"], "short": meta["short"],
                "country": meta["country"], "iso": meta["iso"],
                "tier": meta["tier"], "order": meta["order"], "round": r["round"],
                "cup": bool(meta.get("cup")),
                "date": r["date"], "time": r["time"],
                "kickoff": S.kickoff_utc(r, meta["iso"]),
                "home": hb, "away": ab,
                "p": {"h": round(p["home"], 4), "d": round(p["draw"], 4),
                      "a": round(p["away"], 4)},
                "xg": [round(p["xg_home"], 2), round(p["xg_away"], 2)],
                "btts": round(p["btts"], 4),
                "over25": round(p["over25"], 4),
                "score": list(p["likely_score"]),
                "confidence": round(p["confidence"], 4),
                "evidence": evidence,
                "unrated": unrated,
                "rankAdjusted": bool(p.get("rankAdjusted")),
                "modelConfidence": (round(p["modelConfidence"], 4) if p.get("modelConfidence") else None),
                **({"shots": True} if code in X.ACTIVE else {}),   # rated on shots as well as goals
                "celtic": ({"reasons": reasons, "early": early} if reasons else None),
            })

    if _cur_matched:
        print(cur_matched_line(_cur_matched), file=sys.stderr)
    if dropped_unrated:
        print(f"  {dropped_unrated} fixture(s) dropped: no rating on file for a side "
              f"(unrated is now a publish gate, not just a display flag)", file=sys.stderr)
        print(unrated_line(unrated_named), file=sys.stderr)
        why_line = unrated_why_line(unrated_named)
        if why_line:
            print(why_line, file=sys.stderr)
    if stale_unplayed:
        try:
            dead = stale_postponed(stale_unplayed, S.af_cached_fixtures(
                start - timedelta(days=STALE_DEAD_BACK), start + timedelta(days=STALE_DEAD_NEAR)))
        except Exception:                # a log line: never stop the board
            dead = {}
        try:
            rnd = stale_round_scored(stale_unplayed, fixtures)
        except Exception:
            rnd = {}
        print(stale_unplayed_line(stale_unplayed, start, dead, rnd), file=sys.stderr)

    # Backstop against the same fixture arriving from two competitions or two
    # sources. Keyed on the teams and the date, so a genuine two-legged tie on
    # different days still shows both legs.
    for d in by_day:
        seen, unique = set(), []
        for g in by_day[d]:
            key = (g["home"]["name"], g["away"]["name"])
            if key in seen:
                continue
            seen.add(key)
            unique.append(g)
        by_day[d] = unique

    # Bookmaker prices, beside the model's number. Value is only flagged if
    # odds.py's weekly backtest says the model beats the closing price; see
    # the docstring there for why it is gated rather than trusted.
    odds_meta = {"gate": False, "verdict": None, "source": "football-data.co.uk"}
    if not args.no_odds:
        import odds as O
        olog = []
        try:
            rep = O.refresh_report(log=olog)
            if rep:
                odds_meta.update(gate=bool(rep.get("valueGate")), verdict=rep.get("verdict"),
                                 seasons=rep.get("seasons"))
            live = O.fetch_live(log=olog)
            everything = [g for d in by_day for g in by_day[d]]
            keyed = {(g["league"], g["date"], g["home"]["name"], g["away"]["name"]): g
                     for g in everything}
            joined = O.match(live, [(k, *k) for k in keyed])
            for k, r in joined.items():
                g = keyed[k]
                mp = [g["p"]["h"], g["p"]["d"], g["p"]["a"]]
                g["market"] = O.market_block(r, mp)
                pick = max(range(3), key=lambda i: mp[i])
                if (odds_meta["gate"] and mp[pick] >= O.PICK_MIN and not g["celtic"]
                        and not g["unrated"] and g["market"]["ev"][pick] >= O.EDGE):
                    g["value"] = {"side": "hda"[pick], "ev": g["market"]["ev"][pick],
                                  "price": g["market"]["best"][pick]}
            print(f"odds: {len(live)} priced, {len(joined)} matched to fixtures, "
                  f"value gate {'open' if odds_meta['gate'] else 'closed'}", file=sys.stderr)
        except Exception as e:
            olog.append(f"odds failed: {e}")
        # 22 Oct 2026: API-Football prices for every fixture football-data.co.uk
        # did not price (see odds.af_odds_day). Display only; no value tag.
        try:
            rest = [g for d in by_day for g in by_day[d] if not g.get("market")]
            if rest:
                def _ko(g):
                    try:
                        return datetime.fromisoformat(g["kickoff"].replace("Z", "+00:00")) if g.get("kickoff") else None
                    except ValueError:
                        return None
                days = {date.fromisoformat(g["date"]) + timedelta(days=o) for g in rest for o in (-1, 0, 1)}
                days = {x for x in days if x >= date.today() - timedelta(days=1)}
                prices = O.af_prices({x for x in days if x <= date.today() + timedelta(days=4)}, log=olog)
                idx = O.af_fixture_index(days)
                keys = {id(g): g for g in rest}
                other = []
                hit = O.match_af([(k, _ko(g), g["date"], g["home"]["name"], g["away"]["name"], g.get("league"))
                                  for k, g in keys.items()], idx, refused=other)
                n = 0
                for k, fid in hit.items():
                    row = prices.get(fid)
                    if not row:
                        continue
                    g = keys[k]
                    mp = [g["p"]["h"], g["p"]["d"], g["p"]["a"]]
                    g["market"] = dict(O.market_block(row, mp), src="API-Football", books=row["books"])
                    n += 1
                odds_meta["afPriced"] = n
                odds_meta["afOtherComp"] = len(other)
                print(f"odds: API-Football priced {n} more of {len(rest)} fixtures "
                      f"({len(prices)} prices on file, {len(hit)} fixtures matched, "
                      f"{len(other)} left unmatched rather than take another competition's fixture)", file=sys.stderr)
                if other:
                    # 17 Dec 2026 (claude/af-match-league-guard-2026-12-17.md): named, so a
                    # guard refusing a real match (a league id or country spelt another way) shows
                    print("  ODDS another competition's fixture refused: " + "; ".join(
                        f"{keys[k]['league']} {keys[k]['home']['name']} v {keys[k]['away']['name']}"
                        for k in other[:8]) + (f" (+{len(other) - 8})" if len(other) > 8 else ""), file=sys.stderr)
        except Exception as e:
            olog.append(f"API-Football odds failed: {type(e).__name__}: {e}")
        for line in olog[:8]:
            print(f"  ODDS {line}", file=sys.stderr)

    days = []
    agree_prices = AG.prices(os.path.dirname(os.path.abspath(__file__)))
    # 30 Dec 2026 (Douglas: "Yes, all four"): a league game with a bookmakers' price is
    # published at the learning loop's rating (learn.rate3); the model's own number stays
    # under `model`, and everything that weighs the model against a price reads that.
    learnt = LN.load()
    n_rated = sum(1 for d in by_day for g in by_day[d] if AG.rate_football(g, learnt).get("rated"))
    print(f"football: {n_rated} league game(s) rated from the bookmakers' price by the learning loop", file=sys.stderr)
    for d in sorted(by_day):
        # Every fixture of the day, most one-sided first. A fixture with an
        # unrated side can look confident purely because the placeholder rating
        # flatters the other team, so those rank after every rated one.
        games = sorted(by_day[d], key=lambda g: (g["unrated"], -g["confidence"]))
        for i, g in enumerate(games, 1):
            g["rank"] = i
            g["list"] = list_eligible(g)
            g["why"] = list_reason(g)
            g["reserve"] = list_reserve(g)
            # 30 Dec 2026: the list takes a pick the model and the bookmakers both rate 80%+ (agree.py)
            # the model's half is read on the model's own number, and only for the pick published
            g["own"] = AG.model_conf(g) >= AG.MODEL_MIN - 1e-9 and list_reason({**g, "p": LN.model_p3(g)}, AG.MODEL_MIN) is None
            AG.football(g, agree_prices)
            g["accuracy"] = accuracy_for(g["confidence"], E.LEAGUES[g["league"]].get("international"),
                                         g.get("rankAdjusted"), g["league"])
        days.append({"date": d, "count": len(games), "games": games})

    payload = {
        "generated": __import__("datetime").datetime.now().isoformat(timespec="seconds"),
        "season": SEASON,
        "window": {"from": start.isoformat(), "to": end.isoformat()},
        "topPerDay": args.top,
        "leagues": [{"code": c, **E.LEAGUES[c],
                     "haveFixtures": c in fixtures,
                     "haveHistory": c in prior_ratings} for c in CODES],
        "missing": sorted(missing),
        # whether the day's fixtures were all fetched (daylist.py coverage)
        "health": {"apiFootball": {"calls": S.AF_USAGE["calls"], "spent": bool(S._AF_SPENT[0]),
                                   "daysMissing": S.af_days_missing(start, end),
                                   "plan": af_plan, "planWarnings": af_plan_warn},
                   "missingFeeds": len(missing)},
        "odds": odds_meta,
        # 10 Nov 2026: the Edge flag's legs as accumulators on the football-data
        # seasons (tools/card_legs_history.py edgeAccas), for the Bets tab
        "edgeTested": edge_tested(),
        "list": {"min": LIST_MIN["league"], "minIntl": LIST_MIN["intl"], "minShots": LIST_MIN_SHOTS if X.ACTIVE else None, "shots": sorted(X.ACTIVE), "backtest": LIST_BACKTEST,
                 "agree": {"model": AG.MODEL_MIN, "book": AG.BOOK_MIN, "odds": round(AG.MAX_ODDS, 4)} if AG.ON else None},
        "days": days,
        "model": {
            "blendK": E.BLEND_K, "formCap": E.FORM_MAX, "rho": E.RHO, "temperature": E.TEMPERATURE,
            "homeMult": E.HOME_MULT, "awayMult": E.AWAY_MULT,
        },
    }

    here = os.path.dirname(os.path.abspath(__file__))

    # 10 Nov 2026: the green edge flag (groupings.edge_flag), from the prices
    # the rows already carry. Display only; archived so it can be graded.
    try:
        import groupings as GR
        for d in days:
            for g in d["games"]:
                g["edge"] = GR.edge_flag(g)
    except Exception as e:
        print(f"edge flag skipped: {type(e).__name__}: {e}", file=sys.stderr)

    # 27 Nov 2026: two-legged ties and play-off series (tie_marks), display only
    try:
        n_tie = tie_marks([g for d in days for g in d["games"]],
                          {c: list(fixtures.get(c, [])) + season_so_far.get(c, []) for c in fixtures})
        print(f"tie legs marked: {n_tie}", file=sys.stderr)
    except Exception as e:
        print(f"tie marks skipped: {type(e).__name__}: {e}", file=sys.stderr)

    # Archive what was predicted, so score.py can grade it once results land.
    # Without this the site can never say how it is actually doing.
    pred_dir = os.path.join(here, "predictions")
    os.makedirs(pred_dir, exist_ok=True)
    flat = [{"league": g["league"], "date": g["date"],
             "home": g["home"]["name"], "away": g["away"]["name"],
             "p": g["p"], "xg": g["xg"], "score": g["score"],
             "btts": g["btts"], "over25": g["over25"],
             "confidence": g["confidence"], "celtic": bool(g["celtic"]),
             "unrated": g["unrated"], **({"shots": True} if g.get("shots") else {}),
             # fixed at publication, so the list is graded on what it said
             "list": g["list"], "reserve": g["reserve"], "own": g["own"], "why": g.get("why"),
             # the learning loop's rating and what the model alone said, the reserve's
             # and the slips' marks (agree.py), 30 Dec 2026
             **{k: g[k] for k in ("model", "rated", "clean", "doubt") if g.get(k)},
             # archived so the prices a reader saw can be graded later
             "market": g.get("market"), "value": g.get("value"), "edge": g.get("edge"),
             # the tested rate shown on the row, so daylist.py can order a
             # pinned pick as the page did (28 Oct 2026: a started football
             # pick sorted last for want of it)
             "accuracy": g.get("accuracy"),
             "kickoff": g.get("kickoff")}
            for d in days for g in d["games"]]
    archive_predictions(os.path.join(pred_dir, f"{start.isoformat()}.json"), flat)

    out = args.out or os.path.join(here, "data.json")
    with open(out, "w") as f:
        json.dump(payload, f, separators=(",", ":"))
    # Emit a JS shim so index.html opens straight off the filesystem; a bare
    # fetch() of data.json is blocked by CORS on file:// URLs.
    # The live record, if score.py has run. Until 26 Oct 2026 the whole of
    # record.json (3.7 MB, every graded fixture) was inlined into the page and
    # read before first paint, though only "How it went" needs it. Now the
    # page carries a few KB of summary (record_summary) and the full record
    # goes to record-data.js, which the page loads the first time a view asks.
    record = load_json_or_none(os.path.join(here, "record.json"))
    summary = record_summary(record,
                             load_json_or_none(os.path.join(here, "sports-record.json")),
                             load_json_or_none(os.path.join(here, "tennis-record.json")), off=left_off_page(here))

    blob = json.dumps(payload, separators=(",", ":"))
    sum_blob = json.dumps(summary, separators=(",", ":")) if summary else "null"
    # 10 Nov 2026: where to trust the model, every sport by confidence band
    # (trustmap.py), shown in How it went, so it rides in the on-demand
    # record file rather than first paint. A tally of the record, never a fit;
    # record.json itself is not changed.
    if record:
        try:
            import trustmap
            record = dict(record, trust=trustmap.grid())
        except Exception as e:
            print(f"trust map skipped: {type(e).__name__}: {e}", file=sys.stderr)
    rec_blob = json.dumps(record, separators=(",", ":")) if record else "null"
    with open(os.path.join(here, "data.js"), "w") as f:
        f.write("window.__FIXTURE_DATA__=" + blob + ";window.__RECORD_SUMMARY__=" + sum_blob + ";")
    with open(os.path.join(here, "record-data.js"), "w") as f:
        f.write("window.__RECORD__=" + rec_blob + ";")

    # And emit a fully self-contained single file. Two files is one file too
    # many the moment anyone emails it, drops it in a preview pane, or opens it
    # somewhere the sibling script cannot be fetched. (The record is the one
    # exception since 26 Oct 2026: it is fetched on demand like the sports and
    # tennis files, so the page is a few KB of summary, not megabytes.)
    tpl_path = os.path.join(here, "index.html")
    if os.path.exists(tpl_path):
        tpl = open(tpl_path).read()
        inline = ('<script>window.__FIXTURE_DATA__=' + blob.replace("</", "<\\/")
                  + ';window.__RECORD_SUMMARY__=' + sum_blob.replace("</", "<\\/") + ';</script>')
        html = tpl.replace('<script src="data.js"></script>', inline)
        with open(os.path.join(here, "dashboard.html"), "w") as f:
            f.write(html)
    total = sum(d["count"] for d in days)
    print(f"wrote {out}: {total} fixtures across {len(days)} days", file=sys.stderr)



STALE_SHOW = 12       # rows named in the warning
STALE_OLD_DAYS = 180  # older than this: most likely a past season's leftover


# 16 Dec 2026: the warning named Czech, Scottish and Dutch rows every build
# (Zlín v Plzeň, Celtic v Hibernian, Saint Johnstone v Rangers) and sessions
# chased each as a possible missing result; Zlín v Plzeň was postponed (the
# Chance Liga's listing: "Reporté"). API-Football's cached day files carry the
# status, so a row it lists postponed, cancelled, abandoned or suspended
# (sources.AF_DEAD) within STALE_DEAD_NEAR days of the row's date says so.
# Log only, no call: the day files are the ones the build has already read.
STALE_DEAD_BACK = 60   # days before the window the cached files are read for
STALE_DEAD_NEAR = 3    # days either side of the row's date
STALE_GENERIC = {"fc", "fk", "sk", "cf", "ac", "afc", "sc", "cd", "club", "united", "city",
                 "real", "sporting", "athletic", "de", "the", "and", "1905"}


def _stale_tokens(name):
    return {t for t in S._norm(name or "").split() if len(t) >= 4 and t not in STALE_GENERIC}


def stale_postponed(rows, fixtures):
    """{(league, date, home, away): status} for the stale rows API-Football's
    cached fixtures list as postponed or worse: same pair, home and away each
    sharing a distinctive word with the board's name, within STALE_DEAD_NEAR
    days. A pair listed both dead and played (a re-arranged game) is not marked."""
    by_day = defaultdict(list)
    for f in fixtures:
        when = ((f.get("fixture") or {}).get("date") or "")[:10]
        st = ((f.get("fixture") or {}).get("status") or {}).get("short")
        tm = f.get("teams") or {}
        h, a = ((tm.get("home") or {}).get("name"), (tm.get("away") or {}).get("name"))
        if when and h and a:
            by_day[when].append((st, _stale_tokens(h), _stale_tokens(a)))
    out = {}
    for row in rows:
        code, d, home, away = row
        th, ta = _stale_tokens(home), _stale_tokens(away)
        if not th or not ta:
            continue
        try:
            d0 = date.fromisoformat(d)
        except (TypeError, ValueError):
            continue
        seen = set()
        for k in range(-STALE_DEAD_NEAR, STALE_DEAD_NEAR + 1):
            for st, fh, fa in by_day.get((d0 + timedelta(days=k)).isoformat(), []):
                if th & fh and ta & fa:
                    seen.add(st)
        dead = seen & S.AF_DEAD
        if dead and not (seen & S.AF_PLAYED):
            out[row] = sorted(dead)[0]
    return out


# 19 Dec 2026: Celtic v Hibernian (13 Dec) and Saint Johnstone v Rangers
# (12 Dec) were still named on every build with no API-Football status, and a
# session chased them again; their league's other games on those days were
# scored (Hearts 3-0 Motherwell, Falkirk 0-0 Aberdeen), so the source read the
# round and this game was not played. A stale row with STALE_ROUND_MIN or more
# scored games in its own league within STALE_ROUND_NEAR days says so; a row
# whose round is unscored (Romania's 18 Dec games, read from football-data a
# day or two late) stays unmarked, as it may be a missing result. Log only.
STALE_ROUND_NEAR = 1
STALE_ROUND_MIN = 2


def stale_round_scored(rows, fixtures):
    """{(league, date, home, away): scored games beside it} for the stale rows
    whose league has STALE_ROUND_MIN+ scored games within STALE_ROUND_NEAR days."""
    scored = defaultdict(lambda: defaultdict(int))
    for code, frows in (fixtures or {}).items():
        for r in frows:
            if r.get("hg") is not None and r.get("date"):
                scored[code][r["date"]] += 1
    out = {}
    for row in rows:
        code, d = row[0], row[1]
        try:
            d0 = date.fromisoformat(d)
        except (TypeError, ValueError):
            continue
        n = sum(scored[code].get((d0 + timedelta(days=k)).isoformat(), 0)
                for k in range(-STALE_ROUND_NEAR, STALE_ROUND_NEAR + 1))
        if n >= STALE_ROUND_MIN:
            out[row] = n
    return out


def stale_unplayed_line(rows, start, dead=None, round_scored=None):
    """The warning for unplayed fixtures dated before the window, newest first
    (26 Nov 2026: it named the first 12 in league order, so two 2024 and 2025
    Australian and Belarusian leftovers took places while this month's
    postponements, Shakhtar v Livyi Bereh among them, went unnamed). Rows over
    STALE_OLD_DAYS before the window are counted apart; every row is counted."""
    rows = sorted(rows, key=lambda r: r[1], reverse=True)
    cut = (start - timedelta(days=STALE_OLD_DAYS)).isoformat()
    recent = [r for r in rows if r[1] >= cut]
    # 4 Dec 2026: rows outside the API-Football wider set (af.*), the core
    # leagues, cups and internationals, are named first. On the 4 Dec 01:12 UTC build the one core game, Shakhtar v
    # Livyi Bereh (ukr.1, 20 Nov), sat eighth behind Surinamese, Trinidadian
    # and Cameroonian rows the Card can never take.
    core = [r for r in recent if not str(r[0]).startswith("af.")]
    recent = core + [r for r in recent if str(r[0]).startswith("af.")]
    old = len(rows) - len(recent)
    dead = dead or {}
    rnd = {r: n for r, n in (round_scored or {}).items() if r not in dead}

    def mark(r):
        if r in dead:
            return f" ({dead[r]} at API-Football)"
        if r in rnd:
            return " (round scored without it: likely postponed)"
        return ""
    named = "; ".join(f"{c} {d} {h} v {a}" + mark((c, d, h, a))
                      for c, d, h, a in recent[:STALE_SHOW])
    more = len(recent) - min(len(recent), STALE_SHOW)
    tail = (f"; and {more} more" if more else "") + (
        f"; {old} more dated over {STALE_OLD_DAYS} days back (most likely a past season's file)" if old else "")
    return (f"::warning::{len(rows)} unplayed fixture(s) dated before {start} "
            f"are not on the board ({len(core)} outside the wider af.* leagues, named first); "
            + (f"{len(dead)} listed postponed or off by API-Football; " if dead else "")
            + (f"{len(rnd)} with their round scored around them; " if rnd else "")
            + f"the source may hold a postponed date: "
            + (named or "none recent") + tail)

if __name__ == "__main__":
    main()
