#!/usr/bin/env python3
"""
Grade every archived tennis prediction against who actually won.

    python3 score_tennis.py              grade, write tennis-record.json and tennis-record.js

The tennis twin of score.py, and kept apart from it: football never reads
anything this writes.

What counts
-----------
A prediction is graded only if it was published before the match started.
build_tennis.py stamps every archived price with its publish time; a match
whose scheduled start is earlier than that is skipped, not graded, because a
number published mid-match proves nothing. A match with no start time is
held to the start of its day. A match archived with ESPN's placeholder time
(midnight New York, before the order of play is out) is held to the real
start history-tennis/ later recorded for it, when there is one (start_of).

Walkovers and cancellations are void: no ball was struck, so there is nothing
to be right or wrong about. A retirement is graded (the result stands) and
marked "ret." on the board.

Results come from the same ESPN tennis scoreboard build_tennis.py prices off.
A new prediction is matched to its result by ESPN's match id. Older ones,
archived before the id was kept, are matched on the two players (rating-pool
names, via build_tennis.match_player) within two days of the scheduled date,
and only when exactly one match fits. A wrong result is worse than none.

Graded matches are kept in tennis-record.json and never re-fetched, so a day
ESPN is unreachable costs nothing but that day's new grades.

Standard library only.
"""
import json, math, os, re, sys, unicodedata
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_tennis as B
import groupings as G       # tennis_placeholder: ESPN's midnight-New-York stand-in time

HERE = os.path.dirname(os.path.abspath(__file__))
RECORD = os.path.join(HERE, "tennis-record.json")
RECORD_JS = os.path.join(HERE, "tennis-record.js")
REVIEW_DAYS = 14
LOOKBACK_DAYS = 21     # how far back an ungraded prediction is still chased
EPS = 1e-12


def kickoff(m):
    return f"{m['date']}T{m.get('time') or '00:00'}:00Z"


def history_starts():
    """{ESPN match id: start} from history-tennis/, the time ESPN carried
    once the match was played. Only timed, non-placeholder starts."""
    out = {}
    for tour in ("atp", "wta"):
        games, _ = B.load_history(tour)
        for r in games.values():
            if r.get("id") and r.get("time"):
                when = f"{r['date']}T{r['time']}:00Z"
                if not G.tennis_placeholder(when):
                    out[str(r["id"])] = when
    return out


def start_of(m, starts):
    """When the match began, for the publish-before-start rule.

    Before the order of play is out ESPN dates a match at midnight New York
    (04:00 or 05:00 UTC, groupings.tennis_placeholder), and a price archived
    with that stand-in was held to it: a 09:07 UTC price for a 10:00 match
    was refused as late (bug 15, 25 Oct 2026). When the result in
    history-tennis/ carries the start ESPN recorded for the match, the price
    is judged against that: it is when the match actually began. Until
    7 Nov 2026 only a placeholder time was replaced, and a scheduled start
    was kept as it was, so a match that ran late was judged on its listed
    time: Andreescu v Giovannini (Cali, 5 Nov) was listed 19:00, began
    19:25, and a build at 19:09 (ESPN still "pre") re-stamped the row, so
    the pick, published since 00:35, was refused as late and the Card leg
    sat pending. Without a recorded start the archived time stands."""
    when = kickoff(m)
    if m.get("time"):
        real = starts.get(str(m.get("id") or ""))
        if real and real[:10] == m["date"]:
            return real
    return when


def load_predictions(starts=None):
    """{key: prediction}, the latest price published before the match began."""
    starts = history_starts() if starts is None else starts
    best = {}
    skipped = 0
    for name in sorted(os.listdir(B.PRED_DIR)) if os.path.isdir(B.PRED_DIR) else []:
        if not name.endswith(".json"):
            continue
        try:
            rows = json.load(open(os.path.join(B.PRED_DIR, name)))
        except Exception as e:
            print(f"  skipping {name}: {e}", file=sys.stderr)
            continue
        for m in rows:
            if not m.get("published") or m["published"] >= start_of(m, starts):
                # 5 Dec 2026: a row re-stamped after its start keeps the last
                # copy published before the listed start (build_tennis
                # pre_start_copy); that copy is graded when it beat the start.
                pre = m.get("preStart")
                if pre and pre.get("published") and pre["published"] < start_of(m, starts):
                    m = {**pre, "id": m.get("id"), "date": m["date"], "time": m.get("time")}
                else:
                    skipped += 1
                    continue
            k = B.pred_key(m)
            if k not in best or m["published"] > best[k]["published"]:
                best[k] = m
    return best, skipped


