#!/usr/bin/env python3
"""
Value singles: back any outcome where the model's price beats the bookmakers'.
Advisory: prints a report, writes nothing, changes nothing on the site.

7 Dec 2026, Douglas, after reading how Tony Bloom's syndicate bets (its own
price for every game, a single bet wherever that price and the market's
disagree, never an accumulator): "Yes" to testing that rule on the site's own
record, read by return.

    python3 tools/value_singles.py              the report
    python3 tools/value_singles.py --edge 0.10  another value line (default 0.05)

The rule: a single on home, draw or away whenever the model's chance times the
best price on file is 1 + EDGE or more. It is the first test here that bets
every outcome, not only the model's pick.

  football   every graded fixture whose archive row carried a bookmaker line
             (`predictions/<day>.json` `market`: the fair chance, the average
             and the best price of all three outcomes), one row a fixture,
             its latest copy published before kick-off; blind-spot and
             unrated rows left out
  the rest   the results ledger keeps only the pick's price, so the other
             sports are read on the model's pick alone
  handicaps  the site keeps no Asian handicap prices; draw no bet (the level
             handicap) and double chance (a half-goal start) are the nearest,
             read from `markets-record.json`'s own value rule

Return is level stakes, one unit a bet. p(loss) resamples whole days. A tally
of the scoreboard, never a fit (rule 1): it can show a rule lost, it cannot
prove one wins. claude/value-singles-2026-12-07.md has the read.
"""
import argparse, glob, gzip, json, math, os, random, sys
from collections import defaultdict

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EDGE = 0.05
UNGRADED = ("late", "timing-unverifiable")
OUTCOMES = "hda"


def _p3(p):
    if isinstance(p, dict): return [p.get("h"), p.get("d"), p.get("a")]
    return list(p or [])


def _real(prices):
    return len(prices or []) == 3 and all(isinstance(o, (int, float)) and o > 1 for o in prices)


def fixtures(archive_days, graded):
    """One row a graded, priced fixture: the latest copy published before
    kick-off that carried a bookmaker line. `archive_days` is an iterable of
    lists of archive rows; `graded` the rows of record-graded.json."""
    res = {(g["league"], g["date"], g["home"], g["away"]): g for g in graded
           if g.get("verified") not in UNGRADED and g.get("actual") in tuple(OUTCOMES)}
    seen = {}
    for day in archive_days:
        for x in day:
            m = x.get("market") or {}
            if not _real(m.get("best")) or not _real(m.get("avg")): continue
            key = (x.get("league"), x.get("date"), x.get("home"), x.get("away"))
            g = res.get(key)
            if not g: continue
            pub, ko = x.get("published") or "", x.get("kickoff") or g.get("kickoff") or ""
            if ko and pub and pub >= ko: continue
            if key in seen and seen[key]["pub"] >= pub: continue
            p = _p3((x.get("model") or {}).get("p") or x.get("p"))      # the model's own number, not the re-rated one
            if len(p) != 3 or any(v is None for v in p): continue
            seen[key] = {"day": x["date"], "league": x["league"], "p": p, "fair": _p3(m.get("p")) or None,
                         "best": list(m["best"]), "avg": list(m["avg"]), "pub": pub,
                         "actual": OUTCOMES.index(g["actual"]), "books": m.get("books") or 0,
                         "blind": bool(x.get("celtic") or x.get("unrated"))}
    return sorted(seen.values(), key=lambda r: (r["day"], r["league"]))


def value_bets(rows, price="best", lo=EDGE, hi=None, outcomes=(0, 1, 2), omin=1.0, omax=None, fav=None):
    """[(day, profit a unit, model chance)] for every outcome whose value at
    the best price sits in [lo, hi); settled at `price` ("best" or "avg")."""
    out = []
    for r in rows:
        for i in outcomes:
            v = r["p"][i] * r["best"][i] - 1
            if v < lo or (hi is not None and v >= hi): continue
            o = r[price][i]
            if o < omin or (omax is not None and o >= omax): continue
            if fav is not None:
                if not r.get("fair"): continue
                if (r["fair"][i] == max(r["fair"])) != fav: continue
            out.append((r["day"], (o - 1) if r["actual"] == i else -1.0, r["p"][i]))
    return out


def pick_bets(rows, price="best", lo=None, hi=None, floor=0.60):
    """The model's own pick at `floor`+, by how far the model sits above the
    bookmakers' fair chance (lo <= gap < hi): the mirror of the value rule."""
    out = []
    for r in rows:
        if not r.get("fair"): continue
        i = max(range(3), key=lambda k: r["p"][k])
        gap = r["p"][i] - r["fair"][i]
        if r["p"][i] < floor or (lo is not None and gap < lo) or (hi is not None and gap >= hi): continue
        o = r[price][i]
        out.append((r["day"], (o - 1) if r["actual"] == i else -1.0, r["p"][i]))
    return out


def p_loss(bets, reps=3000, seed=7):
    """The share of day resamples that end behind."""
    by = defaultdict(float)
    for b in bets: by[b[0]] += b[1]
    days = list(by.values())
    if not days: return None
    rnd, k, neg = random.Random(seed), len(days), 0
    for _ in range(reps):
        neg += sum(days[rnd.randrange(k)] for _ in range(k)) < 0
    return round(neg / reps, 3)


def tally(bets):
    n = len(bets)
    if not n: return {"n": 0}
    return {"n": n, "won": sum(1 for b in bets if b[1] > 0), "expected": round(sum(b[2] for b in bets), 1),
            "profit": round(sum(b[1] for b in bets), 1), "ret": round(sum(b[1] for b in bets) / n, 4),
            "pLoss": p_loss(bets)}


