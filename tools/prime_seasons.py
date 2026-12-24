#!/usr/bin/env python3
"""
Prime's football rule replayed on past seasons with football-data.co.uk prices.
Advisory: prints a report, writes a file only with --out, changes nothing on
the site. 1 Dec 2026, Douglas, after the November review: "is prime selection
the absolute best example of proven returns? or can it be bettered?" and, to
a five-season replay with the opposition condition beside it, "yes".

    python3 tools/prime_seasons.py                    fit season (2025-26) and check season (2026-27 to date)
    python3 tools/prime_seasons.py --seasons 2022-23,2023-24,2024-25   past seasons too, each with the
                                                      season before as its prior (as card_legs_history.py)
    python3 tools/prime_seasons.py --from-history card-legs-history.json
                                                      offline: the legs tune.yml commits (two seasons,
                                                      the Card's gate, so 1.15+ and the bookmakers' 60%+ only)
    python3 tools/prime_seasons.py --out FILE

Prime on the page (`PRIME` in index.html, claude/prime-filter-2026-11-28.md)
is a Daily List pick at 80%+ priced 1.10 to 1.40, the college sports left
out. It was drawn from one month of the results ledger and is measured on
that month: 63 of 72, +3.8%, level without thirteen NFL and rugby winners
(claude/rules-back-test-2026-12-01.md in the claude.ai Project). The ledger
cannot say more. Football is the one sport with a free price history, so
this replays the football half of the rule on whole seasons:

  model     the walk-forward replay's number for the pick, live calibration
            applied (odds.model_probs over tune.lambdas): what the site would
            have quoted that morning
  price     football-data's average price for the model's pick; the best
            price is the file's maximum where it is plausibly real (odds.best)
  result    the final result; a draw is a loss

and reads these cuts of the picks priced 1.10 to 1.40, each by season and
pooled, with a day-resampled chance of a loss:

  band        every pick in the price band, whatever the model says: what the
              price band alone returns
  prime       the model at 80%+ (as the row reads, so 79.5%)
  primeOpp9   prime, and the opposition priced 9 or longer (the Edge flag's
              first line, claude/edge-flag-2026-11-10.md)
  primeNear   prime, and the model no more than 5 points above the bookmakers
  opp9        the opposition at 9 or longer, any model number
  model75     the band under the bar, 75 to 80%: is 80 a line or a slope?

and since 24 Dec 2026 (Douglas: fixtures "that are going to win, have good
odds, and maybe even will win by a considerable margin"):

  homeFav     the model backs the home side at 1.20 to 1.30 with the
              opposition at 9 or longer: the "Home banker" filter's rule
  awayFav     the same, away: the comparison
  homeShort   the same at home, 1.10 to 1.19: the comparison under it
  homeLong    the same at home, 1.31 to 1.40: the comparison over it

each with how many won by two goals or more, and what the home side returned
on football-data's Asian handicap line (backing the distance itself).

What it cannot replay: the Daily List's own bar (a tested rate of 80%, the
blind-spot exclusions) is not rebuilt here, so "prime" is the model's number
alone; and football-data's leagues are the main leagues of eleven countries
(odds.DIVS), not the list's whole football board. Rule 1 holds: nothing is
fitted. Standard library only.
"""
import json, os, random, sys, time
from collections import defaultdict
from datetime import datetime, timezone
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import engine as E, odds as O, tune

PRICE = (1.10, 1.40)        # PRIME.lo, PRIME.hi in index.html, both ends in
MODEL_MIN = 0.795           # PRIME.conf 80 as the row reads (rounded)
OPP_MIN = 9.0               # the Edge flag's opposition line before 11 Nov 2026
ABOVE_MAX = 0.05            # the 5-point line (MAX_ABOVE_BOOK, UPSET.gap)

# Pre-registered on 1 Dec 2026, before the three past seasons were read (the
# fit and check seasons at 1.15+ were, from card-legs-history.json; the note
# has them). A cut "holds" when, pooled at the best price, it has GATE_N legs,
# a positive return and a day-resampled p(loss) of GATE_P or less, and is
# ahead in GATE_SEASONS of the seasons that gave it SEASON_MIN_N legs. The
# Edge flag's own standard (ahead in four seasons of five).
GATE_N, GATE_P, GATE_SEASONS, SEASON_MIN_N = 250, 0.10, 4, 20