def fetch_results(days, ratings):
    """Every finished singles match ESPN returns for these dates, keyed by
    match id and by (tour, frozenset of rating-pool names)."""
    by_id, by_pair = {}, defaultdict(list)
    for tour in ("atp", "wta"):
        by_full, by_initial = B.build_index(ratings[tour]["ratings"])
        seen = set()
        for day in sorted(days):
            errs = []
            for slug in B.TOUR_SLUGS[tour]:
                for ev in B._get_day(slug, day, 25, errs):
                    for r in B._matches_from_event(ev, tour):
                        if r["state"] != "post" or (r["id"], r["date"]) in seen:
                            continue
                        seen.add((r["id"], r["date"]))
                        a = B.match_player(r["p0"], by_full, by_initial)
                        b = B.match_player(r["p1"], by_full, by_initial)
                        r["pool"] = {r["p0"]: a, r["p1"]: b}
                        if r["id"]:
                            by_id[r["id"]] = r
                        if a and b:
                            by_pair[(tour.upper(), frozenset((a, b)))].append(r)
            if errs and len(errs) >= len(B.ESPN_HOSTS):
                print(f"  espn {errs[0]}", file=sys.stderr)
    return by_id, by_pair


def find_result(m, by_id, by_pair):
    if m.get("id") and m["id"] in by_id:
        return by_id[m["id"]]
    d0 = date.fromisoformat(m["date"])
    cands = [r for r in by_pair.get((m["tour"], frozenset((m["playerA"], m["playerB"]))), [])
             if abs((date.fromisoformat(r["date"]) - d0).days) <= 2]
    return cands[0] if len(cands) == 1 else None


# 'ret' as a word; lives in build_tennis since 25 Oct 2026 so the ratings
# update and the grading agree on what a retirement is.
is_retirement = B.is_retirement


def _surname(name):
    return unicodedata.normalize("NFKD", name or "").encode("ascii", "ignore").decode().lower().split()[-1:] or [""]


def played_by_both(m, r):
    """Did the two players priced actually play this result? ESPN reuses a
    match id when a draw slot changes hands (a seed's bye, a withdrawal, a
    lucky loser): on 12 Oct 2026 "Pohankova v Jovic" was played by Bondar and
    graded as a Jovic loss. Matched pool names first, surnames as a fallback
    for a player the pool could not name."""
    if not (m.get("playerA") and m.get("playerB") and r.get("p0") and r.get("p1")):
        return True                       # nothing to compare: grade as before
    sides = []
    for raw in (r.get("p0"), r.get("p1")):
        mapped = (r.get("pool") or {}).get(raw)
        sides.append(mapped or raw or "")
    if {m["playerA"], m["playerB"]} == set(sides):
        return True
    got = {_surname(x)[0] for x in sides}
    return {_surname(m["playerA"])[0], _surname(m["playerB"])[0]} == got


def named_in_note(g):
    """A stored grade whose result line names both priced players."""
    note = unicodedata.normalize("NFKD", g.get("note") or "").encode("ascii", "ignore").decode().lower()
    return all(_surname(p)[0] in note for p in (g["playerA"], g["playerB"]))


def _fold(name):
    n = unicodedata.normalize("NFKD", name or "").encode("ascii", "ignore").decode().lower()
    return " ".join(n.replace("-", " ").replace(".", " ").split())


def resolve_winner(m, raw, pooled=None):
    """The winner as one of the two priced players' names.

    `pooled` is the rating-pool name when ESPN's spelling was matched, else
    None, and the raw ESPN spelling was kept. A spelling that differs only in
    case or a hyphen ("Alex de Minaur" v "Alex De Minaur", "Jan-Lennard" v
    "Jan Lennard") then never equalled the pick, and a win was graded as a
    loss: 4 De Minaur wins in the China Open, 9 Nov 2026 audit. A name that
    cannot be told apart from the pair is returned as it came."""
    if pooled in (m.get("playerA"), m.get("playerB")):
        return pooled
    want = _fold(raw)
    for p in (m.get("playerA"), m.get("playerB")):
        if p and _fold(p) == want:
            return p
    sn = _surname(raw)
    hits = [p for p in (m.get("playerA"), m.get("playerB")) if p and _surname(p) == sn]
    if len(hits) == 1:
        return hits[0]
    return pooled or raw


def outcome(m, r):
    """(status, winner as a rating-pool name). status: graded, void or None."""
    note = (r.get("note") or "").lower()
    if r.get("statusName") in ("STATUS_CANCELED", "STATUS_WALKOVER") or "w/o" in note or "walkover" in note:
        return "void", None
    if not played_by_both(m, r):
        return "void", None
    if not r.get("winner"):
        return None, None
    return "graded", resolve_winner(m, r["winner"], r["pool"].get(r["winner"]))


