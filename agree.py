"""The Daily List's agreement rule (30 Dec 2026).

Douglas, shown that list picks at that day's bars landed 214 of 240 (89%) where
the bookmakers also gave them 80%+ and 55 of 72 (76%) where they did not, with
the same split over five football seasons (176 of 198 v 126 of 164): "Yes".

A pick is on the Daily List when the model rates it MODEL_MIN or more, nothing
the list excludes for blindness applies, and the bookmakers' average price gives
it BOOK_MIN or more (a price of MAX_ODDS or shorter, taking MARGIN off). The
rest of the clean picks are the reserve, a pick no bookmaker has priced among
them. The model's number is never touched: this decides the list, not a rating.

Each pipeline works out `own` (the model's half of the rule) and the old
`reserve`, then calls `settle`. The prices are the last build's (the committed
pool files) until groupings.py has read this build's; deploy.yml then runs this
file, which settles today's archives and the page's data again, before ledger.py
and the archive commit. ON = False puts back the model-only bars.
claude/list-agreement-2026-12-30.md
"""
import glob, gzip, json, os, sys
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
ON = True
FROM = "2026-12-31"      # the first whole UK day listed under the rule
MODEL_MIN, BOOK_MIN = 0.80, 0.80
MARGIN = 1.045           # taken off one side's price, as the ledger read did
MAX_ODDS = 1 / (BOOK_MIN * MARGIN)      # 1.196
FRESH_H = 12             # a groupings-data.js older than this is not this build's
DAYS = range(-1, 5)      # the pool files read: yesterday to four days ahead


def key(sport, home, away):
    return f"{sport}|{str(home or '').lower()}|{str(away or '').lower()}"


def agrees(odds):
    """True when a bookmaker price gives the pick BOOK_MIN or more."""
    try: o = float(odds)
    except (TypeError, ValueError): return False
    return 1.0 <= o <= MAX_ODDS


def _time(s):
    try: d = datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    except ValueError: return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def prices(here=HERE, now=None):
    """{sport|home|away: [(pick, average price, day)]}, this build's prices first."""
    now = now or datetime.now(timezone.utc)
    out = {}
    try:
        text = open(os.path.join(here, "groupings-data.js"), encoding="utf-8").read()
        d = json.loads(text[text.index("{"):text.rindex("}") + 1])
        at = _time(d.get("generated"))
        if at and abs((now - at).total_seconds()) <= FRESH_H * 3600:
            for k, q in (d.get("prices") or {}).items():
                if q.get("o"): out.setdefault(k, []).append((q.get("p"), q["o"], None))
    except (OSError, ValueError):
        pass
    for n in DAYS:
        day = (now + timedelta(days=n)).date().isoformat()
        try:
            with gzip.open(os.path.join(here, "groupings-archive", f"pool-{day}.json.gz"), "rt", encoding="utf-8") as f:
                legs = json.load(f).get("legs") or []
        except (OSError, ValueError):
            continue
        for l in legs:
            o = l.get("lastOdds") or (None if l.get("est") else l.get("odds")) or (l.get("priced") or {}).get("odds")
            pl, ev = l.get("players") or [], str(l.get("event") or "").split(" v ")
            h, a = (pl if len(pl) == 2 else (l["home"], l["away"]) if l.get("home") and l.get("away") else ev if len(ev) == 2 else (None, None))
            if o and h and a: out.setdefault(key(l.get("sport"), h, a), []).append((l.get("pick"), o, day))
    return out


def price(table, sport, home, away, pick, day=None):
    """The pick's average price, or None. A pool price is read only for a game
    within a day of its own date, so a rematch never lends its price."""
    for p, o, d in table.get(key(sport, home, away)) or []:
        if p != pick: continue
        if d and day and abs((datetime.fromisoformat(d) - datetime.fromisoformat(day[:10])).days) > 1: continue
        return o
    return None


