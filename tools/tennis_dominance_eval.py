"""Tennis ratings that read how clearly a match was won (26 Dec 2026), against
the plain Elo they replace: the archive replayed in order, then ESPN's results
since it ends, priced as hard court as the live build prices them. The strength
and slope are chosen on 2023-25; 2026 is never used to choose anything. Paired
and bootstrapped. Writes nothing but its download cache.

    python3 tools/tennis_dominance_eval.py [cache dir]
"""
import json
import math
import os
import sys
from datetime import date, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import build_tennis as BT  # noqa: E402
import tune_tennis as TT  # noqa: E402

SLOPES = (0.8, 0.85, 0.9, 0.95, 1.0, 1.05, 1.1)
STRENGTHS = (0.5, 1.0, 1.5)
PAST = ("2023", "2024", "2025")


def espn_rows(tour):
    """ESPN's results since the archive ends, in load_tour's shape."""
    doc = json.load(open(os.path.join(ROOT, "tennis.json")))[tour]
    by_full, by_initial = BT.build_index(doc["ratings"])
    games, _ = BT.load_history(tour)
    lo, pairs = doc["archive"]["through"], {frozenset(p) for p in doc["archive"]["pairs"]}
    hi = (date.fromisoformat(lo) + timedelta(days=BT.BOUNDARY_DAYS)).isoformat()
    out = []
    for r in sorted(games.values(), key=lambda m: (m["date"], m.get("time") or "")):
        if r["date"] < lo or BT.is_walkover(r):
            continue
        a, b = BT.match_player(r["p0"], by_full, by_initial), BT.match_player(r["p1"], by_full, by_initial)
        if not a or not b or (r["date"] <= hi and frozenset((a, b)) in pairs):
            continue
        w = a if r["winner"] == r["p0"] else b
        out.append({"date": r["date"].replace("-", ""), "surface": "Hard", "winner": w, "loser": b if w == a else a,
                    "retired": BT.is_retirement(r.get("note")), "games": TT.games_won(r.get("note")), "espn": True,
                    "below": "qualif" in (r["round"] or "").lower(), "bo5": BT.best_of_five(tour, r["tournament"], r["round"])})
    return out


def main(cache):
    for tour in ("atp", "wta"):
        rows = TT.load_tour(tour, cache)
        for m in rows:
            m["bo5"] = m["bestOf"] == 5
        rows += espn_rows(tour)
        seen, warm = {}, []
        for m in rows:
            warm.append(min(seen.get(m["winner"], 0), seen.get(m["loser"], 0)) >= 10)
            for p in (m["winner"], m["loser"]):
                seen[p] = seen.get(p, 0) + 1
        c = json.load(open(os.path.join(ROOT, "tennis.json")))[tour]["constants"]
        replay = lambda dom: [math.exp(-x) for x in TT.run_elo(rows, c["surfaceWeight"], c["kBase"], c["retirementWeight"], dom=dom)[0]]
        five = lambda p, i: BT.five_from_three(p) if rows[i]["bo5"] else p
        main_draw = [i for i, m in enumerate(rows) if not m["below"]]
        past = [i for i in main_draw if rows[i]["date"][:4] in PAST]
        june = [i for i in main_draw if rows[i]["date"][:4] == "2026" and not rows[i].get("espn")]
        since = [i for i in main_draw if rows[i].get("espn") and warm[i]]
        base = replay(0.0)
        plain = lambda i: five(BT.dampen(base[i], BT.CONFIDENCE_SHRINK[tour]), i)
        print(f"{tour}: live is strength {TT.DOMINANCE[tour]}, slope {TT.SLOPE[tour]}")
        for dom in STRENGTHS:
            raw = replay(dom)
            loss, slope = min((sum(-math.log(five(TT.sloped(raw[i], s), i)) for i in past) / len(past), s) for s in SLOPES)
            new = lambda i: five(TT.sloped(raw[i], slope), i)
            for name, ix in (("2023-25 (chosen on)", past), ("2026 to June", june), ("since June", since), ("all 2026", june + since)):
                gain, worse = TT.paired([-math.log(new(i)) for i in ix], [-math.log(plain(i)) for i in ix])
                top = lambda f: (lambda q: f"{sum(h for _, h in q)}/{len(q)}")([(p, h) for p, h in ((max(f(i), 1 - f(i)), f(i) > 0.5) for i in ix) if p >= 0.85])
                print(f"  strength {dom} slope {slope} {name:20} n {len(ix):5} {gain:+.4f} p(worse) {worse:.3f}  85%+ {top(plain)} -> {top(new)}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, ".tenniscache"))