def summarise(rows):
    if not rows:
        return None
    n = len(rows)
    hit = sum(r["ok"] for r in rows)
    ll = -sum(math.log(max(r["confidence"] if r["ok"] else 1 - r["confidence"], EPS))
              for r in rows) / n
    return {"n": n, "correct": hit, "accuracy": round(hit / n, 4),
            "expected": round(sum(r["confidence"] for r in rows) / n, 4),
            "logLoss": round(ll, 4)}


def tier_table(rows):
    out = []
    for lo, name in B.TIERS:
        g = [r for r in rows if r["tier"] == name]
        if g:
            out.append({"name": name, "min": lo, **summarise(g)})
    return out


# The live own-band record (26 Oct 2026). The archive-walk bands in
# build_tennis.ACCURACY_BANDS describe a different model from the one pricing
# a live row (true surfaces, main draw only) and overstated it: 70-80% picks
# were quoted 81-90% tested while live ATP 70-75% landed 68.4% of 38 and WTA
# 63.0% of 54. Each tour's graded picks are tallied in 5-point bands from 55%
# so the build can quote what calls at a row's own level have actually done.
# Voids and prices published late never reach `rows`, so they are not here.
LIVE_BAND_FROM, LIVE_BAND_STEP = 0.55, 0.05


def live_band_of(conf):
    """(from, to) of the 5-point band holding conf, or None under 55%."""
    if conf is None or conf < LIVE_BAND_FROM - 1e-9:
        return None
    k = int(conf / LIVE_BAND_STEP + 1e-9)
    lo = min(round(k * LIVE_BAND_STEP, 2), 0.95)     # a 100% call sits in the top band
    return lo, round(min(lo + LIVE_BAND_STEP, 1.0), 2)


def live_bands(rows):
    """{tour: [{"from", "to", "n", "correct", "hit", "quoted"}]}, graded rows
    only, every 5-point band from 55% listed even when empty."""
    out = {}
    for tour in ("ATP", "WTA"):
        bands = []
        lo = LIVE_BAND_FROM
        while lo < 1.0 - 1e-9:
            hi = round(min(lo + LIVE_BAND_STEP, 1.0), 2)
            g = [r for r in rows if r["tour"] == tour and not r.get("void")
                 and live_band_of(r["confidence"]) == (round(lo, 2), hi)]
            n = len(g)
            hit = sum(1 for r in g if r["ok"])
            bands.append({"from": round(lo, 2), "to": hi, "n": n, "correct": hit,
                          "hit": round(hit / n, 4) if n else None,
                          "quoted": round(sum(r["confidence"] for r in g) / n, 4) if n else None})
            lo = round(lo + LIVE_BAND_STEP, 2)
        out[tour] = bands
    return out


def print_live_bands(bands, file=sys.stderr):
    print("live own-band record (graded picks only):", file=file)
    for tour, bs in bands.items():
        for b in bs:
            if b["n"]:
                print(f"  {tour} {b['from']:.0%}-{b['to']:.0%}: {b['n']:4d}  quoted {b['quoted']:.1%}  "
                      f"landed {b['hit']:.1%}", file=file)