def settle(row, odds):
    """Set `list` and `reserve` on a row that carries `own`. A row with no `own`
    (an older archive, or a draw) is left alone."""
    if not ON or "own" not in row: return row
    clean = bool(row["own"] or row.get("list") or row.get("reserve"))
    row["list"] = bool(row["own"] and agrees(odds))
    row["reserve"] = clean and not row["list"]
    if row["own"]: row["why"] = None if row["list"] else "doubt" if odds else "unpriced"
    return row


def football(g, table):
    """A football row as build.py holds it (sides as dicts) or archives it (names)."""
    nm = lambda t: t.get("name") if isinstance(t, dict) else t
    p = g.get("p") or {}
    side = max(("h", "d", "a"), key=lambda k: p.get(k) or 0)
    if side == "d": return g
    h, a = nm(g.get("home")), nm(g.get("away"))
    o = price(table, "football", h, a, h if side == "h" else a, g.get("date"))
    if not o:       # the board's own bookmaker average
        avg = (g.get("market") or {}).get("avg") or []
        o = avg["hda".index(side)] if len(avg) == 3 else None
    return settle(g, o)


def tennis(m, table):
    return settle(m, price(table, "tennis", m.get("playerA"), m.get("playerB"), m.get("pick"), m.get("date")))


def sport(g, table):
    return settle(g, price(table, g.get("sport"), g.get("home"), g.get("away"), g.get("pick"), g.get("when")))


def now_list(sp, conf, odds):
    """Whether a past list or reserve pick would be on the list under today's rule."""
    return bool((conf or 0) >= MODEL_MIN and agrees(odds) and not (sp == "ncaab" and float(odds) < 1.05))


def _start(kind, r):
    if kind == "football": return _time(r["kickoff"]) if r.get("kickoff") else _time(f"{r['date']}T00:00:00Z")
    if kind == "tennis": return _time(f"{r['date']}T{r.get('time') or '00:00'}:00Z")
    return _time(r.get("when"))


def main(here=HERE, now=None):
    """Settle the newest archive of each pipeline and the page's data at this
    build's prices. A game that has started keeps what it was published with."""
    if not ON: return 0
    now = now or datetime.now(timezone.utc)
    table, n = prices(here, now), {}
    todo = (("football", "predictions", football), ("tennis", "predictions-tennis", tennis), ("sports", "predictions-sports", sport))
    for kind, folder, fn in todo:
        files = sorted(glob.glob(os.path.join(here, folder, "20??-??-??.json")))
        if not files: continue
        rows = json.load(open(files[-1]))
        for r in rows:
            t = _start(kind, r)
            if t and t > now and "own" in r:
                was = r.get("list"); fn(r, table)
                c = n.setdefault(kind, [0, 0, 0]); c[0] += bool(r["own"]); c[1] += r["list"]; c[2] += bool(was) != r["list"]
        with open(files[-1], "w") as f: json.dump(rows, f, separators=(",", ":"))
    for name in ("tennis-data.js", "sports-data.js"):
        path = os.path.join(here, name)
        try:
            text = open(path).read(); i, j = text.index("{"), text.rindex("}") + 1
            d = json.loads(text[i:j])
        except (OSError, ValueError):
            continue
        for m in d.get("matches") or []: tennis(m, table)
        for sp in (d.get("sports") or {}).values():
            for g in sp.get("games") or []: sport(g, table)
        with open(path, "w") as f: f.write(text[:i] + json.dumps(d, separators=(",", ":")) + text[j:])
    path = os.path.join(here, "data.json")
    if os.path.exists(path):
        d = json.load(open(path))
        for day in d.get("days") or []:
            for g in day.get("games") or []: football(g, table)
        with open(path, "w") as f: json.dump(d, f, separators=(",", ":"))
    print("agreement: " + ("; ".join(f"{k} {a} at the model's 80%+, {b} the bookmakers back too, {c} moved" for k, (a, b, c) in n.items()) or "nothing to settle")
          + f"; {len(table)} games priced", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
