"""The confidence review: is a quoted chance worth the same in every sport?

Douglas, 28 Nov 2026: "a complete re-evaluation of the model and the
confidence we are giving fixtures across all sports."

Two reads, both advisory, neither a fit (Rule 1):

1. The live record (`record-graded.json`, `tennis-record.json`,
   `sports-graded.json`): landed v quoted for every sport, by confidence
   band and by the segment each sport is known to split on (football: league
   family and the side picked; tennis: tour; the Elo sports: the pick's
   venue), with z against the quotes. Strict win test.
2. `--replay`: each Elo sport replayed with its live parameters and curve on
   the fit season, the check season (never fitted on) and this season so far,
   by venue and band. A gap that shows on the check season is the model's; a
   gap only on the record may be luck.

Writes nothing. Run: python3 tools/confidence_review.py [--replay] [--min N]
claude/model-reevaluation-2026-11-28.md
"""
import argparse
import json
import math
import os
import sys
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

BANDS = [(0.0, 0.5), (0.5, 0.6), (0.6, 0.7), (0.7, 0.8), (0.8, 0.9), (0.9, 1.0001)]
FLOORS = (0.0, 0.6, 0.7, 0.8)
SEASON = (date(2026, 7, 1), date(2027, 7, 1))
ELO_SPORTS = ("ncaab", "cfb", "nba", "nfl", "rugby")


def tally(rs):
    """(n, landed, quoted sum, z) for (confidence, landed) pairs."""
    n = len(rs)
    w = sum(1 for _, h in rs if h)
    q = sum(c for c, _ in rs)
    v = sum(c * (1 - c) for c, _ in rs)
    return n, w, q, ((w - q) / math.sqrt(v) if v > 0 else 0.0)


def line(label, rs, min_n):
    if len(rs) < min_n:
        return None
    n, w, q, z = tally(rs)
    return f"| {label} | {n:,} | {w / n:.1%} | {q / n:.1%} | {(w - q) / n * 100:+.1f} | {z:+.1f} |"


def table(title, items, min_n):
    rows = [x for x in (line(lab, rs, min_n) for lab, rs in items) if x]
    if not rows:
        return
    print(f"\n### {title}\n")
    print("| | Picks | Landed | Quoted | Gap | z |")
    print("|---|---|---|---|---|---|")
    print("\n".join(rows))


def band_label(lo, hi):
    return f"{int(lo * 100)}-{min(int(hi * 100), 100)}%" if lo else "under 50%"


def _load(name):
    try:
        with open(os.path.join(ROOT, name)) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def football_family(code):
    """Core leagues, the wider API-Football leagues, cups, internationals."""
    import engine
    code = str(code or "")
    if code.startswith("af."):
        return "wider leagues"
    m = engine.LEAGUES.get(code) or {}
    if m.get("international"):
        return "internationals"
    if m.get("cup") or not m:
        return "cups"
    return "core leagues"


def live_rows():
    """sport -> [(confidence, landed, segment, list, reserve)] from the
    graded files; nothing regraded."""
    out = {}
    for g in _load("record-graded.json").get("graded") or []:
        c = g.get("confidence")
        if c is None or not g.get("pick") or not g.get("actual"):
            continue
        seg = (football_family(g.get("league")), {"h": "home pick", "d": "draw pick", "a": "away pick"}[g["pick"]])
        out.setdefault("football", []).append((c, g["pick"] == g["actual"], seg, g.get("list"), g.get("reserve")))
    for g in _load("tennis-record.json").get("graded") or []:
        if g.get("void") or g.get("ok") is None or g.get("confidence") is None:
            continue
        out.setdefault("tennis", []).append((g["confidence"], bool(g["ok"]), (str(g.get("tour")),), g.get("list"), g.get("reserve")))
    for g in _load("sports-graded.json").get("graded") or []:
        if g.get("ok") is None or g.get("confidence") is None:
            continue
        venue = "neutral" if g.get("neutral") else ("home pick" if g.get("pick") == g.get("home") else "away pick")
        seg = (venue,)
        if g.get("neutral"):
            seg += ("neutral, listed first" if g.get("pick") == g.get("home") else "neutral, listed second",)
        out.setdefault(g["sport"], []).append((g["confidence"], bool(g["ok"]), seg, g.get("list"), g.get("reserve")))
    return out


