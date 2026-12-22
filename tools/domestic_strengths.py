#!/usr/bin/env python3
"""How big is the gap between a country's divisions? (22 Dec 2026, Douglas on
Barnet v Leicester City: "surely Leicester ... would be favourite".) Advisory.

    python3 tools/domestic_strengths.py [--data DIR] [--json FILE]

engine.LEAGUES carries a hand-set strength per division, and a cup tie between
two divisions is priced off the ratio. Within a league it cancels out, so no
league replay can test it. This one prices past cup ties (FA Cup, League Cup,
DFB-Pokal, Copa del Rey, Coppa Italia; openfootball, public domain) through
the live engine as of their own morning: each side's prior season, carried
across if it moved division, blended with this season's games to the day
before, form, then engine.cup_match. The result is the score at 90 minutes, so
a tie settled in extra time or on penalties counts as the draw it was
(tune_domestic_cups.py drops those ties, which removes draws and overstates
the gaps, and rates every club as its division's average).

One number is fitted: `g`, the stretch of every gap, s' = top x (s / top) ** g
inside a country (1 = the hand-set values), with the shrink on conversion
(`k`, live 10) beside it. Fitted on seasons to FIT_LAST, checked on the ones
after, never the other way round. Nothing is written to the engine and
nothing here reads record.json. Standard library only.
"""
import argparse, glob, io, json, math, os, random, re, sys, tarfile, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import engine as E
import sources as S

REPOS = ("england", "deutschland", "espana", "italy")
FILES = {"en.1": "1-premierleague", "en.2": "2-championship", "en.3": "3-league1", "en.4": "4-league2",
         "en.5": "5-nationalleague", "de.1": "1-bundesliga", "de.2": "2-bundesliga2", "de.3": "3-liga3",
         "es.1": "1-liga", "es.2": "2-liga2", "it.1": "1-seriea", "it.2": "2-serieb"}
REPO_OF = {"en": "england", "de": "deutschland", "es": "espana", "it": "italy"}
CUPS = {"en.fa": ("england", "facup"), "en.lc": ("england", "eflcup"), "de.cup": ("deutschland", "cup"),
        "es.cup": ("espana", "cup"), "it.cup": ("italy", "cup")}
SEASONS = ["2018-19", "2019-20", "2020-21", "2021-22", "2022-23", "2023-24", "2024-25", "2025-26"]
FIT_LAST = "2023-24"
MIN_PLAYED = 10          # a side with no prior season needs this many games to be rated
G_GRID = [round(1 + 0.1 * i, 1) for i in range(21)]
K_GRID = [10.0, 5.0, 0.0]
MONTHS = {m: i + 1 for i, m in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split())}
_DATE = re.compile(r"^\s*\[?(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun)[a-z]*\.?\s+(?:([A-Z][a-z]{2})[a-z]*[\s/]+(\d{1,2})|(\d{1,2})\.?\s+([A-Z][a-z]{2}))")
_SCORE = re.compile(r"(?:(\d+)-(\d+)\s+pen\.?\s+)?(\d+)-(\d+)(\s+a\.?e\.?t\.?)?(?:\s*\((\d+)-(\d+)(?:,\s*\d+-\d+)?\))?")


def fetch(root):
    os.makedirs(root, exist_ok=True)
    for r in REPOS:
        if not os.path.isdir(os.path.join(root, f"{r}-master")):
            data = urllib.request.urlopen(f"https://codeload.github.com/openfootball/{r}/tar.gz/refs/heads/master", timeout=90).read()
            tarfile.open(fileobj=io.BytesIO(data)).extractall(root, filter="data")