# Pre-registered on 24 Dec 2026, before any past season was read for this cut.
# It was drawn from this autumn's ledger, so 2026-27 cannot test it: homeFav
# "holds" only on the four completed seasons, 2022-23 to 2025-26, at HOME_N+
# legs, a positive return at the best price with p(loss) HOME_P or less, and
# ahead in HOME_SEASONS of the four. The other home and away cuts are there
# to be read beside it and cannot pass in its place.
HOME_PRICE, HOME_TEST = (1.20, 1.30), ("2022-23", "2023-24", "2024-25", "2025-26")
HOME_N, HOME_P, HOME_SEASONS = 200, 0.10, 3
opp9_ = lambda l: (l.get("opp") or 0) >= OPP_MIN
home_ = lambda l: l.get("side") == "h" and opp9_(l)

CUTS = {
    "band": lambda l: True,
    "prime": lambda l: l["model"] >= MODEL_MIN,
    "primeOpp9": lambda l: l["model"] >= MODEL_MIN and (l.get("opp") or 0) >= OPP_MIN,
    "primeNear": lambda l: l["model"] >= MODEL_MIN and l["model"] < l["fair"] + ABOVE_MAX,
    "opp9": lambda l: (l.get("opp") or 0) >= OPP_MIN,
    "model75": lambda l: 0.745 <= l["model"] < MODEL_MIN,
    "homeFav": lambda l: home_(l) and HOME_PRICE[0] <= l["price"] <= HOME_PRICE[1],
    "awayFav": lambda l: l.get("side") == "a" and opp9_(l) and HOME_PRICE[0] <= l["price"] <= HOME_PRICE[1],
    "homeShort": lambda l: home_(l) and l["price"] < HOME_PRICE[0],
    "homeLong": lambda l: home_(l) and l["price"] > HOME_PRICE[1],
}


def in_band(price):
    return price is not None and PRICE[0] <= price <= PRICE[1]


def prime_legs(pairs):
    """(model probs, price row) -> the model's pick where its average price is
    in Prime's band. No bookmaker floor: Prime reads the model and the price."""
    out = []
    for mp, r in pairs:
        pick = max(range(3), key=lambda i: mp[i])
        if pick == 1: continue
        price = r["avg"][pick]
        if not in_band(price): continue
        out.append({"date": r["date"], "code": r["code"], "home": r["home"], "away": r["away"],
                    "side": "h" if pick == 0 else "a", "model": mp[pick], "fair": O.fair(r["avg"])[pick],
                    "price": price, "best": O.best(r)[pick], "won": r["result"] == pick,
                    "opp": r["avg"][2 if pick == 0 else 0], **by_distance(r, pick)})
    return out


def ah_return(margin, line, price):
    """What one unit returns on an Asian handicap: `margin` the backed side's
    goals less the other's, `line` its handicap (-1.5 gives a start of one and
    a half away). A quarter line is two half stakes on the lines beside it."""
    if abs(line * 2 - round(line * 2)) > 1e-9:
        return (ah_return(margin, line - 0.25, price) + ah_return(margin, line + 0.25, price)) / 2
    m = margin + line
    return price if m > 1e-9 else 1.0 if m > -1e-9 else 0.0


def by_distance(r, pick):
    """The picked side's winning margin and its handicap return, where the
    file has them ({} otherwise)."""
    g, ah = r.get("goals"), r.get("ah")
    if not g: return {}
    margin = g[0] - g[1] if pick == 0 else g[1] - g[0]
    out = {"margin": margin}
    if ah:
        i, line = (0, ah["line"]) if pick == 0 else (1, -ah["line"])
        avg, mx = ah["avg"][i], ah["max"][i]
        mx = mx if mx <= avg * O.MAX_SANE else avg
        out.update(ahLine=line, ahPrice=avg, ahRet=ah_return(margin, line, avg), ahRetBest=ah_return(margin, line, mx))
    return out


def _ret(L, key):
    return sum((l.get(key) or l["price"]) if l["won"] else 0.0 for l in L) / len(L) - 1


def p_loss(L, key, n=4000, seed=7):
    """The share of day resamples whose level-stake return is nil or worse."""
    return p_loss_of([(l["date"], ((l.get(key) or l["price"]) if l["won"] else 0.0) - 1) for l in L], n, seed)


def p_loss_of(profits, n=4000, seed=7):
    days = defaultdict(list)
    for d, x in profits: days[d].append(x)
    days = list(days.values())
    if not days: return None
    rnd, bad = random.Random(seed), 0
    for _ in range(n):
        tot = cnt = 0
        for d in rnd.choices(days, k=len(days)):
            tot += sum(d); cnt += len(d)
        bad += tot / cnt <= 0
    return round(bad / n, 3)


