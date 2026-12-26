"""Men's Grand Slam matches as best of five (26 Dec 2026): the live number for
every ATP main-draw best-of-five match on the archive, against the same number
through build_tennis.five_from_three. Paired and bootstrapped a season at a
time; no constant is fitted. Writes nothing but its download cache.

    python3 tools/tennis_best_of_five.py [cache dir]
"""
import csv
import io
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import build_tennis as BT  # noqa: E402
import tune_tennis as TT  # noqa: E402


def matches(cache):
    """tune_tennis.load_tour's ATP rows, with best_of kept."""
    out = []
    for y in TT.YEARS:
        for name, below in ((f"atp/atp_matches_{y}.csv", False),
                            (f"atp/atp_matches_{TT.EXTRA['atp']}_{y}.csv", True)):
            for r in csv.DictReader(io.StringIO(TT.fetch(name, cache))):
                score = r.get("score") or ""
                if not score or "W/O" in score or "Walkover" in score or not (r.get("best_of") or "").isdigit():
                    continue
                out.append({"date": r["tourney_date"], "surface": r["surface"] or "Hard", "winner": r["winner_name"],
                            "loser": r["loser_name"], "retired": " RET" in score, "below": below, "games": TT.games_won(score), "bo": int(r["best_of"])})
    out.sort(key=lambda x: (x["date"], not x["below"]))
    return out


def main(cache):
    rows = matches(cache)
    c = json.load(open(os.path.join(ROOT, "tennis.json")))["atp"]["constants"]
    lost = TT.run_elo(rows, c["surfaceWeight"], c["kBase"], c["retirementWeight"], dom=c.get("dominance", 0.0))[0]
    p = [BT.live_number(math.exp(-x), "atp", c) for x in lost]
    for y in ("2023", "2024", "2025", "2026"):
        ix = [i for i, m in enumerate(rows) if m["date"].startswith(y) and not m["below"] and m["bo"] == 5]
        live, new = [-math.log(p[i]) for i in ix], [-math.log(BT.five_from_three(p[i])) for i in ix]
        gain, worse = TT.paired(new, live)
        top = [(max(q, 1 - q), q > 0.5) for q in (BT.five_from_three(p[i]) for i in ix)]
        top = [t for t in top if t[0] >= 0.85]
        print(f"{y}: {len(ix)} matches, log loss {sum(live) / len(ix):.4f} -> {sum(new) / len(ix):.4f} "
              f"({gain:+.4f}, p(worse) {worse:.2f}); 85%+ landed {sum(h for _, h in top)} of {len(top)}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, ".tenniscache"))