def parse(text, season):
    """[(date, home, away, hg, ag)] at 90 minutes, from either line shape
    ("A v B 2-1 (1-0)" and "A 2-1 (1-0) B")."""
    y0, out, day = int(season[:4]), [], None
    for line in text.splitlines():
        if not line.strip() or line.lstrip().startswith(("=", "#", "▪", "»", "(")):
            continue
        d = _DATE.match(line)
        m = _SCORE.search(line)
        if d and not m:
            mon, dd = MONTHS.get(d.group(1) or d.group(4)), int(d.group(2) or d.group(3))
            if mon:
                day = f"{y0 if mon >= 7 else y0 + 1:04d}-{mon:02d}-{dd:02d}"
            continue
        if not m or not day:
            continue
        left = re.sub(r"^\s*(\d{1,2}[:.]\d{2})?\s*", "", line[:m.start()]).strip()
        right = re.sub(r"\s*\[.*$", "", line[m.end():]).strip()
        if " v " in left:
            home, away = (x.strip() for x in left.split(" v ", 1))
        else:
            home, away = left, right
        if not home or not away:
            continue
        hg, ag = int(m.group(3)), int(m.group(4))
        if m.group(5):                       # extra time: the bracket holds the 90-minute score
            if m.group(6) is None:
                continue
            hg, ag = int(m.group(6)), int(m.group(7))
        out.append((day, home, away, hg, ag))
    return out


def load(root):
    leagues, ties = {}, []
    for s in SEASONS:
        for code, f in FILES.items():
            p = os.path.join(root, f"{REPO_OF[code[:2]]}-master", s, f + ".txt")
            if os.path.exists(p):
                rows = parse(open(p, encoding="utf-8", errors="replace").read(), s)
                if rows:
                    leagues[(code, s)] = sorted(rows)
        for cup, (repo, f) in CUPS.items():
            p = os.path.join(root, f"{repo}-master", s, f + ".txt")
            if os.path.exists(p):
                ties += [(s, cup, *r) for r in parse(open(p, encoding="utf-8", errors="replace").read(), s)]
    return leagues, ties


def key(name):
    return S._norm(name)


def cases(leagues, ties):
    """Every tie between two divisions on file, its two ratings ready to price."""
    where, prior, mu, tbl_cache = {}, {}, {}, {}
    for (code, s), rows in leagues.items():
        t = E.build_table([(d, key(h), key(a), x, y) for d, h, a, x, y in rows])
        prior[(code, s)] = E.strength_from_table(t)
        mu[(code, s)] = E.league_goal_rate(t)
        for n in t:
            where.setdefault((code[:2], s), {})[n] = code
    out, skip = [], {}

    def side(name, land, s, day):
        n = key(name)
        code = where.get((land, s), {}).get(n)
        if not code:
            return None
        ps = SEASONS[SEASONS.index(s) - 1] if SEASONS.index(s) else None
        pc = where.get((land, ps), {}).get(n)
        k = (code, s, day)
        if k not in tbl_cache:
            t = E.build_table([(d, key(h), key(a), x, y) for d, h, a, x, y in leagues[(code, s)] if d < day])
            tbl_cache[k] = (t, E.strength_from_table(t) if t else {})
        t, cur = tbl_cache[k]
        row = t.get(n)
        played = row["P"] if row else 0
        if pc:
            pr = E.transfer_rating(prior[(pc, ps)][n], pc, code)
        elif played >= MIN_PLAYED:
            pr = {"att": 1.0, "def": 1.0}
        else:
            return None
        return code, E.blend(pr, cur.get(n), played), E.form_factor(E.form_points(row)), mu.get((code, ps), 1.35)

    for s, cup, day, h, a, hg, ag in ties:
        x, y = side(h, cup[:2], s, day), side(a, cup[:2], s, day)
        if not x or not y:
            skip["unplaced or unrated"] = skip.get("unplaced or unrated", 0) + 1
            continue
        out.append({"season": s, "cup": cup, "date": day, "home": h, "away": a, "hl": x[0], "al": y[0],
                    "hr": x[1], "ar": y[1], "fh": x[2], "fa": y[2], "mu": (x[3] + y[3]) / 2,
                    "res": "h" if hg > ag else "a" if hg < ag else "d"})
    return out, skip


