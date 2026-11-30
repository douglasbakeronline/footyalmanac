"""The Elo sports' 30 Nov 2026 additions against what was live before them.

Three additions to `sports.Elo`, each carried in `sports.json` `params`:

- `oppMix` (`sports.OPP_MIX`, college basketball and college football): the
  summer pull goes towards the level of the sides a team played last season,
  not towards 1500 for everyone.
- `earlyK` / `earlyN` (`sports.EARLY_K`, now college football and rugby too):
  a team's first games after the summer move its rating further.
- `hfaPool` (`sports.HFA_POOL`, rugby's club pool): a home advantage of the
  pool's own.

BEFORE below is each sport's parameters and curve as live to 30 Nov 2026; the
variant is whatever `sports.json` holds now. Both are replayed over the same
committed history (`history-sports/`) and compared, paired and bootstrapped,
on the fit season (in sample, shown for the record), the check season (rule 3
gates and the 65%+ honesty guard) and this season's games so far (a second
read, never used to fit anything). The live record is not read.

Advisory only: writes nothing. Run: python3 tools/elo_extras_eval.py
        python3 tools/elo_extras_eval.py --only rugby
"""
import math
import os
import sys
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import sports  # noqa: E402

SEASON = (date(2026, 7, 1), date(2027, 7, 1))   # this season's games, a second read

BEFORE = {
    "ncaab": {"params": {"k": 32, "hfa": 100, "regress": 0.25, "mov": 1, "earlyK": 1.5, "earlyN": 6},
              "cal": {"a": -0.063, "b": 0.9106, "early": {"a": 0.3151, "b": 1.0099, "nb": 0.7085},
                      "months": [11, 12], "neutral0": True}},
    "cfb": {"params": {"k": 32, "hfa": 50, "regress": 0.25, "mov": 1}, "cal": {"a": 0.0462, "b": 1.0467}},
    "rugby": {"params": {"k": 12, "hfa": 100, "regress": 0.0, "mov": 1}, "cal": None},
}
BANDS = ((0.5, 0.6), (0.6, 0.7), (0.7, 0.8), (0.8, 0.9), (0.9, 1.01))


def rows_for(games, sp, win):
    """(game, calibrated home chance) for warm decided games in a window."""
    out = []
    for g, ph, warm in sports.replay(games, sp["params"])[1]:
        if warm and sports.in_window(g, win) and g["hs"] != g["as"]:
            out.append((g, sports.calibrate(ph, sp.get("cal"), g["when"], g.get("neutral"))))
    return out


def loss(rows):
    return [-math.log(max(p if g["hs"] > g["as"] else 1 - p, 1e-12)) for g, p in rows]


def picks(rows):
    """(confidence, landed, game) for each game's pick."""
    return [(max(p, 1 - p), (g["hs"] > g["as"]) == (p >= 0.5), g) for g, p in rows]


def tally(ps):
    n = len(ps)
    if not n:
        return None
    w, q = sum(1 for c, hit, _ in ps if hit), sum(c for c, _, _ in ps)
    v = sum(c * (1 - c) for c, _, _ in ps)
    return {"n": n, "landed": w / n, "quoted": q / n, "z": (w - q) / math.sqrt(v) if v else 0.0}


def gap65(ps):
    """Quoted minus landed on 65%+ picks: positive is over-quoting."""
    t = tally([x for x in ps if x[0] >= 0.65])
    return (t["quoted"] - t["landed"]) if t else 0.0


def compare(games, before, after, win):
    a, b = rows_for(games, before, win), rows_for(games, after, win)
    la, lb = loss(a), loss(b)
    mu, _, pw = sports.paired(lb, la) if la else (0.0, 0.0, 1.0)
    pa, pb = picks(a), picks(b)
    return {"n": len(la), "before": sum(la) / max(len(la), 1), "after": sum(lb) / max(len(lb), 1),
            "gain": -mu, "pWorse": pw, "accBefore": tally(pa), "accAfter": tally(pb),
            "gapBefore": gap65(pa), "gapAfter": gap65(pb), "picksBefore": pa, "picksAfter": pb}


def fmt(t):
    return f"{t['n']:5}  landed {t['landed']:.1%}  quoted {t['quoted']:.1%}  z {t['z']:+.2f}" if t else "    -"


def report(sport, say=print):
    after = sports.load_params().get(sport) or {}
    before = BEFORE[sport]
    games = [g for g in sports.history_for(sport) if g["final"]]
    say(f"\n{sports.SPORTS[sport]['name']}: {len(games)} games")
    say(f"  before {before['params']}  curve {before['cal']}")
    say(f"  after  {after.get('params')}  curve {after.get('cal')}")
    verdict = None
    for name, win in (("fit (in sample)", sports.FIT), ("check", sports.CHECK), ("this season", SEASON)):
        r = compare(games, before, after, win)
        if not r["n"]:
            continue
        line = (f"\n  {name}: {r['n']} games, log loss {r['before']:.4f} -> {r['after']:.4f} (gain {r['gain']:+.4f}, "
                f"p(worse) {r['pWorse']:.2f}), picked the winner {r['accBefore']['landed']:.1%} -> "
                f"{r['accAfter']['landed']:.1%}, 65%+ quoted minus landed {r['gapBefore']:+.3f} -> {r['gapAfter']:+.3f}")
        if name == "check":
            verdict = (r["n"] >= sports.MIN_HOLDOUT and r["pWorse"] <= sports.MAX_P_WORSE
                       and r["gain"] >= sports.MIN_GAIN and abs(r["gapAfter"]) <= abs(r["gapBefore"]) + 0.01)
            line += f"  {'PASS' if verdict else 'fail'}"
        say(line)
        for lo, hi in BANDS:
            for tag, ps in (("before", r["picksBefore"]), ("after", r["picksAfter"])):
                say(f"    {int(lo * 100)}-{min(int(hi * 100), 100):3}% {tag:6} {fmt(tally([x for x in ps if lo <= x[0] < hi]))}")
        pools = sorted({g["pool"] for _, _, g in r["picksAfter"]})
        if len(pools) > 1:
            for pool in pools:
                for tag, ps in (("before", r["picksBefore"]), ("after", r["picksAfter"])):
                    say(f"    pool {pool:5} 65%+ {tag:6} {fmt(tally([x for x in ps if x[2]['pool'] == pool and x[0] >= 0.65]))}")
    return verdict


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    only = argv[argv.index("--only") + 1].split(",") if "--only" in argv else list(BEFORE)
    return {s: report(s) for s in only if s in BEFORE}


if __name__ == "__main__":
    main()