def live(min_n):
    rows = live_rows()
    order = [s for s in ("football", "tennis", "ncaab", "cfb", "nba", "nfl", "rugby", "mlb", "wnba") if s in rows]
    print("# The confidence review: the live record\n")
    print("Landed v quoted, strict win test. z is the gap in standard errors: past 2 either way is a real gap, inside 1 is noise.")
    for floor in FLOORS:
        table(f"Every sport, {'all picks' if not floor else f'{floor:.0%}+'}",
              [(s, [(c, h) for c, h, *_ in rows[s] if c >= floor]) for s in order], min_n)
    table("Daily List picks", [(s, [(c, h) for c, h, _, li, _ in rows[s] if li]) for s in order], min_n)
    table("Reserve picks", [(s, [(c, h) for c, h, _, _, re in rows[s] if re]) for s in order], min_n)
    for s in order:
        table(f"{s}: by band", [(band_label(lo, hi), [(c, h) for c, h, *_ in rows[s] if lo <= c < hi]) for lo, hi in BANDS], min_n)
        segs = sorted({x for r in rows[s] for x in r[2]})
        items = []
        for sg in segs:
            items.append((f"{sg}, all", [(c, h) for c, h, seg, *_ in rows[s] if sg in seg]))
            items.append((f"{sg}, 60%+", [(c, h) for c, h, seg, *_ in rows[s] if sg in seg and c >= 0.6]))
            items.append((f"{sg}, 80%+", [(c, h) for c, h, seg, *_ in rows[s] if sg in seg and c >= 0.8]))
        table(f"{s}: by segment", items, min_n)


def replay(min_n):
    import sports
    params = sports.load_params()
    print("\n# The confidence review: the Elo sports replayed\n")
    print("Live parameters and curve. The check season was never fitted on; this season is a second read.")
    for sport in ELO_SPORTS:
        sp = params.get(sport) or {}
        if not sp.get("params"):
            continue
        games = [g for g in sports.history_for(sport) if g["final"]]
        preds = sports.replay(games, sp["params"])[1]
        for name, win in (("fit season", sports.FIT), ("check season", sports.CHECK), ("this season", SEASON)):
            rs = []
            for g, ph, warm in preds:
                if not warm or not sports.in_window(g, win) or g["hs"] == g["as"]:
                    continue
                p = sports.calibrate(ph, sp.get("cal"), g["when"], g.get("neutral"))
                venue = "neutral" if g.get("neutral") else ("home pick" if p >= 0.5 else "away pick")
                rs.append((max(p, 1 - p), (p >= 0.5) == (g["hs"] > g["as"]), venue))
            if not rs:
                continue
            ll = -sum(math.log(max(c if h else 1 - c, 1e-12)) for c, h, _ in rs) / len(rs)
            items = [(band_label(lo, hi), [(c, h) for c, h, _ in rs if lo <= c < hi]) for lo, hi in BANDS[1:]]
            for v in ("home pick", "away pick", "neutral"):
                items.append((f"{v}, 60-80%", [(c, h) for c, h, vv in rs if vv == v and 0.6 <= c < 0.8]))
                items.append((f"{v}, 80%+", [(c, h) for c, h, vv in rs if vv == v and c >= 0.8]))
            table(f"{sport}, {name}: {len(rs):,} games, log loss {ll:.4f}", items, min_n)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--replay", action="store_true", help="also replay the Elo sports (a few minutes)")
    ap.add_argument("--min", type=int, default=25, help="smallest cell shown")
    a = ap.parse_args()
    live(a.min)
    if a.replay:
        replay(a.min)


if __name__ == "__main__":
    main()
