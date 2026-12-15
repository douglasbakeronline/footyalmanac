"""A second source for the graded US sports and rugby results (1 Dec 2026, #472).

Issue #472 asks for every graded result to be checked against an independent
source. Football has one since 25 Nov 2026 (periods.py against API-Football's
day files). The note then said the US sports and rugby had none the runners
could reach, but the build already calls one: API-Sports (the same key as
API-Football, groupings.price_api_sports) lists every game of a date with its
final score, for basketball, American football, baseball and rugby.

This reads that list for the graded games of the Elo sports the Card can take
(SPORTS: the NBA, the WNBA, the NFL, MLB and rugby; the college sports are left
out, AS_SKIP, their names are too loose to match safely), matches each graded
game by both names (groupings.as_same: same(), and the board's API-Sports
spellings, 6 Dec 2026) and the start (within 3 hours), and keeps:

    periods/sports-check.json
      {"agree": {espn id: date}, "missed": {espn id: tries},
       "disagree": {espn id: {sport, date, when, home, away, graded, as,
                              asHome, asAway, asId, sim}}}

A disagreement stays while sports-graded.json grades the game as it did, and
is dropped on a regrade. tools/card_integrity.py raises `result-disagrees` for
a settled leg of a staked slip found here, as it does for football. Nothing is
regraded from it: a person or a session reads it.

Calls: one /games?date= per product per date that has graded games not yet
checked, only for yesterday and today (UTC; the free plan serves yesterday to
tomorrow), paced and counted in the same day ledger as the prices
(groupings.AS_DAY, apisports-ledger.json). None on a push build (AF_FRUGAL) or
without API_FOOTBALL_KEY. A date's list is cached for CACHE_TTL.

Standard library only. Run from periods.py's main, allowed to fail.
"""
import json
import os
import sys
import time
from datetime import date, datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import groupings as G  # noqa: E402

SPORTS = ("nba", "wnba", "nfl", "mlb", "rugby")
STATE = "sports-check.json"
FINISHED = {"FT", "AOT", "AET", "AP", "POST", "AW", "Final"}
MAX_TRIES = 2          # runs a game is looked for and not matched before it is left alone
# 6 Dec 2026: the matcher reads the board's API-Sports spellings (AS_SPELLINGS).
# A state written by an older matcher has its "missed" tries cleared once, so
# games given up under the old names are looked for again while in the window.
MATCH_V = 2
CACHE_TTL = 2 * 3600
NEAR_H = 3             # hours between the graded start and API-Sports' start
KEEP_DAYS = 60         # agreeing games remembered this long
# 14 Dec 2026: a score API-Sports gives another way is read again from a list
# fetched later before it counts as a disagreement (`reads`, CONFIRM_READS).
# The three rugby disagreements of 12-13 Dec (Racing 92 52-24 Gloucester,
# Benetton 43-19 Lyon, Cheetahs 26-29 Dragons) were API-Sports short by a
# conversion or a converted try, and the graded ESPN scores matched the full
# time on rugby365 and RugbyPass: a list read soon after full time can carry a
# score that had not caught up (claude/sports-check-second-read-2026-12-14.md).
CONFIRM_READS = 2
LOG_NAMES = 5