def summary(L):
    if not L: return {"n": 0}
    n = len(L)
    return {"n": n, "won": sum(l["won"] for l in L), "landed": round(sum(l["won"] for l in L) / n, 4),
            "model": round(sum(l["model"] for l in L) / n, 4), "fair": round(sum(l["fair"] for l in L) / n, 4),
            "price": round(sum(l["price"] for l in L) / n, 3),
            "roi": round(_ret(L, "price"), 4), "roiBest": round(_ret(L, "best"), 4),
            "pLoss": p_loss(L, "price"), "pLossBest": p_loss(L, "best"), **distance(L)}


def distance(L):
    """Won by two or more, and the handicap's return, on the legs that carry them."""
    out, M, A = {}, [l for l in L if l.get("margin") is not None], [l for l in L if l.get("ahRet") is not None]
    if M: out["by2"] = {"n": len(M), "won": sum(l["margin"] >= 2 for l in M)}
    if A:
        k = len(A)
        out["handicap"] = {"n": k, "line": round(sum(l["ahLine"] for l in A) / k, 2), "price": round(sum(l["ahPrice"] for l in A) / k, 3),
                           "roi": round(sum(l["ahRet"] for l in A) / k - 1, 4), "roiBest": round(sum(l["ahRetBest"] for l in A) / k - 1, 4),
                           "pLossBest": p_loss_of([(l["date"], l["ahRetBest"] - 1) for l in A])}
    return out


def home_verdict(by_season):
    """homeFav's own gate, on the completed seasons it was not drawn from."""
    per = {s: summary([l for l in by_season[s] if CUTS["homeFav"](l)]) for s in HOME_TEST if s in by_season}
    p = summary([l for s in per for l in by_season[s] if CUTS["homeFav"](l)])
    ahead = sum(1 for c in per.values() if c["n"] and c["roiBest"] > 0)
    ok = p["n"] >= HOME_N and p["roiBest"] > 0 and p["pLossBest"] <= HOME_P and ahead >= HOME_SEASONS
    return {"holds": bool(ok), "seasonsAhead": ahead, "seasonsRead": len(per), **p}


def cuts_of(L):
    return {name: summary([l for l in L if f(l)]) for name, f in CUTS.items()}


def verdict(per_season, pooled):
    """The gate, per cut: per_season is {season: cuts_of(...)}, pooled cuts_of(every leg)."""
    out = {}
    for name in CUTS:
        p = pooled.get(name) or {"n": 0}
        read = [c[name] for c in per_season.values() if (c.get(name) or {}).get("n", 0) >= SEASON_MIN_N]
        ahead = sum(1 for c in read if c["roiBest"] > 0)
        ok = (p["n"] >= GATE_N and p["roiBest"] > 0 and p["pLossBest"] is not None and p["pLossBest"] <= GATE_P
              and ahead >= GATE_SEASONS)
        out[name] = {"holds": bool(ok), "n": p["n"], "roiBest": p.get("roiBest"), "pLossBest": p.get("pLossBest"),
                     "seasonsRead": len(read), "seasonsAhead": ahead}
    return out


def pairs_for(split, splits_fn, log):
    """One season's (model probs, price row) pairs: fetch, rate, price, join.
    The first half of card_legs_history.replay_split, kept apart so this tool
    cannot disturb the Monday report; splits_fn stands in for tune.splits
    while it runs (tune.load and tune.lambdas read it)."""
    saved = tune.splits; tune.splits = splits_fn
    try:
        data = tune.load(None)
        preds = O.model_probs(tune.lambdas(data, split, meta=True))
        prices, season = [], None
        for div, code in O.DIVS.items():
            if code not in E.LEAGUES: continue
            s = splits_fn(code)[split][0]
            if "-" not in s: continue
            season = season or s
            prices += O.parse(O._get(O.HIST_URL.format(yy=O._yy(s), div=div), log=log))
            time.sleep(1.0)
    finally:
        tune.splits = saved
    prices = [r for r in prices if r["result"] is not None]
    joined = O.match(prices, [((c, d, h, a), c, d, h, a) for (c, d, h, a) in preds])
    return season, len(prices), [(preds[k], r) for k, r in joined.items()]


def season_split(season):
    """A tune.splits stand-in for one past season (card_legs_history.season_split)."""
    prior = E.season_prev(season)[0]
    return lambda code: {"season": (season, prior)}


def from_history(path):
    """{season: legs in Prime's band} from card-legs-history.json. Its legs
    passed the Card's gate (the bookmakers' 60%+ at 1.15 to 1.90), so the
    1.10 to 1.15 picks and any pick the bookmakers rate under 60% are missing."""
    with open(path) as f: d = json.load(f)
    return {s["season"]: [l for l in s.get("legs") or [] if in_band(l.get("price"))]
            for s in d["seasons"].values() if s.get("legs")}


