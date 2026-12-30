#!/usr/bin/env python3
"""Every football pick of past seasons, model against bookmaker, for the
30 Dec 2026 reserve investigation. Advisory: fits nothing, changes nothing.

    python3 tools/gap_seasons.py --out FILE.json.gz

Core leagues: five seasons joined to football-data.co.uk's average prices.
Wider API-Football leagues: finished seasons already in .afcache and this
season's day files; no price exists for past seasons there. Their rows carry
the league and numbers only, never a club or a date to the day.
"""
import gzip, json, os, sys, time
from collections import defaultdict
from datetime import date
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "tools"))
import engine as E, odds as O, replay as R, sources as S, tune
from prime_seasons import season_split


def feats(rows):
    """{(date, home, away): (rest h, rest a, games in 14 days h, a)} from the league's own dates."""
    seen, out = defaultdict(list), {}
    for d, h, a, *_ in sorted(rows):
        x = date.fromisoformat(d); f = []
        for t in (h, a):
            p = [y for y in seen[t] if y < x]
            f.append(((x - p[-1]).days if p else None, sum((x - y).days <= 14 for y in p)))
        out[(d, h, a)] = (f[0][0], f[1][0], f[0][1], f[1][1])
        seen[h].append(x); seen[a].append(x)
    return out


def replay(code, prior, test):
    f = feats(test); s = E.league_home(code)[0]
    for (d, h, a, hg, ag), lh, la, info in R.replay_league(prior, test, E.LEAGUES[code]["tier"], params={"home_s": s}):
        P = [info["rows"][t]["P"] if info["rows"][t] else 0 for t in (h, a)]
        q = E.probabilities_from_xg(lh, la)
        yield (d, h, a), dict(lh=round(lh, 3), la=round(la, 3), p=[round(q[k], 4) for k in ("home", "draw", "away")],
                              y=0 if hg > ag else 1 if hg == ag else 2, gp=P, f=f[(d, h, a)],
                              pr=[info["prior"][t] is not None for t in (h, a)])


def main():
    out, log = {"core": [], "wide": []}, []
    fns = [("check", tune.splits), ("fit", tune.splits)] + [("season", season_split(s)) for s in ("2024-25", "2023-24", "2022-23")]
    for split, fn in fns:
        saved = tune.splits; tune.splits = fn
        try:
            data = tune.load(None); usable, _ = R.coverage(data, tune.codes(), fn, split)
            for div, code in O.DIVS.items():
                if code not in usable: log.append(f"core {code} {split} not usable"); continue
                ts, ps = fn(code)[split]
                got = dict(replay(code, data[(code, ps)], data[(code, ts)]))
                px = [r for r in O.parse(O._get(O.HIST_URL.format(yy=O._yy(ts), div=div), log=log)) if r["result"] is not None]
                time.sleep(0.5)
                j = O.match(px, [((d, h, a), code, d, h, a) for (d, h, a) in got])
                for k, r in j.items():
                    out["core"].append(dict(got[k], s=ts, c=code, d=k[0], o=r["avg"], fair=[round(x, 4) for x in O.fair(r["avg"])], res=r["result"]))
                log.append(f"core {code} {ts}: {len(got)} replayed, {len(px)} priced, {len(j)} joined")
        finally:
            tune.splits = saved
    for code in sorted(S.AF_EXTRA):
        m = E.LEAGUES[code]; cur = m["season"]; prev = list(m["prev"]) + E.season_prev(m["prev"][-1], 1)
        have = {}
        for s in [cur] + prev[:3]:
            year = int(s.split("-")[0])
            if s != cur and not os.path.exists(os.path.join(S.AF_CACHE_DIR, f"{S.AF[code]}-{year}.json")): continue
            try: rows, ok = S.fetch_season(code, s, None)
            except Exception as e: log.append(f"wide {code} {s}: {type(e).__name__}"); continue
            if ok and rows: have[s] = sorted(rows)
        for ts, ps in zip([cur] + prev, prev):
            if ts not in have or ps not in have or have[ps][-1][0] >= have[ts][0][0]: continue
            n = 0
            for (d, h, a), x in replay(code, have[ps], have[ts]):
                out["wide"].append(dict(x, s=ts, c=code, d=d[:7], now=ts == cur)); n += 1
            log.append(f"wide {code} {ts}: {n} (prior {len(have[ps])})")
    out["log"] = log
    with gzip.open(sys.argv[sys.argv.index("--out") + 1], "wt") as f: json.dump(out, f, separators=(",", ":"))
    print("\n".join(log)); print(len(out["core"]), "core,", len(out["wide"]), "wide")


if __name__ == "__main__": main()