def _load(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def _write(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        json.dump(obj, f, separators=(",", ":"), ensure_ascii=False, sort_keys=True)
    os.replace(path + ".tmp", path)


def _total(v):
    if isinstance(v, dict):
        v = v.get("total")
    return v if isinstance(v, int) else None


def game_of(g):
    """One API-Sports game, either shape (American football nests id, date and
    status under "game"): (id, start, status, home, away, home total, away total)."""
    inner = g.get("game") if isinstance(g.get("game"), dict) else g
    tm = g.get("teams") or {}
    h, a = (tm.get("home") or {}).get("name", ""), (tm.get("away") or {}).get("name", "")
    d = inner.get("date")
    t = None
    if isinstance(d, str):
        t = G.parse(d)
    elif isinstance(d, dict) and d.get("timestamp"):
        t = datetime.fromtimestamp(d["timestamp"], timezone.utc)
    if t is None and inner.get("timestamp"):
        t = datetime.fromtimestamp(inner["timestamp"], timezone.utc)
    st = (inner.get("status") or {}).get("short") or ""
    sc = g.get("scores") or {}
    return inner.get("id"), t, st, h, a, _total(sc.get("home")), _total(sc.get("away"))


def match(row, games):
    """The listed game for one graded row, home and away as the row has them,
    else None. Returns (id, status, home name, away name, [home, away])."""
    t = G.parse(row.get("when"))
    for g in games:
        gid, gt, st, h, a, sh, sa = game_of(g)
        if t and gt and abs((t - gt).total_seconds()) > NEAR_H * 3600:
            continue
        # 6 Dec 2026: as_same, not same: the board's club renames (AS_SPELLINGS)
        # had left 5 Dec's Cardiff Blues v Ulster (a staked Card leg) and
        # Gloucester v Newcastle Falcons unchecked, and "LA Clippers" three NBA games
        if G.as_same(h, row["home"]) and G.as_same(a, row["away"]):
            return gid, st, h, a, [sh, sa]
        if G.as_same(a, row["home"]) and G.as_same(h, row["away"]):      # a neutral ground listed the other way
            return gid, st, a, h, [sa, sh]
    return None


NEAR_KEEP = 3          # games named beside a missed one


def near_games(row, games):
    """The listed games beside one graded game no listing matched (6 Dec
    2026), as the price logs name theirs: games sharing one of its names
    first, then games starting within the hour; "Home v Away HH:MM"."""
    t = G.parse(row.get("when"))
    named, timed = [], []
    for g in games or []:
        _, gt, _, h, a, _, _ = game_of(g)
        txt = f"{h} v {a}" + (f" {gt.strftime('%H:%M')}" if gt else "")
        if any(G.as_same(x, n) for x in (h, a) for n in (row["home"], row["away"])):
            named.append(txt)
        elif t and gt and abs((t - gt).total_seconds()) <= 3600:
            timed.append(txt)
    return (named + timed)[:NEAR_KEEP]


def _sim(a, b):
    from difflib import SequenceMatcher
    return round(SequenceMatcher(None, G.norm(a), G.norm(b)).ratio(), 2)


def build(here=HERE, now=None, cache_dir=None, fetch=None, log=None):
    """Check what is new; returns (wanted, agreed, disagreed)."""
    log = log if log is not None else []
    now = now or datetime.now(timezone.utc)
    rows = [r for r in (_load(os.path.join(here, "sports-graded.json"), {}) or {}).get("graded") or []
            if r.get("sport") in SPORTS and isinstance(r.get("score"), list) and len(r["score"]) == 2 and r.get("id")]
    path = os.path.join(here, "periods", STATE)
    st = _load(path, {}) or {}
    agree, missed, dis = st.get("agree") or {}, st.get("missed") or {}, st.get("disagree") or {}
    if st.get("v") != MATCH_V:
        missed = {}
    by_id = {str(r["id"]): r for r in rows}
    # a regrade drops the disagreement; the game is out of the window by then, so it is not looked for again
    dis = {k: v for k, v in dis.items() if k in by_id and list(by_id[k]["score"]) == v.get("graded")}
    cut = (now.date() - timedelta(days=KEEP_DAYS)).isoformat()
    agree = {k: v for k, v in agree.items() if v >= cut}
    days = {(now.date() - timedelta(days=1)).isoformat(), now.date().isoformat()}
    want = [r for r in rows if str(r["when"])[:10] in days and str(r["id"]) not in agree
            and (str(r["id"]) not in dis or _doubt(dis[str(r["id"])])) and missed.get(str(r["id"]), 0) < MAX_TRIES]
    key = os.environ.get("API_FOOTBALL_KEY")
    frugal = bool(os.environ.get("AF_FRUGAL"))
    if not want:
        _write(path, {"agree": agree, "missed": missed, "disagree": dis, "v": MATCH_V})
        return 0, 0, 0
    if fetch is None and (not key or frugal):
        log.append(f"sports check: {len(want)} graded game(s) to check, " + ("no key" if not key else "push build, no calls"))
        _write(path, {"agree": agree, "missed": missed, "disagree": dis, "v": MATCH_V})
        return len(want), 0, 0
    stub = fetch is not None
    fetch = fetch or (lambda url: G.get(url, {"x-apisports-key": key}))
    if cache_dir is None:
        import sources as S
        cache_dir = S.AF_CACHE_DIR
    os.makedirs(cache_dir, exist_ok=True)
    led_path = os.path.join(cache_dir, "apisports-ledger.json")
    uk_day = now.astimezone(G.ZoneInfo("Europe/London")).date().isoformat()
    led = _load(led_path, {}) or {}
    if led.get("day") != uk_day:
        led = {"day": uk_day, "used": {}}
    lists, calls, last, fresh, reread = {}, 0, {}, set(), set()

    def games(host, d, force=False):
        nonlocal calls
        if (host, d) in lists and not force:
            return lists[(host, d)]
        cpath = os.path.join(cache_dir, f"apisports2-{host.split('.')[1]}-results-{d}.json")
        out = None
        try:
            if not force and time.time() - os.path.getmtime(cpath) < CACHE_TTL:
                out = json.load(open(cpath))
        except (OSError, ValueError):
            pass
        if out is None and led["used"].get(host, 0) < G.AS_DAY:
            wait = G.AS_GAP - (time.time() - last.get(host, 0))
            if wait > 0 and not stub:
                time.sleep(wait)
            try:
                resp = fetch(f"https://{host}/games?date={d}")
                last[host] = time.time()
                led["used"][host] = led["used"].get(host, 0) + 1; calls += 1
                errs = resp.get("errors") if isinstance(resp, dict) else None
                out = (resp.get("response") or []) if isinstance(resp, dict) else []
                if errs:
                    log.append(f"sports check: {host.split('.')[1]} {d}: {list(errs)[:2] if isinstance(errs, dict) else errs}")
                else:
                    with open(cpath, "w") as f:
                        json.dump(out, f)
                    fresh.add((host, d))
            except Exception as e:
                log.append(f"sports check: {host.split('.')[1]} {d}: {type(e).__name__}")
                out = None
        if out is None and force:
            return lists.get((host, d))    # no fresh list: keep the cached one for the date's other games
        lists[(host, d)] = out
        return out

    ok = bad = 0
    named, unmatched, doubts, corrected, stale = [], [], [], [], []
    for r in sorted(want, key=lambda r: r["when"]):
        rid = str(r["id"])
        host, gd = G.AS_HOST[r["sport"]], str(r["when"])[:10]
        gl = games(host, gd)
        if gl is None:
            continue                       # no list this run: not counted as a try
        if rid in dis and (host, gd) not in fresh:
            continue                       # a doubt is read again only from a list fetched this run
        m = match(r, gl)
        if m and (m[1] not in FINISHED or None in m[4]) and (host, gd) not in fresh:
            # 15 Dec 2026: a game ESPN has graded, listed unfinished in a list
            # cached before its full time: read the list again once this run,
            # and count no try when no fresh list can be had.
            if (host, gd) not in reread:
                reread.add((host, gd))
                gl = games(host, gd, force=True) or gl
                m = match(r, gl)
            if (host, gd) not in fresh and (not m or m[1] not in FINISHED or None in m[4]):
                stale.append(rid)
                continue
        if not m or m[1] not in FINISHED or None in m[4]:
            missed[rid] = missed.get(rid, 0) + 1
            why = "not finished" if m else "no game"
            unmatched.append(f"{r['sport']}: {r['home']} v {r['away']} {str(r['when'])[:10]} ({why}"
                             + (f"; near: {', '.join(near_games(r, gl))}" if not m and near_games(r, gl) else "") + ")")
            continue
        missed.pop(rid, None)
        gid, _, h, a, score = m
        if score == list(r["score"]):
            if rid in dis:
                corrected.append(rid)
            dis.pop(rid, None)
            agree[rid] = str(r["when"])[:10]; ok += 1
        else:
            reads = (dis.get(rid) or {}).get("reads", 0) + 1
            dis[rid] = {"sport": r["sport"], "date": str(r["when"])[:10], "when": r["when"], "home": r["home"],
                        "away": r["away"], "graded": list(r["score"]), "as": score, "asHome": h, "asAway": a,
                        "asId": gid, "sim": [_sim(h, r["home"]), _sim(a, r["away"])], "reads": reads,
                        "readAt": now.strftime("%Y-%m-%dT%H:%MZ")}
            if reads >= CONFIRM_READS:
                bad += 1; named.append(rid)
            else:
                doubts.append(rid)
    if calls:
        _write(led_path, led)
    _write(path, {"agree": agree, "missed": missed, "disagree": dis, "v": MATCH_V})
    log.append(f"sports check: {len(want)} graded game(s) looked for, {ok} agree, {bad} scored another way"
               f" by API-Sports, {calls} call(s)"
               + (f", {len(stale)} unfinished in a list cached before full time (no try counted)" if stale else ""))
    if unmatched:
        # 6 Dec 2026: named, so a spelling can be mapped from the log (AS_SPELLINGS)
        log.append(f"  sports check unmatched: {len(unmatched)}: " + "; ".join(unmatched[:LOG_NAMES]))
    for rid in named[:LOG_NAMES]:
        e = dis[rid]
        log.append(f"  {e['home']} v {e['away']} {e['date']} graded {e['graded'][0]}-{e['graded'][1]}, "
                   f"API-Sports {e['as'][0]}-{e['as'][1]} ({e['asHome']} v {e['asAway']})")
    if doubts:
        log.append(f"  sports check to read again: {len(doubts)}: " + "; ".join(
            f"{dis[k]['home']} v {dis[k]['away']} graded {dis[k]['graded'][0]}-{dis[k]['graded'][1]}, "
            f"API-Sports {dis[k]['as'][0]}-{dis[k]['as'][1]}" for k in doubts[:LOG_NAMES]))
    if corrected:
        log.append(f"  sports check: {len(corrected)} score(s) API-Sports had given another way now agree")
    return len(want), ok, bad


def _doubt(e):
    """A disagreement read once, to be read again (14 Dec 2026). An entry
    written before reads were counted has no "reads" and stands as it was."""
    return "reads" in e and e["reads"] < CONFIRM_READS


def disagreements(here=HERE):
    """{(date, home, away): entry} for the integrity check, under the game's UTC
    date and its UK date (a leg's archived date is the UK day)."""
    out = {}
    for e in ((_load(os.path.join(here, "periods", STATE), {}) or {}).get("disagree") or {}).values():
        if _doubt(e):
            continue
        t = G.parse(e.get("when"))
        dates = {e.get("date")}
        if t:
            dates.add(t.astimezone(G.ZoneInfo("Europe/London")).date().isoformat())
        for d in dates:
            out[(d, e.get("home"), e.get("away"))] = dict(e, src="API-Sports")
    return out


if __name__ == "__main__":
    lines = []
    build(log=lines)
    for line in lines:
        print(line, file=sys.stderr)