def main():
    ratings = json.load(open(os.path.join(HERE, "tennis.json")))
    preds, late = load_predictions()
    try:
        old = json.load(open(RECORD)).get("graded", [])
    except Exception:
        old = []
    graded = {g["key"]: g for g in old}
    # Grades made before 19 Oct 2026 against a match the priced players did
    # not play (see played_by_both) become void: 7 of 765, 5 losses, 2 wins.
    for k, g in list(graded.items()):
        if not g.get("void") and g.get("note") and not named_in_note(g):
            graded[k] = {"key": k, "result": g.get("result"), "published": g.get("published"), "void": True,
                         "date": g["date"], "tour": g["tour"], "playerA": g["playerA"], "playerB": g["playerB"],
                         "note": g.get("note"), "reason": "not played by the priced players"}

    # Grades whose winner is neither priced player by spelling (case, hyphen)
    # are re-resolved against the pair: the win was read as a loss.
    for g in graded.values():
        if g.get("void") or not g.get("winner") or g["winner"] in (g["playerA"], g["playerB"]):
            continue
        w = resolve_winner(g, g["winner"])
        if w in (g["playerA"], g["playerB"]):
            g["winner"], g["ok"] = w, w == g["pick"]

    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    cutoff = (date.today() - timedelta(days=LOOKBACK_DAYS)).isoformat()
    pending = {k: m for k, m in preds.items()
               if k not in graded and kickoff(m) < now and m["date"] >= cutoff}

    if pending:
        days = set()
        for m in pending.values():
            d = date.fromisoformat(m["date"])
            days.update({d - timedelta(days=1), d, min(d + timedelta(days=1), date.today())})
        by_id, by_pair = fetch_results(days, ratings)
        new = void = 0
        for k, m in pending.items():
            r = find_result(m, by_id, by_pair)
            if not r:
                continue
            status, winner = outcome(m, r)
            rid = r.get("id") or f"{m['tour']}|{r['date']}|{r['p0']}|{r['p1']}"
            if status == "void":
                graded[k] = {"key": k, "result": rid, "published": m["published"],
                             "void": True, "date": m["date"], "tour": m["tour"],
                             "playerA": m["playerA"], "playerB": m["playerB"],
                             "note": r.get("note")}
                void += 1
            elif status == "graded":
                conf = m["confidence"]
                graded[k] = {
                    "key": k, "result": rid, "void": False, "date": m["date"], "tour": m["tour"],
                    "tournament": m.get("tournament"), "round": m.get("round"),
                    "playerA": m["playerA"], "playerB": m["playerB"],
                    "pick": m["pick"], "confidence": conf, "tier": "Firm" if m.get("doubt") and B.tier_of(conf) == "Strong" else B.tier_of(conf),
                    **({"doubt": True} if m.get("doubt") else {}), "list": bool(m.get("list")), "reserve": bool(m.get("reserve")),
                    "winner": winner, "ok": winner == m["pick"],
                    "retired": is_retirement(r.get("note")),
                    "note": r.get("note"), "published": m["published"],
                }
                new += 1
        print(f"  {new} newly graded, {void} void, "
              f"{len(pending) - new - void} still waiting on a result", file=sys.stderr)

    # A rescheduled match was priced under each date it was listed for, so two
    # archived predictions can resolve to one result. The match is graded
    # once, on the latest price published before it started.
    latest = {}
    for g in graded.values():
        rid = g.get("result") or g["key"]
        if rid not in latest or g.get("published", "") > latest[rid].get("published", ""):
            latest[rid] = g
    graded = {g["key"]: g for g in latest.values()}
    rows = [g for g in graded.values() if not g["void"]]
    by_date = defaultdict(list)
    for r in rows:
        by_date[r["date"]].append(r)
    # 10 Nov 2026: each day's match carries the start ESPN recorded
    # (history-tennis/), for "Days at a glance" on How it went; a copy, so
    # the graded rows kept in tennis-record.json stay as they were.
    starts = history_starts()
    days = [{"date": d, **summarise(by_date[d]), "tiers": tier_table(by_date[d]),
             "games": [dict(g, start=starts.get(str(g["key"]))) for g in sorted(by_date[d], key=lambda r: -r["confidence"])]}
            for d in sorted(by_date, reverse=True)[:REVIEW_DAYS]]

    bands = []
    for lo, hi in [(0.5, 0.55), (0.55, 0.62), (0.62, 0.70), (0.70, 1.01)]:
        g = [r for r in rows if lo <= r["confidence"] < hi]
        if g:
            bands.append({"from": lo, "to": min(hi, 1.0), **summarise(g)})

    payload = {
        "generated": now,
        "archived": len(preds), "publishedLate": late,
        "overall": summarise(rows),
        "byTour": {t: summarise([r for r in rows if r["tour"] == t]) for t in ("ATP", "WTA")},
        "tiers": tier_table(rows),
        # the Daily List's tennis picks on their own, from the day it launched
        "list": summarise([r for r in rows if r.get("list")]),
        "reserve": summarise([r for r in rows if r.get("reserve")]),
        "reserveTiers": tier_table([r for r in rows if r.get("reserve")]),
        "bands": bands,
        # per tour, 5-point bands from 55%: what the build quotes as a row's
        # live rate once a band holds build_tennis.LIVE_MIN_N graded picks
        "liveBands": live_bands(rows),
        "void": sum(1 for g in graded.values() if g["void"]),
        "days": days,
        "graded": list(graded.values()),
    }
    json.dump(payload, open(RECORD, "w"), separators=(",", ":"))
    # The page reads a script, not the JSON: dashboard.html opens off disk,
    # where fetch() is blocked. Same reason build.py writes data.js.
    view = {k: v for k, v in payload.items() if k != "graded"}
    with open(RECORD_JS, "w") as f:
        f.write("window.__TENNIS_RECORD__=" + json.dumps(view, separators=(",", ":")) + ";")

    o = payload["overall"]
    if o:
        print(f"tennis: graded {o['n']} matches, {o['accuracy']:.1%} picked the winner "
              f"(quoted {o['expected']:.1%}), {payload['void']} void, "
              f"{late} archived prices published after the start were not graded",
              file=sys.stderr)
        print_live_bands(payload["liveBands"])
    else:
        print("tennis: nothing graded yet", file=sys.stderr)


if __name__ == "__main__":
    main()
