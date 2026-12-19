#!/usr/bin/env python3
"""Championship (en.2): opponent-adjusted (strength-of-schedule) season ratings.
The live model reads a side's attack and defence as goals for / against per
game over the league rate, with no account of who it played. Idea: solve the
ratings jointly (a side's goals for = rate x its attack x the opponents'
defence, iterated), then shrink as `strength_from_table` does. `lam` mixes
raw (0) and adjusted (1). Fit 2025-26, extra seasons 2023-24 and 2024-25,
confirm 2026-27, paired bootstrap against live. History only; record.json is
never read. See claude/championship-schedule-2026-12-18.md.

    python3 tools/championship_schedule.py
"""
import os, sys
from collections import defaultdict
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import engine as E, replay as R, tune as T, sources as S

SEASONS = {"2023-24": "2022-23", "2024-25": "2023-24", "2025-26": "2024-25", "2026-27": "2025-26"}
LAMS = [0.5, 1.0]
ITERS = 6


def adjusted_table_ratings(matches, lam, k):
    """Like E.strength_from_table but opponent-adjusted by `lam`."""
    tbl = E.build_table(matches)
    base = E.strength_from_table(tbl, k=k)
    if lam == 0 or not matches:
        return tbl, base
    mu = E.league_goal_rate(tbl)
    att = {t: 1.0 for t in tbl}
    dfn = {t: 1.0 for t in tbl}
    for _ in range(ITERS):
        na, nd = {}, {}
        for t, r in tbl.items():
            exp_f = exp_a = 0.0
            for _d, h, a, hg, ag in matches_of[id(matches)][t]:
                opp = a if h == t else h
                exp_f += mu * dfn[opp]
                exp_a += mu * att[opp]
            na[t] = (r["GF"] / exp_f) if exp_f else 1.0
            nd[t] = (r["GA"] / exp_a) if exp_a else 1.0
        att, dfn = na, nd
    out = {}
    for t, r in tbl.items():
        p = r["P"]
        w = p / (p + k)
        raw_a = (r["GF"] / p) / mu
        raw_d = (r["GA"] / p) / mu
        a_ = w * ((1 - lam) * raw_a + lam * att[t]) + (1 - w)
        d_ = w * ((1 - lam) * raw_d + lam * dfn[t]) + (1 - w)
        out[t] = {"att": min(max(a_, E.ATT_BOUNDS[0]), E.ATT_BOUNDS[1]),
                  "def": min(max(d_, E.DEF_BOUNDS[0]), E.DEF_BOUNDS[1])}
    return tbl, out


matches_of = {}


def index(matches):
    d = defaultdict(list)
    for m in matches:
        d[m[1]].append(m); d[m[2]].append(m)
    matches_of[id(matches)] = d


def replay(prior, test, lam, tier=2):
    shrink, blend_k = E.SHRINK_FULL_SEASON, E.BLEND_K
    ptbl = E.build_table(prior)
    mu = E.league_goal_rate(ptbl)
    prior_rt = E.strength_from_table(ptbl, k=shrink)
    by_date = defaultdict(list)
    for m in test:
        by_date[m[0]].append(m)
    running = []
    for d in sorted(by_date):
        cur, tbl = {}, E.build_table(running)
        if running:
            index(running)
            _, cur = adjusted_table_ratings(running, lam, shrink)
        for m in by_date[d]:
            _, h, a, hg, ag = m
            rows = {t: tbl.get(t) for t in (h, a)}
            rate = {t: E.blend(prior_rt.get(t, R.NEUTRAL), cur.get(t),
                               rows[t]["P"] if rows[t] else 0, k=blend_k) for t in (h, a)}
            fh = E.form_factor(E.form_points(rows[h], n=5), cap=E.FORM_MAX)
            fa = E.form_factor(E.form_points(rows[a], n=5), cap=E.FORM_MAX)
            lh, la = E.expected_goals(rate[h]["att"], rate[h]["def"], rate[a]["att"],
                                      rate[a]["def"], mu, tier=tier, form_h=fh, form_a=fa,
                                      ha_scale=1.0, adj_h=1.0, adj_a=1.0)
            yield m, lh, la
        running.extend(by_date[d])


def losses(prior, test, lam, base):
    per = []
    for m, lh, la in replay(prior, test, lam):
        y = 0 if m[3] > m[4] else 1 if m[3] == m[4] else 2
        h, d, a = T.outcome(lh, la, E.RHO)
        t = T.curve_T(max(h, d, a), {"a": base["a"], "b": base["b"]})
        q = [max(x, T.EPS) ** (1.0 / t) for x in (h, d, a)]
        per.append(-__import__("math").log(max(q[y] / sum(q), T.EPS)))
    return per


def main():
    base = T.live_baseline()
    for s, ps in SEASONS.items():
        prior, ok1 = S.fetch_season("en.2", ps, None)
        test, ok2 = S.fetch_season("en.2", s, None)
        if not (ok1 and ok2):
            print(s, "unavailable"); continue
        test = [m for m in test if m[3] is not None]
        ref = losses(prior, test, 0.0, base)
        cells = []
        for lam in LAMS:
            d, sd, pw = T.paired(losses(prior, test, lam, base), ref)
            cells.append(f"lam {lam}: {d:+.4f} (p(worse) {pw:.2f})")
        print(f"{s} n={len(test)} live ll {T.mean(ref):.4f} | " + " | ".join(cells), flush=True)


if __name__ == "__main__":
    main()
