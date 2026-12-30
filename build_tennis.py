#!/usr/bin/env python3
"""
Pulls this week's ATP and WTA fixtures and prices them off tennis.json's Elo
ratings (see tune_tennis.py). Same shape of pipeline as build.py, run
separately because tennis isn't a competition among the football ones — it's
a different sport with a different unit of prediction (a player, not a club)
and no draw to price around.

    python3 build_tennis.py                 this week, today onward
    python3 build_tennis.py --from 2026-09-22 --days 7

What's tested and what isn't
-----------------------------
Player-name matching (match_player, below) is tested against the real
tennis.json ratings pool, including genuine ambiguous cases this project's
own data throws up — Z. Zhang could be Ze Zhang or Zhizhen Zhang; K.
Pliskova has actual twin sisters (Karolina and Kristyna) both active. It
refuses rather than guesses on any of those, the same contract as
sources.match_team for clubs.

The Elo pricing math (price_match) is the exact formula tune_tennis.py
validated — same blend, same win-probability curve, nothing new introduced
here that wasn't already checked against real 2026 results.

What is NOT tested: the shape of ESPN's tennis scoreboard response.
Every other ESPN integration in this project follows soccer's team-based
schema (home/away "competitors", each a "team"). Tennis is two individual
athletes, not two teams, and ESPN's schema for that has never been seen by
this build — the sandbox this was written in cannot reach espn.com. _row()
below is written defensively (try several plausible field paths, return
None rather than crash on anything unexpected) precisely because of that,
and the whole fetch is wrapped so a bad guess produces "no fixtures today",
never a broken build. Run with --probe first and read what actually comes
back before trusting any of it.

Standard library only, like the rest of the project.
"""
import argparse, json, os, re, sys, time, unicodedata, urllib.error, urllib.request
import rankings as RK
import tune_tennis as TT
import agree as AG
from datetime import date, datetime, timedelta, timezone
try:
    from zoneinfo import ZoneInfo
except ImportError:  # the local Python 3.7 Mac
    ZoneInfo = None


def time_placeholder(d, t):
    """True when ESPN's time is its stand-in, exactly midnight in New York,
    meaning the order of play is not out and the day itself is unconfirmed."""
    if not d or not t or ZoneInfo is None: return False
    try:
        utc = datetime.strptime(f"{d}T{t}", "%Y-%m-%dT%H:%M").replace(tzinfo=timezone.utc)
    except ValueError:
        return False
    ny = utc.astimezone(ZoneInfo("America/New_York"))
    return ny.hour == 0 and ny.minute == 0

HERE = os.path.dirname(os.path.abspath(__file__))
# Every priced match, archived so score_tennis.py can grade it once played.
PRED_DIR = os.path.join(HERE, "predictions-tennis")

ESPN_HOSTS = ["https://site.api.espn.com", "https://site.web.api.espn.com"]
# Soccer's path is /sports/soccer/{league-slug}/scoreboard. Tennis's sport
# slug is presumably "tennis", but where soccer has one continuous league
# feed per competition, tennis tournaments start and stop — there may be no
# single "atp"/"wta" feed that always has something behind it the way
# eng.1 always does. Tried here because it's the natural guess by analogy;
# unconfirmed.
ESPN_PATH = "/apis/site/v2/sports/tennis/{tour}/scoreboard?dates={d}&limit=400"
ESPN_HEADERS = {
    # Copied verbatim from sources.py's ESPN_HEADERS, which is the one
    # actually proven to work against ESPN — a genuine Chrome UA plus the
    # Accept/Accept-Language headers, not just a UA string on its own. The
    # earlier version of this file used a placeholder UA and nothing else,
    # which is almost certainly why ESPN returned 403 rather than data: it
    # read as a bot, correctly.
    "User-Agent": ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                   "AppleWebKit/537.36 (KHTML, like Gecko) "
                   "Chrome/126.0.0.0 Safari/537.36"),
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "en-GB,en;q=0.9",
    "Referer": "https://www.espn.com/tennis/scoreboard",
    "Origin": "https://www.espn.com",
}
TOUR_SLUGS = {"atp": ["atp"], "wta": ["wta"]}   # unverified — see module docstring

# SURFACE_MAP removed: ESPN's tennis feed carries no surface field at all
# (confirmed against a real response), so there was never anything to map —
# see the "Hard" fallback and its comment in _matches_from_event below.


# ---------------------------------------------------------------------------
# player-name matching — tested, see module docstring
# ---------------------------------------------------------------------------

def _strip_accents(s):
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


