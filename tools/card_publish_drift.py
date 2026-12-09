"""The Card's published legs read against their price at three moments (9 Dec 2026).

A question the hold replay left open (claude/card-hold-replay-2026-12-09.md):
the page re-prices every build and publishes a group the first time its picks
clear the rule, so it could take legs the moment their price drifts out (the
market learning something against them), which a replay at the first price
never sees. If so, legs published after a drift would land worst.

For every leg of every model's-picks Card group the page published (the
publication log's first snapshot, rules 11 to 14, withdrawn groups included,
the wider-rule filler left out), this reads the bookmakers' fair chance at the
leg's first real price (the pool's `priced` block), at publication (the
snapshot) and at its last pre-start price (`lastFair`), and how the legs
landed against the model and against each fair chance, split by the move
before and after publication. One row a leg (its first appearance), settled
legs only. Advisory, writes nothing unless --json.

    python3 tools/card_publish_drift.py [--since YYYY-MM-DD] [--json FILE]
"""
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))

PUB_DIR = "groupings-archive/published"
FROM = "2026-11-10"     # the real-price window: every Card leg reached the pool priced
MOVE = 0.01             # a fair chance move of a point or more counts as a move


def first_fair(row):
    """The bookmakers' fair chance at a pool row's first real price, or None."""
    pr = row.get("priced")
    if pr and pr.get("fair") is not None:
        return pr["fair"]
    if not row.get("est") and row.get("fair") is not None:
        return row["fair"]
    return None


def published_legs(items, pool, since=FROM):
    """Legs of the model's-picks Card groups in publication log items, each
    once (its first appearance), with the fair chance at three moments.
    items: (day, item) pairs; pool: {(event, pick): pool row}."""
    out, seen = [], set()
    for day, it in items:
        if day < since or it.get("kind") != "card" or "first" not in it:
            continue
        g = it["first"]
        if (g.get("rule") or g.get("cardRule") or 0) < 11 or g.get("wide"):
            continue
        for l in g.get("legs", []):
            k = (l.get("event"), l.get("pick"))
            r = pool.get(k)
            if k in seen or not r or l.get("fair") is None:
                continue
            f0 = first_fair(r)
            if f0 is None:
                continue
            seen.add(k)
            out.append({"day": day, "event": k[0], "pick": k[1], "sport": l.get("sport"),
                        "rule": g.get("rule") or g.get("cardRule"), "p": l.get("pModel", l.get("p")),
                        "fairFirst": f0, "fairPub": l["fair"], "fairLast": r.get("lastFair"),
                        "gone": bool(it.get("gone")), "source": it.get("source")})
    return out


def move_of(a, b, step=MOVE):
    """'drifted' when the fair chance fell `step` or more from a to b (the price
    lengthened), 'shortened' when it rose as much, else 'flat'."""
    if a is None or b is None:
        return None
    return "drifted" if b <= a - step else "shortened" if b >= a + step else "flat"


def tally(legs, key="p"):
    """Settled legs landed against the sum of `key`, with z."""
    s = [l for l in legs if l.get("won") is not None and l.get(key) is not None]
    if not s:
        return {"n": 0}
    w = sum(1 for l in s if l["won"]); e = sum(l[key] for l in s)
    sd = sum(l[key] * (1 - l[key]) for l in s) ** 0.5
    return {"n": len(s), "won": w, "expected": round(e, 2), "z": round((w - e) / sd, 2) if sd else None}


def read(legs):
    """The whole read: landed v the model and v each fair chance, and by move."""
    out = {"all": {k: tally(legs, k) for k in ("p", "fairFirst", "fairPub", "fairLast")}}
    for lab, a, b in (("beforePub", "fairFirst", "fairPub"), ("afterPub", "fairPub", "fairLast")):
        out[lab] = {}
        for m in ("drifted", "flat", "shortened"):
            grp = [l for l in legs if move_of(l[a], l[b]) == m]
            out[lab][m] = {"model": tally(grp, "p"), "fair": tally(grp, b)}
    by = {}
    for l in legs:
        by.setdefault(l["sport"], []).append(l)
    out["bySport"] = {s: tally(v, "p") for s, v in sorted(by.items())}
    return out


def _line(lab, t):
    if not t.get("n"):
        return f"  {lab:<34} none settled"
    return f"  {lab:<34} {t['won']:>3} of {t['n']:>3} v {t['expected']:6.2f} (z {t['z']:+.2f})"


def main(argv=None):
    argv = sys.argv if argv is None else argv
    import groupings as G
    import card_replay as CR
    since = argv[argv.index("--since") + 1] if "--since" in argv else FROM
    pool = {(r["event"], r["pick"]): r for _, r in G.pool_rows()}
    items = []
    for f in sorted(glob.glob(os.path.join(PUB_DIR, "*.json"))):
        j = json.load(open(f))
        its = j.get("items", [])
        its = its.values() if isinstance(its, dict) else its
        items += [(j.get("day", os.path.basename(f)[:10]), it) for it in its if isinstance(it, dict)]
    legs = published_legs(items, pool, since)
    by_day, _ = CR.pool_legs(since=since)
    won = {(l["event"], l["pick"]): l["won"] for ls in by_day.values() for l in ls}
    for l in legs:
        l["won"] = won.get((l["event"], l["pick"]))
    r = read(legs)
    print(f"Card legs the page published from {since} (rules 11 to 14, first appearance): {len(legs)}, "
          f"settled {r['all']['p'].get('n', 0)}")
    for k, lab in (("p", "v the model"), ("fairFirst", "v fair at the first price"),
                   ("fairPub", "v fair at publication"), ("fairLast", "v fair at the last price")):
        print(_line(lab, r["all"][k]))
    for lab, name in (("beforePub", "first price to publication"), ("afterPub", "publication to last price")):
        print(f" {name}:")
        for m in ("drifted", "flat", "shortened"):
            print(_line(f"{m}, v the model", r[lab][m]["model"]))
    print(" by sport, v the model:")
    for s, t in r["bySport"].items():
        print(_line(s, t))
    if "--json" in argv:
        with open(argv[argv.index("--json") + 1], "w") as f:
            json.dump({"read": r, "legs": legs}, f, indent=1)
    return r


if __name__ == "__main__":
    main()