def log_loss(rows, key):
    rs = [r for r in rows if r.get(key)]
    return round(-sum(math.log(max(r[key][r["actual"]], 1e-6)) for r in rs) / len(rs), 4) if rs else None


def ledger_bets(ledger_rows, which="first", edge=EDGE):
    """{sport: {"value": bets, "rest": bets}} for the other sports: the
    model's pick at the best (else the average) price of its first or last
    pre-start copy."""
    out = defaultdict(lambda: {"value": [], "rest": []})
    for r in ledger_rows:
        if r.get("sport") == "football" or r.get("result") not in ("won", "lost"): continue
        pr = r.get(which) or {}
        o = pr.get("b") or pr.get("o")
        if not o or o <= 1: continue
        k = "value" if r["conf"] * o - 1 >= edge else "rest"
        out[r["sport"]][k].append((r["date"], (o - 1) if r["result"] == "won" else -1.0, r["conf"]))
    return out


def load(repo=HERE):
    with open(os.path.join(repo, "record-graded.json")) as f: graded = json.load(f)["graded"]
    def days():
        for path in sorted(glob.glob(os.path.join(repo, "predictions", "*.json"))):
            with open(path) as f: a = json.load(f)
            yield a if isinstance(a, list) else (a.get("fixtures") or a.get("rows") or [])
    rows = fixtures(days(), graded)
    try:
        with gzip.open(os.path.join(repo, "results-ledger.json.gz"), "rt") as f: ledger = json.load(f)["rows"]
    except OSError: ledger = []
    try:
        with open(os.path.join(repo, "markets-record.json")) as f: markets = json.load(f).get("markets") or {}
    except OSError: markets = {}
    return rows, ledger, markets


def _line(name, t):
    if not t.get("n"): return f"  {name:32s} none"
    return (f"  {name:32s} {t['n']:5d} bets  {t['won']:5d} won (model expected {t['expected']:.0f})  "
            f"{t['profit']:+8.1f} units  {t['ret']:+.1%} a bet  p(loss) {t['pLoss']:.2f}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--edge", type=float, default=EDGE)
    ap.add_argument("--repo", default=HERE)
    a = ap.parse_args(argv)
    rows, ledger, markets = load(a.repo)
    clean = [r for r in rows if not r["blind"]]
    if not clean:
        print("no priced, graded football fixtures found"); return 1
    e = a.edge
    print(f"Football: {len(clean)} graded fixtures with a bookmaker line, {clean[0]['day']} to {clean[-1]['day']}")
    print(f"  log loss on those fixtures: model {log_loss(clean, 'p')}, bookmakers {log_loss(clean, 'fair')} (lower is better)\n")
    print(f"Value singles, any outcome, value {e:.0%}+ at the best price")
    for price in ("best", "avg"):
        print(_line(f"settled at the {price} price", tally(value_bets(clean, price, e))))
    print("By the size of the value (best price)")
    for name, lo, hi in (("0 to 5", 0, .05), ("5 to 10", .05, .10), ("10 to 20", .10, .20), ("20 and over", .20, None), ("no value", -9, 0)):
        print(_line(name, tally(value_bets(clean, "best", lo, hi))))
    print(f"By outcome (value {e:.0%}+, best price)")
    for name, oc in (("home", (0,)), ("draw", (1,)), ("away", (2,))):
        print(_line(name, tally(value_bets(clean, "best", e, outcomes=oc))))
    print(f"By price (value {e:.0%}+, best price)")
    for name, lo, hi in (("under 1.50", 1, 1.5), ("1.50 to 2.00", 1.5, 2), ("2.00 to 3.00", 2, 3), ("3.00 to 5.00", 3, 5), ("5.00 and over", 5, None)):
        print(_line(name, tally(value_bets(clean, "best", e, omin=lo, omax=hi))))
    print(f"The bookmakers' favourite or not (value {e:.0%}+, best price)")
    for name, fv in (("their favourite", True), ("not their favourite", False)):
        print(_line(name, tally(value_bets(clean, "best", e, fav=fv))))
    print("By month")
    for mth in sorted({r["day"][:7] for r in clean}):
        print(_line(mth, tally(value_bets([r for r in clean if r["day"][:7] == mth], "best", e))))
    print("\nThe mirror: the model's pick at 60%+, by the model's lead over the bookmakers (best price)")
    for name, lo, hi in (("5+ under them", None, -.05), ("0 to 5 under", -.05, 0), ("0 to 5 above", 0, .05), ("5 to 10 above", .05, .10), ("10+ above", .10, None)):
        print(_line(name, tally(pick_bets(clean, "best", lo, hi))))
    if ledger:
        print(f"\nOther sports, the model's pick (results ledger, first pre-start price, value {e:.0%}+ v the rest)")
        for sport, d in sorted(ledger_bets(ledger, "first", e).items()):
            print(_line(f"{sport}, value", tally(d["value"])))
            print(_line(f"{sport}, the rest", tally(d["rest"])))
    if markets:
        print("\nHandicap stand-ins and the other football markets, markets.py's own value rule (best UK price)")
        for k, m in markets.items():
            g = ((m.get("gate") or {}).get("value")) or {}
            if g.get("n"):
                print(f"  {m.get('name', k)[:32]:32s} {g['n']:5d} bets  {g.get('retBest', 0):+.1%} a bet  p(loss) {g.get('pLoss')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