def _normalize(s):
    s = _strip_accents(s).lower()
    s = re.sub(r"[.\-']", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def build_index(ratings_pool):
    by_full, by_initial_last = {}, {}
    for name in ratings_pool:
        norm = _normalize(name)
        by_full[norm] = name
        parts = norm.split()
        if len(parts) >= 2:
            by_initial_last.setdefault((parts[0][0], parts[-1]), set()).add(name)
            # the same words in any order: ESPN writes Chinese names family
            # name first ("Shang Juncheng"), the archive given name first
            # (7 Oct 2026: 15 such players a week went unpriced). Kept only
            # where one rated player has that set of words.
            by_initial_last.setdefault(("words", frozenset(parts)), set()).add(name)
            # 10 Dec 2026: the name with its spaces taken out ("Oconnell" in the
            # archive, "O'Connell" on ESPN; "Xin Yu Wang" v "Wang Xinyu"), and
            # each word, for the double-surname reading in match_player
            by_initial_last.setdefault(("nospace", "".join(parts)), set()).add(name)
            for w in set(parts):
                by_initial_last.setdefault(("word", w), set()).add(name)
    return by_full, by_initial_last


def match_player(raw_name, by_full, by_initial_last):
    """Exact normalized name first. Falls back to ESPN's common "F. Last"
    scoreboard abbreviation ONLY when exactly one rated player shares that
    first-initial + last-token pair. Any ambiguity, or no match at all,
    returns None — never a guess."""
    norm = _normalize(raw_name)
    if norm in by_full:
        return by_full[norm]
    parts = norm.split()
    if len(parts) >= 2:
        cands = by_initial_last.get((parts[0][0], parts[-1]))
        if cands and len(cands) == 1:
            return next(iter(cands))
        cands = by_initial_last.get(("words", frozenset(parts)))
        if cands and len(cands) == 1:
            return next(iter(cands))
        # 10 Dec 2026 (build_tennis.py --unrated-report): Christopher O'Connell,
        # Wang Xinyu, Daniel Merida, Irene Burillo and others went unrated for
        # months, their matches off the board and their results unapplied.
        # The spaces taken out, read in the given order and with the family
        # name moved either end; then a double surname, one name's words all
        # in the other's (Daniel Merida / Daniel Merida Aguilar, Iva Primorac
        # Pavicic / Iva Primorac). One rated player only, as above.
        for key in {"".join(parts), "".join(parts[1:] + parts[:1]), "".join(parts[-1:] + parts[:-1])}:
            cands = by_initial_last.get(("nospace", key))
            if cands and len(cands) == 1:
                return next(iter(cands))
        hit = _double_surname(parts, by_initial_last)
        if hit:
            return hit
    return None


def _double_surname(parts, idx):
    """The one rated player whose words hold all of `parts`, or all of whose
    words `parts` holds, sharing the first name unless the shorter name has
    three words or more (ESPN's "Aran Teixido Garcia" for the archive's
    "Maria Aran Teixido Garcia"), the two names one word apart. None when
    there is none or more than one."""
    words = set(parts)
    sets = [idx.get(("word", w)) or set() for w in words]
    near = set()
    for name in (set.intersection(*sets) if sets and all(sets) else set()):  # rated name holds every ESPN word
        if len(set(_normalize(name).split())) == len(words) + 1:       # one word more, never two
            near.add(name)
    for w in words:                                                          # ESPN name holds every rated word
        for name in idx.get(("word", w)) or set():
            rp = set(_normalize(name).split())
            if 2 <= len(rp) == len(words) - 1 and rp <= words:
                near.add(name)
    # every reading counts towards the one-player test; the first name decides only then
    if len(near) != 1:
        return None
    name = next(iter(near))
    rp = _normalize(name).split()
    return name if rp[0] == parts[0] or min(len(rp), len(parts)) >= 3 else None


# ---------------------------------------------------------------------------
# Elo pricing — the exact formula tune_tennis.py validated, unchanged
# ---------------------------------------------------------------------------

def price_match(rating_a, rating_b, surface, surface_weight):
    """rating_a/b: the {"overall":..., "surface_Hard":..., ...} dict from
    tennis.json. Returns P(a wins). Missing surface rating (a player with no
    matches on this surface yet) falls back to their overall rating for that
    term, rather than a fabricated 1500 — a new-to-surface player is not the
    same as an unrated one."""
    oa, ob = rating_a["overall"], rating_b["overall"]
    sa = rating_a.get(f"surface_{surface}", oa)
    sb = rating_b.get(f"surface_{surface}", ob)
    ba = (1 - surface_weight) * oa + surface_weight * sa
    bb = (1 - surface_weight) * ob + surface_weight * sb
    return 1.0 / (1.0 + 10 ** ((bb - ba) / 400.0))


# Men's Grand Slam main draws are best of five; every other singles match here
# is best of three, which is what the ratings are fitted on. A longer match
# gives the better player more room, so the favourite's chance goes up (26 Dec
# 2026). No constant is fitted: the chance of a set is read back out of the
# best-of-three number and played over five. On the archive, against the live
# number (tools/tennis_best_of_five.py): 2023 -0.0102 log loss (522 matches),
# 2024 -0.0152 (520), 2025 -0.0087 (516), 2026 -0.0075 (250), p(worse) 0.00,
# 0.00, 0.00, 0.08. claude/near-certain-2026-12-26.md.
BEST_OF_FIVE = ("australian open", "roland garros", "french open", "wimbledon", "us open")


def best_of_five(tour, tournament, round_name):
    """True for a men's singles main-draw match at a Grand Slam."""
    return (tour.upper() == "ATP" and "qualif" not in (round_name or "").lower()
            and (tournament or "").strip().lower() in BEST_OF_FIVE)


def five_from_three(p):
    """A best-of-three chance as the best-of-five chance of the same player."""
    if not 0.0 < p < 1.0:
        return p
    lo, hi = 0.0, 1.0
    for _ in range(50):
        s = (lo + hi) / 2
        if s * s * (3 - 2 * s) < p:
            lo = s
        else:
            hi = s
    s = (lo + hi) / 2
    return s ** 3 * (1 + 3 * (1 - s) + 6 * (1 - s) ** 2)


# How far each probability is pulled back toward a coin flip, per tour.
# Was a flat 0.8 judgement call. Tested 27 Sep 2026 on the tour-level archive
# (main draw, both players 10+ matches): shrink chosen on 2025, checked on 2026
# against 0.8, paired bootstrap, tune.py gates plus the honesty guard (the
# quoted-minus-landed gap at 65%+ may not widen). ATP 0.9: -0.0023 log loss,
# p(worse) 0.03, gap 5.0 -> 1.5 pts. WTA 0.95: -0.0034, p(worse) 0.04, gap
# 5.7 -> 1.5 pts. 0.8 was under-quoting: its 75% calls landed 85%.
# WTA 1.0 (no shrink), 24 Nov 2026: still under-quoting, live 28 days 244 of
# 349 v 229.9 quoted. Fit on 2025 (n=2,674, 0.95 -> 1.0 -0.0010, p(worse)
# 0.010), checked on 2026 (n=1,286, -0.0018, p(worse) 0.001); every 2026 band
# lands above its quote. claude/tennis-wta-shrink-2026-11-24.md.
CONFIDENCE_SHRINK = {"atp": 0.9, "wta": 1.0}
ATP_RANK_LAYER = False

# The Daily List. Same archive and filter, the shrink above. The shared rule
# (sports.list_threshold): the lowest confidence at which calls landed 75%+
# in every test window with 30+ such calls. Both tours: 70%, where ATP landed
# 79.1% (673) in 2025 and 78.1% (320) in 2026, WTA 78.1% (661) and 80.2%
# (384). The archive is main draw only, so qualifying rounds (thin ratings,
# and not what was tested) never make the list.
#
# Raised 29 Sep 2026 with every sport to the 80% target (sports.LIST_MIN_HIT):
# 80% on both tours, where 2026 landed ATP 89.1% (92), WTA 87.0% (138), ATP
# with ranking 85.6% (118). 75% passes on 2026 too (81.0%, 81.0%, 83.2%) but
# the 2025 bands at that level are not on file, so the list takes the level
# both windows are well clear of rather than one only 2026 can vouch for.
# 7 Oct 2026: tennis.json now rates from the qualifying, Challenger and ITF
# files too (tune_tennis.EXTRA), tested on the same tour-level matches as
# before: 2026 log loss ATP 0.6241 -> 0.6055, WTA 0.6115 -> 0.5983, both
# p(worse) 0.00. Re-read with tools/tennis_bands.py: 75% lands 83.0% / 83.5%
# (ATP, 2025 / 2026, 499 / 243 calls) and 84.8% / 89.9% (WTA, 415 / 227), so
# 75% passes the 80% rule in both windows on both tours. WTA would pass at
# 70% too (81.4% / 83.2%), but only just; the list takes 75% on both.
# 6 Nov 2026: ATP to 80% (claude/tennis-list-own-band-2026-11-06.md). The 80%
# rule is about the calls admitted, and the ATP 75-80% band on its own landed
# 75.5% (2025, 237) and 77.7% (2026, 112), under 80% in both walk-forward windows
# (tools/tennis_bands.py); ATP at 80%+ landed 89.7% / 88.5%. WTA's own band
# passes (81.8% / 88.4%), so it stays at 75%.
# 26 Dec 2026, Douglas: "The daily list has to be near guaranteed winners": both
# tours to 85%, the level that landed nine in ten in both archive years (ATP
# 91.2% of 136 and 95.2% of 63, WTA 92.3% of 130 and 91.6% of 83).
# claude/near-certain-2026-12-26.md.
# 26 Dec 2026, with match dominance in the ratings (tune_tennis.DOMINANCE): the
# men's bar to 88%. On 2023-25 the women's 85%+ calls landed 90% and the men's
# 90%, but the men's best of three only 87%; at 88%+ the men land 92%. On 2026,
# never used to choose it: men 88%+ 108 of 116, women 85%+ 393 of 432.
LIST_MIN = {"ATP": 0.88, "WTA": 0.85, "ATP_RANKED": 0.88}
# 15 Oct 2026, at Douglas's request: tennis is off the Daily List. Live List
# picks won 39 of 51 against 42.1 expected from their quotes: WTA 18 of 27
# (mean quote 83%, 22.3 expected), ATP 21 of 24 (19.8 expected). A higher bar
# does not fix it: every graded tennis call at 85%+ won 22 of 27 (81.5%) at a
# mean quote of 89%, and 90%+ gives 9 calls in three weeks. The backtest bands
# overstate live tennis, so no bar can be vouched for. Calls from 62% stay in
# the reserve, graded on their own. LIST_MIN is kept for when a tour is
# reopened on new evidence.
# 28 Oct 2026, Douglas: back on, both tours. The 15 Oct shortfall was 1.1
# standard errors (39 of 51 v 42.1), and at the bar itself the picks were on
# quote: 75%+ before 15 Oct landed 61 of 75 (81%, quoted 83%, z -0.3); since,
# in the reserve, 78 of 88 (89%: ATP 26 of 28, WTA 52 of 60). Whole record
# 139 of 163 (85%), above the 80% rule. Review at 300 graded list picks. The
# rule for taking a sport off (claude/daily-list-order-review-2026-10-28.md):
# under quote by two standard errors or more on 50+ picks at the bar.
LIST_ON = {"ATP": True, "WTA": True}
LIST_MIN_MATCHES = 10
LIST_BACKTEST = {"ATP": {"2025": [0.8297, 499], "2026": [0.8354, 243]},
                 "WTA": {"2025": [0.8482, 415], "2026": [0.8987, 227]}}
# ATP with the world ranking applied: how calls at each level landed in 2026.
ACCURACY_BANDS_ATP_RANKED = [{"from": 0.55, "hit": 0.6938, "n": 921, "quoted": 0.6796}, {"from": 0.6, "hit": 0.7328, "n": 670, "quoted": 0.7183}, {"from": 0.65, "hit": 0.7688, "n": 519, "quoted": 0.746}, {"from": 0.7, "hit": 0.7867, "n": 347, "quoted": 0.7811}, {"from": 0.75, "hit": 0.8316, "n": 196, "quoted": 0.8256}, {"from": 0.8, "hit": 0.8559, "n": 118, "quoted": 0.8607}, {"from": 0.85, "hit": 0.9194, "n": 62, "quoted": 0.8938}]
# How calls at each level landed in 2026 (never fitted on), for every row.
# How calls at each level landed in 2026 (never used to choose anything), rated with the wider pool (tools/tennis_bands.py, 7 Oct 2026).
ACCURACY_BANDS = {"ATP": [{"from": 0.55, "hit": 0.7039, "n": 1111, "quoted": 0.679}, {"from": 0.6, "hit": 0.7244, "n": 849, "quoted": 0.711}, {"from": 0.65, "hit": 0.7749, "n": 613, "quoted": 0.7442}, {"from": 0.7, "hit": 0.8116, "n": 414, "quoted": 0.7782}, {"from": 0.75, "hit": 0.8354, "n": 243, "quoted": 0.817}, {"from": 0.8, "hit": 0.8855, "n": 131, "quoted": 0.8532}, {"from": 0.85, "hit": 0.9483, "n": 58, "quoted": 0.8895}], "WTA": [{"from": 0.55, "hit": 0.7029, "n": 993, "quoted": 0.6784}, {"from": 0.6, "hit": 0.7561, "n": 734, "quoted": 0.7146}, {"from": 0.65, "hit": 0.8093, "n": 540, "quoted": 0.7475}, {"from": 0.7, "hit": 0.832, "n": 369, "quoted": 0.7821}, {"from": 0.75, "hit": 0.8987, "n": 227, "quoted": 0.8177}, {"from": 0.8, "hit": 0.9091, "n": 132, "quoted": 0.8485}, {"from": 0.85, "hit": 0.9464, "n": 56, "quoted": 0.8805}]}


# 26 Oct 2026: the archive-walk bands above are no longer quoted on a row.
# They describe a different model from the one pricing it: the walk knew every
# surface and priced main draws only, while a live row is priced with ESPN's
# results as hard court and qualifying rows are priced too. The gap was wide
# (70-80% picks shown 81-90% tested; live ATP 70-75% landed 68.4% of 38, WTA
# 63.0% of 54). A row now quotes its tour's live own-band record from
# tennis-record.json ("liveBands", score_tennis.live_bands) once the band
# holds LIVE_MIN_N graded picks, marked rateSource "live"; a thinner band
# shows no rate at all rather than the walk's. The bands stay on file as the
# evidence behind LIST_MIN. Nothing here is fitted on the record (rule 1): the
# number is shown, it chooses nothing.
LIVE_MIN_N = 30
RECORD_PATH = os.path.join(HERE, "tennis-record.json")


def load_live_bands(path=RECORD_PATH):
    """{tour: [band]} from the record, {} when there is none yet."""
    try:
        lb = json.load(open(path)).get("liveBands") or {}
    except Exception:
        return {}
    return lb if isinstance(lb, dict) else {}


LIVE_BANDS = load_live_bands()


def accuracy_for(conf, tour, ranked=False, min_n=LIVE_MIN_N):
    """The live own-band record for conf on this tour, in the shape the page
    reads ({"from", "to", "hit", "n", "cumHit", "cumN", "rateSource"}), or
    None when the band has under min_n graded picks or there is no record.
    The ranked ATP layer is off (ATP_RANK_LAYER) and has no live band."""
    if ranked:
        return None
    for b in LIVE_BANDS.get(tour.upper(), []) or []:
        if b.get("hit") is None or (b.get("n") or 0) < min_n:
            continue
        if b["from"] <= conf < (b["to"] if b["to"] < 1.0 else 1.0 + 1e-9):
            return {"from": b["from"], "to": b["to"], "hit": b["hit"], "n": b["n"],
                    "cumHit": b["hit"], "cumN": b["n"], "quoted": b.get("quoted"), "rateSource": "live"}
    return None


def rate_source(acc):
    return acc["rateSource"] if acc else "none"


# The list's reserve, as football (build.RESERVE_MIN): below the bar, Firm
# or better, main draw, both players rated. Graded as its own group.
RESERVE_MIN = 0.62


def list_reserve(conf, tour, round_name, matches_a, matches_b, ranked=False):
    return (not list_eligible(conf, tour, round_name, matches_a, matches_b, ranked)
            and conf >= RESERVE_MIN and "qualif" not in (round_name or "").lower()
            and matches_a >= LIST_MIN_MATCHES and matches_b >= LIST_MIN_MATCHES)


def list_eligible(conf, tour, round_name, matches_a, matches_b, ranked=False, floor=None):
    return (LIST_ON.get(tour.upper(), False) and conf >= (floor or LIST_MIN["ATP_RANKED" if ranked else tour.upper()]) and "qualif" not in (round_name or "").lower()
            and matches_a >= LIST_MIN_MATCHES and matches_b >= LIST_MIN_MATCHES)


def live_number(p, tour, constants):
    """The raw Elo chance as the site quotes it. Ratings fitted with match
    dominance (26 Dec 2026, tune_tennis.DOMINANCE) carry their own `slope`; an
    older tennis.json without one keeps the pull towards a coin flip."""
    if constants.get("slope"):
        return TT.sloped(p, constants["slope"])
    return dampen(p, CONFIDENCE_SHRINK[tour])


def dampen(p, shrink):
    return 0.5 + (p - 0.5) * shrink


def dynamic_k(matches_played, k_base):
    return k_base / ((matches_played + 5) ** 0.4)


def apply_result(pool, winner, loser, surface, k_base, weight=1.0):
    """Nudges both players' overall and surface ratings by one result, the
    exact update tune_tennis.py's run_elo() applies during a full fit.
    This is what keeps tennis.json from just being a snapshot frozen at
    whatever date it was last fitted on: every real ESPN result this script
    can see gets folded in, in order, before anything is priced.

    weight scales the update as run_elo's `wt` does: 1.0 for a completed
    match, the tour's fitted `retirementWeight` for a retirement (WTA 0.5,
    ATP 1.0 in tennis.json). Until 25 Oct 2026 the live update ignored it
    and every retirement counted in full, so the ratings drifted from the
    fitted model (89 WTA and 41 ATP retirements since June)."""
    surf_key = f"surface_{surface}"
    ow = pool[winner]["overall"]
    ol = pool[loser]["overall"]
    sw = pool[winner].get(surf_key, ow)
    sl = pool[loser].get(surf_key, ol)
    nw = pool[winner].get("matches", 0)
    nl = pool[loser].get("matches", 0)
    kw, kl = dynamic_k(nw, k_base) * weight, dynamic_k(nl, k_base) * weight

    e_ow = 1.0 / (1.0 + 10 ** ((ol - ow) / 400.0))
    pool[winner]["overall"] = ow + kw * (1 - e_ow)
    pool[loser]["overall"] = ol + kl * (0 - (1 - e_ow))
    e_sw = 1.0 / (1.0 + 10 ** ((sl - sw) / 400.0))
    pool[winner][surf_key] = sw + kw * (1 - e_sw)
    pool[loser][surf_key] = sl + kl * (0 - (1 - e_sw))
    pool[winner]["matches"] = nw + 1
    pool[loser]["matches"] = nl + 1


TIERS = [(0.70, "Strong"), (0.62, "Firm"), (0.55, "Lean"), (0.0, "No read")]
def tier_of(p):
    # Borrowed straight from football's thresholds as a starting point, not
    # a tennis-specific calibration — tennis's probability distribution from
    # Elo may not land in these bands the same way goals-based probabilities
    # do. Worth its own tune_tennis.py-style calibration pass once there's a
    # season of graded tennis picks to check it against.
    for m, name in TIERS:
        if p >= m:
            return name


# ---------------------------------------------------------------------------
# fetch — UNVERIFIED, see module docstring
# ---------------------------------------------------------------------------

def _get_day(tour_slug, day, timeout, errs, pause=1.0):
    """One tour, one date. If every host fails on something transient the round
    is repeated once after a pause; a 4xx such as 404 is not retried."""
    d = day.strftime("%Y%m%d")
    for rnd in range(2):
        transient = False
        for host in ESPN_HOSTS:
            url = host + ESPN_PATH.format(tour=tour_slug, d=d)
            try:
                req = urllib.request.Request(url, headers=ESPN_HEADERS)
                return json.loads(urllib.request.urlopen(req, timeout=timeout).read()).get("events") or []
            except urllib.error.HTTPError as e:
                errs.append(f"{tour_slug} {d}: {type(e).__name__} {e}")
                if e.code >= 500 or e.code == 429:
                    transient = True
            except Exception as e:
                errs.append(f"{tour_slug} {d}: {type(e).__name__} {e}")
                transient = True
        if not transient:
            break
        if not rnd:
            time.sleep(pause)
    return []


# Confirmed against a real response fetched by hand on 22 Sep 2026 — not a
# guess. Only two draw types get rated: tennis.json is singles-only, so
# doubles/mixed groupings are skipped outright rather than half-parsed.
SINGLES_SLUGS = {"mens-singles", "womens-singles"}


def _matches_from_event(ev, tour):
    """One ESPN tennis "event" is a whole TOURNAMENT (e.g. "Chengdu Open"),
    not a match — soccer's schema has one event per game, but tennis nests
    every match for every draw of that tournament inside
    event["groupings"][i]["competitions"][j]. Getting this wrong was the
    actual reason nothing was ever extracted, even once the 403 was fixed:
    the earlier version of this file read event["competitions"] directly,
    which doesn't exist, and silently found nothing every time."""
    tourney = ev.get("name") or ev.get("shortName") or ""
    out = []
    for g in ev.get("groupings") or []:
        if ((g.get("grouping") or {}).get("slug")) not in SINGLES_SLUGS:
            continue
        for comp in g.get("competitions") or []:
            sides = comp.get("competitors") or []
            if len(sides) != 2:
                continue

            def name(c):
                return (c.get("athlete") or {}).get("displayName")
            # the ESPN athlete id, which is how the world ranking is keyed
            ids = [s.get("id") for s in sides]

            p0, p1 = name(sides[0]), name(sides[1])
            if not p0 or not p1:
                continue

            stype = (comp.get("status") or {}).get("type") or {}
            status = stype.get("state")
            completed = status == "post"
            winner = None
            if completed:
                winner = p0 if sides[0].get("winner") else (p1 if sides[1].get("winner") else None)
            # "Muller (FRA) bt Pavlovic (FRA) 6-4 6-7 (6-8) 6-3": the score, and
            # the only place a walkover or retirement is spelled out.
            note = " ".join(n.get("text", "") for n in comp.get("notes") or []).strip()

            iso = comp.get("date") or ""
            round_name = (comp.get("round") or {}).get("displayName")
            out.append({
                "id": comp.get("id"), "state": status, "statusName": stype.get("name"),
                "note": note or None,
                "tour": tour, "date": iso[:10], "time": iso[11:16] if len(iso) >= 16 else None,
                "p0": p0, "p1": p1, "id0": ids[0], "id1": ids[1],
                "completed": completed, "winner": winner,
                # ESPN's tennis feed carries no surface field at all — an
                # earlier version of this read one that doesn't exist and
                # always fell back to Hard anyway. Hard-coding it here
                # instead is the same fallback made honest: correct for the
                # current hard-court swing (Sep-Mar is nearly all hard
                # court), a real gap once clay/grass season starts. Needs a
                # tournament-name lookup to fix properly — not attempted
                # here, flagged instead of silently guessed at.
                "surface": "Hard",
                "round": round_name, "tournament": tourney,
            })
    return out


def fetch_week(tour, start, end, timeout=25, log=None):
    days = []
    d = start
    while d <= end:
        days.append(d)
        d += timedelta(days=1)
    for slug in TOUR_SLUGS.get(tour, []):
        errs, rows, seen = [], [], set()
        for day in days:
            for ev in _get_day(slug, day, timeout, errs):
                for r in _matches_from_event(ev, tour):
                    key = (r["date"], r["p0"], r["p1"])
                    if key not in seen:
                        seen.add(key)
                        rows.append(r)
        if log is not None:
            note = f"  ERROR {errs[0]}" if errs else ""
            log.append(f"{tour}/{slug}: {len(rows)} matches{note}")
        if rows or not errs:
            return rows
    return []


# ---------------------------------------------------------------------------
# archive
# ---------------------------------------------------------------------------

def pred_key(m):
    """One match, however many builds priced it."""
    return m.get("id") or f"{m['tour']}|{m['date']}|{m['playerA']}|{m['playerB']}"


def archive(matches, published, day=None):
    """Add this build's prices to predictions-tennis/<day>.json.

    Merged into the day's file, not written over it: a second build the same
    day no longer prices a match that has since started, and replacing the
    file would throw away the earlier, pre-match price that was published.
    Each entry carries the time it was published, so score_tennis.py can
    refuse anything published after the match began.
    """
    os.makedirs(PRED_DIR, exist_ok=True)
    day = day or published[:10]
    path = os.path.join(PRED_DIR, f"{day}.json")
    try:
        old = json.load(open(path))
    except Exception:
        old = []
    merged = {pred_key(m): m for m in old}
    for m in matches:
        # 7 Nov 2026: the first time this match was published stays on the
        # row (firstPublished); "published" is the stamp of the price kept.
        prev = merged.get(pred_key(m)) or {}
        first = min(x for x in (prev.get("firstPublished"), prev.get("published"), published) if x)
        row = {**m, "published": published, "firstPublished": first}
        pre = pre_start_copy(prev, row)
        if pre:
            row["preStart"] = pre
        merged[pred_key(m)] = row
    with open(path, "w") as f:
        json.dump(list(merged.values()), f, separators=(",", ":"))


def listed_start(m):
    return f"{m['date']}T{m.get('time') or '00:00'}:00Z"


def pre_start_copy(prev, row):
    """The last copy of a match published before its listed start, kept when
    a later build re-stamps the row (5 Dec 2026).

    ESPN can still call a match "pre" after it began, so a build after the
    start re-prices it and, until now, wrote over the only copy published in
    time: Semenistaja v Cherubini (Quito, 4 Dec) was listed 15:00, began 15:05
    by ESPN's record, re-stamped at 15:38, refused as late by score_tennis.py
    and its List 2x leg sat pending. A copy published at or after the listed
    start carries the earlier copy forward; one published before it needs
    none. score_tennis.py still grades only a copy published before the start
    ESPN recorded (claude/tennis-pre-start-copy-2026-12-05.md)."""
    if not prev or row["published"] < listed_start(row):
        return None
    if prev.get("published") and prev["published"] < listed_start(row):
        return {k: v for k, v in prev.items() if k not in ("preStart", "firstPublished")}
    return prev.get("preStart")


# ---------------------------------------------------------------------------
# results history: everything since the fitted archive ends
# ---------------------------------------------------------------------------
#
# tennis.json is fitted on the Sackmann archive, which stops where its last
# update stopped (1-2 June 2026 when this was written). Until 8 Oct 2026 a
# build added only the last six days of ESPN results on top, so every result
# in between (Wimbledon, the North American swing, the US Open) never reached
# a rating: Bartunkova's whole summer was missing when Muchova was priced
# 77.4% against her in the China Open quarterfinal. Every completed ESPN
# result is now kept in history-tennis/<tour>.json (committed, topped up each
# build) and applied in date order from where the archive stops. Tested on
# every match June-Oct 2026, priced pre-match: -0.0043 log loss WTA (p(worse)
# 0.005), -0.0039 ATP (0.054); claude/tennis-ratings-gap-2026-10-08.md.

HIST_DIR = os.path.join(HERE, "history-tennis")
HIST_RESCAN = 3          # days re-read every top-up, for results settled late
BOUNDARY_DAYS = 14       # an archive tournament can still be running this long after it starts
_HIST_FIELDS = ("id", "date", "time", "p0", "p1", "winner", "tournament", "round", "note")


def _hist_path(tour):
    return os.path.join(HIST_DIR, f"{tour}.json")


def hist_key(r):
    return str(r.get("id") or f"{r['date']}|{r['p0']}|{r['p1']}")


def load_history(tour):
    """({key: result}, date walked through) or ({}, None) if there is none."""
    try:
        with open(_hist_path(tour)) as f:
            doc = json.load(f)
    except Exception:
        return {}, None
    through = date.fromisoformat(doc["through"]) if doc.get("through") else None
    return {hist_key(m): m for m in doc.get("matches", [])}, through


def save_history(tour, games, through):
    os.makedirs(HIST_DIR, exist_ok=True)
    rows = sorted(games.values(), key=lambda m: (m["date"], m.get("time") or "", hist_key(m)))
    tmp = _hist_path(tour) + ".tmp"
    with open(tmp, "w") as f:
        json.dump({"through": through.isoformat() if through else None, "matches": rows},
                  f, separators=(",", ":"))
    os.replace(tmp, _hist_path(tour))


def add_results(games, rows):
    """Keep every completed result with a winner; later fetches win."""
    for r in rows:
        if r.get("completed") and r.get("winner"):
            games[hist_key(r)] = {k: r.get(k) for k in _HIST_FIELDS}


def fetch_ok(tour, start, end, log):
    """fetch_week, plus whether every day answered. A day that failed must
    not be marked walked, or its results would never be fetched again."""
    note = []
    rows = fetch_week(tour, start, end, log=note)
    log.extend(note)
    return rows, not any("ERROR" in line for line in note)


def is_walkover(r):
    """The archive leaves walkovers out, so the build does too."""
    n = (r.get("note") or "").lower()
    return "walkover" in n or "w/o" in n


def is_retirement(note):
    """'ret' as a word in ESPN's result line ("... 5-7 5-3 ret"). A substring
    test flagged Berrettini as a retirement. Shared with score_tennis.py."""
    return bool(re.search(r"\bret(?:ired)?\b", (note or "").lower()))


def results_to_apply(games, boundary, by_full, by_initial, since=None):
    """History results the fitted archive does not already hold, matched to
    the ratings pool, oldest first. Returns (rows, counts); each row is
    (winner, loser, retired, games), retired as the archive marks it (" RET" in
    the score) and games as (the winner's, the loser's), so apply_result can
    weight the match as the fit did.

    boundary is tennis.json's per-tour "archive" entry (tune_tennis.py):
    {"through": last archive tournament start, "pairs": players who met in a
    tournament that started in the BOUNDARY_DAYS before it}. Any tournament
    that began before `through` is in the archive, so earlier results are
    skipped; up to through + BOUNDARY_DAYS a pair that met in those last
    tournaments is the same match and is skipped too. Without a boundary (an
    older tennis.json) only results from `since` are used, as before
    8 Oct 2026."""
    counts = {"applied": 0, "unmatched": 0, "archive": 0, "walkover": 0, "retired": 0}
    if boundary:
        b = date.fromisoformat(boundary["through"])
        lo = b.isoformat()
        hi = (b + timedelta(days=BOUNDARY_DAYS)).isoformat()
        pairs = {frozenset(p) for p in boundary.get("pairs", [])}
    else:
        lo, hi, pairs = (since.isoformat() if since else "0000"), "0000", set()
    out = []
    for r in sorted(games.values(), key=lambda m: (m["date"], m.get("time") or "", hist_key(m))):
        if r["date"] < lo:
            continue
        if is_walkover(r):
            counts["walkover"] += 1
            continue
        a = match_player(r["p0"], by_full, by_initial)
        b_ = match_player(r["p1"], by_full, by_initial)
        if not a or not b_:
            counts["unmatched"] += 1
            continue
        if r["date"] <= hi and frozenset((a, b_)) in pairs:
            counts["archive"] += 1
            continue
        winner = a if r["winner"] == r["p0"] else b_
        retired = is_retirement(r.get("note"))
        # ESPN's line puts the winner first: "... (KAZ) bt ... (POL) 6-4 7-6 (7-5)"
        out.append((winner, b_ if winner == a else a, retired, TT.games_won(r.get("note"))))
        counts["applied"] += 1
        counts["retired"] += retired
    return out, counts


def unrated_report(ratings, tours=("atp", "wta")):
    """How many history results since each tour's archive boundary never
    reached a rating because one side is not in tennis.json: per tour, per
    month, and the players most often unmatched. Local files only.

    Advisory (bug 14, 25 Oct 2026): seeding unmatched players at a
    provisional rating would change the model, and needs
    tools/tennis_gap_eval.py evidence first. This prints the size of the
    gap so that evidence can be gathered; it changes nothing.

    Found while writing it: ESPN's combined events (the US Open, Cincinnati)
    return both draws on either tour's feed, so each tour's history holds
    the other tour's results too. Those are not unrated players and are
    counted apart ("otherTour"): a side that matches the other tour's pool."""
    out = {}
    index = {t: build_index(ratings[t]["ratings"]) for t in tours}
    for tour in tours:
        by_full, by_initial = index[tour]
        others = [index[t] for t in tours if t != tour]
        boundary = ratings[tour].get("archive")
        games, walked = load_history(tour)
        lo = boundary["through"] if boundary else "0000"
        months = {}
        players = {}
        total = dropped = other = 0
        blank = {"results": 0, "dropped": 0, "otherTour": 0, "bothUnrated": 0, "qualifying": 0}
        for r in sorted(games.values(), key=lambda m: m["date"]):
            if r["date"] < lo or is_walkover(r):
                continue
            total += 1
            m = months.setdefault(r["date"][:7], dict(blank))
            m["results"] += 1
            a = match_player(r["p0"], by_full, by_initial)
            b = match_player(r["p1"], by_full, by_initial)
            if a and b:
                continue
            if any(match_player(raw, *o) for raw, hit in ((r["p0"], a), (r["p1"], b)) if not hit for o in others):
                other += 1
                m["otherTour"] += 1
                continue
            dropped += 1
            m["dropped"] += 1
            m["bothUnrated"] += (not a and not b)
            m["qualifying"] += "qualif" in (r.get("round") or "").lower()
            for raw, hit in ((r["p0"], a), (r["p1"], b)):
                if not hit:
                    players[raw] = players.get(raw, 0) + 1
        out[tour] = {"since": lo, "walked": walked.isoformat() if walked else None,
                     "results": total, "dropped": dropped, "otherTour": other,
                     "months": dict(sorted(months.items())),
                     "players": sorted(players.items(), key=lambda kv: (-kv[1], kv[0]))[:15]}
    return out


def print_unrated_report(rep, file=sys.stdout):
    print("Tennis results dropped for an unrated side (advisory, nothing changed)", file=file)
    for tour, t in rep.items():
        own = t["results"] - t["otherTour"]
        share = t["dropped"] / own if own else 0
        print(f"\n{tour.upper()}: {t['dropped']} of {own} own-tour results since {t['since']} "
              f"({share:.1%}) had a side with no rating; {t['otherTour']} results in this history "
              f"are the other tour's (combined events) and are not counted; walked through {t['walked']}", file=file)
        print("  month    results  dropped   share  both unrated  qualifying  other tour", file=file)
        for mo, m in t["months"].items():
            n = m["results"] - m["otherTour"]
            sh = m["dropped"] / n if n else 0
            print(f"  {mo}  {n:7}  {m['dropped']:7}  {sh:6.1%}  {m['bothUnrated']:12}  {m['qualifying']:10}  {m['otherTour']:10}", file=file)
        if t["players"]:
            print("  most often unmatched: " + ", ".join(f"{n} ({c})" for n, c in t["players"]), file=file)


# ---------------------------------------------------------------------------
# build
# ---------------------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--from", dest="start", default=None, help="YYYY-MM-DD, defaults to today")
    ap.add_argument("--days", type=int, default=7)
    ap.add_argument("--catchup-days", type=int, default=6,
                     help="how many days back to pull completed results from, to update "
                          "ratings before pricing. tennis.json is a snapshot from whenever "
                          "it was last fitted on bulk historical data; this is what keeps it "
                          "from just getting staler forever between full refits.")
    ap.add_argument("--ratings", default=os.path.join(HERE, "tennis.json"))
    ap.add_argument("--out", default=os.path.join(HERE, "tennis-data.js"))
    ap.add_argument("--unrated-report", action="store_true",
                     help="print how many history results since the archive boundary were dropped "
                          "because a side has no rating (bug 14 evidence), then exit; local files only")
    args = ap.parse_args()

    if not os.path.exists(args.ratings):
        print(f"no {args.ratings} — run tune_tennis.py --fit first", file=sys.stderr)
        sys.exit(1)
    ratings = json.load(open(args.ratings))

    if args.unrated_report:
        print_unrated_report(unrated_report(ratings))
        return

    start = date.fromisoformat(args.start) if args.start else date.today()
    end = start + timedelta(days=args.days - 1)

    log = []
    matches = []
    agree_prices = AG.prices(HERE)
    feed_ok = True      # every tour's window answered without an error
    for tour in ("atp", "wta"):
        pool = ratings[tour]["ratings"]
        consts = ratings[tour]["constants"]
        dom = consts.get("dominance", 0.0)   # how much a clear win counts (26 Dec 2026)
        k_base = ratings[tour]["constants"]["kBase"]
        sw = ratings[tour]["constants"]["surfaceWeight"]
        # the fitted weight of a retirement (tune_tennis.run_elo); 1.0 if an
        # older tennis.json has none, which is what the build always did
        ret_w = ratings[tour]["constants"].get("retirementWeight", 1.0)
        by_full, by_initial = build_index(pool)
        world = RK.tennis_ranks(tour)   # {ESPN athlete id: rank}, top 150; {} if unavailable
        log.append(f"{tour}: {len(world)} players with a world ranking")

        # Catch-up pass: fold in whatever real results ESPN has for the last
        # few days before pricing anything, so the ratings used below aren't
        # just whatever tennis.json was fitted on — they're that plus every
        # result since that this script could actually see. Unmatched
        # players are skipped rather than guessed at, same rule as pricing.
        catchup_start = start - timedelta(days=args.catchup_days)
        boundary = ratings[tour].get("archive")
        games, walked = load_history(tour)
        ok = True
        # Fill whatever lies between the history (or, the first time, the
        # archive's end) and this build's window: a first walk, or days the
        # build did not run.
        gap_from = (walked - timedelta(days=HIST_RESCAN) if walked else
                    date.fromisoformat(boundary["through"]) if boundary else None)
        if gap_from and gap_from < catchup_start:
            gap_rows, gap_ok = fetch_ok(tour, gap_from, catchup_start - timedelta(days=1), log)
            add_results(games, gap_rows)
            ok = ok and gap_ok
        catchup_rows, window_ok = fetch_ok(tour, catchup_start, end, log)
        add_results(games, catchup_rows)
        ok = ok and window_ok
        feed_ok = feed_ok and window_ok
        if boundary:
            save_history(tour, games, (start - timedelta(days=1)) if ok else walked)
        else:
            log.append(f"{tour}: WARNING tennis.json has no archive boundary "
                       f"(run tune_tennis.py --boundary): only the last "
                       f"{args.catchup_days} days of results reach the ratings")
        todo, counts = results_to_apply(games, boundary, by_full, by_initial, since=catchup_start)
        for winner, loser, retired, games_ in todo:
            # ESPN carries no surface; Hard, as before (a tournament lookup
            # was tested 8 Oct 2026 and did not help). A retirement moves the
            # ratings by the tour's fitted retirementWeight, as in the fit.
            apply_result(pool, winner, loser, "Hard", k_base,
                         (ret_w if retired else 1.0) * TT.dominance(games_, dom, retired))
        log.append(f"{tour}: {counts['applied']} results since the archive applied to ratings "
                   f"({counts['retired']} retirements at weight {ret_w}; "
                   f"{len(games)} in history, walked through {walked}), "
                   f"{counts['unmatched']} skipped (no rating on file for a side), "
                   f"{counts['archive']} already in the archive, {counts['walkover']} walkovers")

        rows = [r for r in catchup_rows if r["date"] >= start.isoformat()]
        dropped = 0
        for r in rows:
            if r["state"] != "pre":
                # Only what hasn't started. A match already in play at build
                # time was priced before, and published after, it began, which
                # score_tennis.py would rightly refuse to grade.
                continue
            a = match_player(r["p0"], by_full, by_initial)
            b = match_player(r["p1"], by_full, by_initial)
            if not a or not b:
                dropped += 1
                continue   # no rating on at least one side — not published, same rule as football
            p = live_number(price_match(pool[a], pool[b], r["surface"], sw), tour, consts)
            if best_of_five(tour, r["tournament"], r["round"]):
                p = five_from_three(p)
            rank_a, rank_b = world.get(r["id0"]), world.get(r["id1"])
            ranked = False
            # The ATP ranking layer (rankings.adjust_atp) was fitted on the old
            # tour-only ratings. Refitted on 2025 over the wider pool it no
            # longer passes (2026: -0.0020 log loss, p(worse) 0.077 against a
            # 0.05 bar; tools/tennis_bands.py, 7 Oct 2026), so it is off:
            # the ranking is shown, it does not move the number.
            if ATP_RANK_LAYER and tour == "atp" and (rank_a or rank_b):
                # ATP ranking gap on top of Elo (rankings.py): tested on 2026
                # main-draw matches, -0.0037 log loss, p(worse) 0.03. WTA did
                # not pass, so WTA ranks are shown but never move the number.
                fav_a = p >= 0.5
                conf = RK.adjust_atp(max(p, 1 - p), rank_a if fav_a else rank_b, rank_b if fav_a else rank_a)
                p = conf if fav_a else 1 - conf
                ranked = True
            surf_key = f"surface_{r['surface']}"
            matches.append({
                "id": r["id"], "espn": [r["p0"], r["p1"]],
                "tour": tour.upper(), "date": r["date"], "time": r["time"],
                # 26 Oct 2026: before the order of play is out ESPN dates a
                # match at midnight New York. The date is the round's first
                # day, not the match's: 15-25% of such rows (half in a round
                # that runs over two days) were played the day after. The
                # page shows "TBC" and the day as unconfirmed; the Card
                # refuses the leg until a real time exists (groupings).
                "timeTbc": time_placeholder(r["date"], r["time"]),
                "tournament": r["tournament"], "round": r["round"], "surface": r["surface"],
                "playerA": a, "playerB": b,
                # The evidence behind the number, same principle as football's
                # ppg/W-D-L/GD line under each club: elo is career-overall,
                # surfaceElo is specific to the surface this match is actually
                # on (the one price_match used) and falls back to the same
                # value as elo if the player hasn't got surface-specific
                # matches yet — a genuinely new-to-surface player, not a
                # missing stat.
                "ratingA": {"elo": round(pool[a]["overall"]), "matches": pool[a]["matches"],
                            "surfaceElo": round(pool[a].get(surf_key, pool[a]["overall"]))},
                "ratingB": {"elo": round(pool[b]["overall"]), "matches": pool[b]["matches"],
                            "surfaceElo": round(pool[b].get(surf_key, pool[b]["overall"]))},
                "p": {"a": round(p, 4), "b": round(1 - p, 4)},
                "pick": a if p >= 0.5 else b,
                "confidence": round(max(p, 1 - p), 4),
                "tier": tier_of(max(p, 1 - p)),
                "rankA": rank_a, "rankB": rank_b, "rankAdjusted": ranked,
                # the live own-band record, or nothing (never the archive walk)
                "accuracy": accuracy_for(max(p, 1 - p), tour, ranked),
                "rateSource": rate_source(accuracy_for(max(p, 1 - p), tour, ranked)),
                # 26 Oct 2026, Douglas: nothing on the Daily List (or its
                # reserve) that is not being played that day. A row whose
                # day is unconfirmed (timeTbc) stays on the tennis board only.
                "list": (not time_placeholder(r["date"], r["time"])
                         and list_eligible(max(p, 1 - p), tour, r["round"],
                                           pool[a]["matches"], pool[b]["matches"], ranked)),
                "reserve": (not time_placeholder(r["date"], r["time"])
                            and list_reserve(max(p, 1 - p), tour, r["round"],
                                             pool[a]["matches"], pool[b]["matches"], ranked)),
                # 30 Dec 2026: the model's half of the list's rule (agree.py)
                "own": (not time_placeholder(r["date"], r["time"])
                        and list_eligible(max(p, 1 - p), tour, r["round"], pool[a]["matches"], pool[b]["matches"],
                                          ranked, floor=AG.MODEL_MIN)),
            })
            AG.tennis(matches[-1], agree_prices)
        log.append(f"{tour}: {len(rows)} fetched, {dropped} dropped (no rating on file for a side)")

    for line in log:
        print(f"  {line}", file=sys.stderr)

    generated = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    payload = {"generated": generated,
               "list": {"min": {t: LIST_MIN[t] for t, on in LIST_ON.items() if on} or None, "off": not any(LIST_ON.values()), "backtest": LIST_BACKTEST},
               "from": start.isoformat(), "to": end.isoformat(),
               "count": len(matches), "fetchOk": feed_ok, "matches": matches}
    archive(matches, generated)
    blob = json.dumps(payload, separators=(",", ":"))
    with open(args.out, "w") as f:
        f.write("window.__TENNIS_DATA__=" + blob + ";")
    print(f"wrote {args.out}: {len(matches)} priced matches", file=sys.stderr)


def read_board(path):
    """A tennis-data.js file as its payload, or None."""
    try:
        text = open(path).read()
        return json.loads(text[text.index("{"):text.rstrip().rstrip(";").rindex("}") + 1])
    except Exception:
        return None


def keep_previous(new, old):
    """Whether the deploy should publish the last board in place of this
    build's (7 Dec 2026). Only when this build priced nothing, the last board
    had matches, and the feed did not answer cleanly: a fetch that failed must
    not empty a working board. A feed that answered every day without an
    error and found nothing ahead is a quiet week (the tours' December
    off-season), published as empty; before this the last board was kept and
    daylist warned "tennis: board last rebuilt" on every build of the
    off-season. A file from before `fetchOk` existed counts as not clean."""
    new_n = (new or {}).get("count", 0) or 0
    old_n = (old or {}).get("count", 0) or 0
    return not new_n and old_n > 0 and not (new or {}).get("fetchOk")


if __name__ == "__main__":
    main()