def stretch(code, g):
    top = E.LEAGUES[code[:2] + ".1"]["strength"]
    return top * (E.LEAGUES[code]["strength"] / top) ** g


def price(c, g=1.0, k=10.0):
    f = lambda x: stretch(x, g)
    p = E.cup_match(c["hr"], f(c["hl"]), c["ar"], f(c["al"]), c["mu"], tier=E.LEAGUES[c["cup"]]["tier"],
                    form_h=c["fh"], form_a=c["fa"], frame_k=k)
    return {"h": p["home"], "d": p["draw"], "a": p["away"]}


def losses(cs, **kw):
    return [-math.log(max(price(c, **kw)[c["res"]], 1e-9)) for c in cs]


def paired(new, old, reps=4000, seed=17):
    d = [a - b for a, b in zip(new, old)]
    rng, n = random.Random(seed), len(d)
    worse = sum(1 for _ in range(reps) if sum(rng.choices(d, k=n)) > 0)
    return sum(d) / n, worse / reps


def upper(cs, **kw):
    """The higher division's side: (ties, model's mean chance, share it won)."""
    q = w = n = 0
    for c in cs:
        up = "h" if E.LEAGUES[c["hl"]]["strength"] > E.LEAGUES[c["al"]]["strength"] else "a"
        n, q, w = n + 1, q + price(c, **kw)[up], w + (c["res"] == up)
    return n, q / max(n, 1), w / max(n, 1)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=os.path.join(ROOT, ".domesticcupcache"))
    ap.add_argument("--json")
    a = ap.parse_args(argv)
    fetch(a.data)
    leagues, ties = load(a.data)
    allc, skip = cases(leagues, ties)
    cross = [c for c in allc if c["hl"] != c["al"]]
    fit = [c for c in cross if c["season"] <= FIT_LAST]
    chk = [c for c in cross if c["season"] > FIT_LAST]
    print(f"{len(ties)} cup ties, {len(allc)} with both sides rated, {len(cross)} across divisions; skipped {skip}")
    print(f"fit {len(fit)} (to {FIT_LAST}), check {len(chk)} (after)\n")
    base = losses(fit)
    best = None
    for k in K_GRID:
        line = []
        for g in G_GRID:
            m = sum(losses(fit, g=g, k=k)) / len(fit)
            line.append(f"{g}:{m:.4f}")
            if best is None or m < best[0]:
                best = (m, g, k)
        print(f"fit k={k:g}  " + " ".join(line))
    _, g, k = best
    print(f"\nlive g 1.0, k 10: fit {sum(base) / len(base):.4f}; best g {g}, k {k:g}: {best[0]:.4f}")
    rows = {}
    for name, cs in (("fit", fit), ("check", chk), ("check England", [c for c in chk if c["cup"][:2] == "en"]),
                     ("check elsewhere", [c for c in chk if c["cup"][:2] != "en"])):
        if not cs:
            continue
        old, new = losses(cs), losses(cs, g=g, k=k)
        m, pw = paired(new, old)
        n, q0, won = upper(cs)
        _, q1, _ = upper(cs, g=g, k=k)
        rows[name] = {"n": n, "old": sum(old) / n, "new": sum(new) / n, "delta": m, "pWorse": pw,
                      "upperOld": q0, "upperNew": q1, "upperWon": won}
        print(f"{name}: n {n}, log loss {sum(old) / n:.4f} -> {sum(new) / n:.4f} ({m:+.4f}, p(worse) {pw:.3f}); "
              f"higher side won {won:.1%}, live said {q0:.1%}, fitted {q1:.1%}")
    if a.json:
        json.dump({"g": g, "k": k, "rows": rows}, open(a.json, "w"), indent=1)
    return best, rows


if __name__ == "__main__":
    main()