def show(label, cuts):
    pct = lambda x: "n/a" if x is None else f"{x * 100:+.1f}%"
    print(f"\n{label}")
    for name, c in cuts.items():
        if not c.get("n"): print(f"  {name:10s} none"); continue
        print(f"  {name:10s} {c['won']:4d} of {c['n']:4d} ({c['landed'] * 100:.1f}%)  model {c['model'] * 100:.1f}  bookmakers {c['fair'] * 100:.1f}"
              f"  avg price {c['price']:.2f}  return {pct(c['roi'])} (p(loss) {c['pLoss']})  at best {pct(c['roiBest'])} (p(loss) {c['pLossBest']})"
              + (f"  by 2+ {c['by2']['won']} of {c['by2']['n']}" if c.get("by2") else "")
              + (f"  handicap {c['handicap']['line']:+.2f} at {c['handicap']['price']:.2f}: {pct(c['handicap']['roi'])}, best {pct(c['handicap']['roiBest'])} (p(loss) {c['handicap']['pLossBest']})" if c.get("handicap") else ""))


def report_of(by_season, partial=False):
    per = {s: cuts_of(L) for s, L in by_season.items()}
    pooled = cuts_of([l for L in by_season.values() for l in L])
    return {"generated": datetime.now(timezone.utc).isoformat(timespec="seconds"), "source": "football-data.co.uk",
            "rule": {"price": list(PRICE), "modelMin": MODEL_MIN, "oppMin": OPP_MIN, "aboveMax": ABOVE_MAX},
            "gate": {"n": GATE_N, "pLossBest": GATE_P, "seasonsAhead": GATE_SEASONS, "seasonMinN": SEASON_MIN_N},
            "partial": partial, "seasons": per, "pooled": pooled, "verdict": verdict(per, pooled),
            "homeFav": home_verdict(by_season)}


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    arg = lambda k: argv[argv.index(k) + 1] if k in argv else None
    log, by_season, partial = [], {}, False
    if arg("--from-history"):
        by_season, partial = from_history(arg("--from-history")), True
        print("from the Card's legs file: 1.15+ and the bookmakers' 60%+ only, so a partial read")
    else:
        for split in ("fit", "check"):
            season, priced, pairs = pairs_for(split, tune.splits, log)
            by_season[season] = prime_legs(pairs)
            print(f"{season}: {priced} priced matches, {len(pairs)} joined, {len(by_season[season])} picks at {PRICE[0]:.2f} to {PRICE[1]:.2f}")
        for s in [x for x in (arg("--seasons") or "").split(",") if x]:
            try:
                season, priced, pairs = pairs_for("season", season_split(s), log)
            except Exception as e:      # a season with no data on either source is reported, not fatal
                print(f"{s}: not replayed ({e})"); continue
            by_season[season] = prime_legs(pairs)
            print(f"{season}: {priced} priced matches, {len(pairs)} joined, {len(by_season[season])} picks at {PRICE[0]:.2f} to {PRICE[1]:.2f}")
    by_season = dict(sorted(by_season.items()))
    rep = report_of(by_season, partial)
    for s, c in rep["seasons"].items(): show(s, c)
    show(f"pooled, {len(by_season)} seasons", rep["pooled"])
    print(f"\nthe gate: {GATE_N}+ legs pooled, a positive return at the best price, p(loss) {GATE_P} or less, ahead in {GATE_SEASONS} seasons of those with {SEASON_MIN_N}+ legs")
    for name, v in rep["verdict"].items():
        print(f"  {name:10s} {'HOLDS' if v['holds'] else 'does not hold'}: {v['n']} legs, at best "
              f"{'n/a' if v['roiBest'] is None else format(v['roiBest'] * 100, '+.1f') + '%'}, p(loss) {v['pLossBest']}, ahead in {v['seasonsAhead']} of {v['seasonsRead']} seasons")
    h = rep["homeFav"]
    print(f"\nhomeFav on {', '.join(HOME_TEST)}: {HOME_N}+ legs, ahead at the best price, p(loss) {HOME_P} or less, ahead in {HOME_SEASONS} of 4")
    if h["n"]:
        show(f"  {'HOLDS' if h['holds'] else 'does not hold'}: ahead in {h['seasonsAhead']} of {h['seasonsRead']}", {"homeFav": h})
    rep["log"] = log[-20:]
    if arg("--out"):
        with open(arg("--out"), "w") as f: json.dump(rep, f, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
