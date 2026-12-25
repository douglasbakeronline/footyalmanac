#!/usr/bin/env python3
"""Championship (en.2): a two-season prior.
The live model opens a season on last season's shrunk table rating alone. Idea:
for a side that also played the season before that, mix in that older rating
with weight `g` (a longer memory: one season's goals are noisy over 46 games).
Newcomers to the league keep the live treatment. Fit 2025-26, extra season
2024-25, confirm 2026-27, paired bootstrap against live. History only;
record.json is never read. See claude/championship-prior2-2026-12-25.md.

    python3 tools/championship_prior2.py
"""
import os, sys, math
from collections import defaultdict
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import engine as E, replay as R, tune as T, sources as S

# test season: (prior season, season before that)
SEASONS = {"2024-25": ("2023-24", "2022-23"), "2025-26": ("2024-25", "2023-24"),
           "2026-27": ("2025-26", "2024-25")}
GS = [0.15, 0.30, 0.50, 0.70, 1.00]


def prior_rating(p1, p2, g):
    t1 = E.build_table(p1)
    r1 = E.strength_from_table(t1, k=E.SHRINK_FULL_SEASON)
    if g == 0 or not p2:
        return t1, r1
    r2 = E.strength_from_table(E.build_table(p2), k=E.SHRINK_FULL_SEASON)
    out = {}
    for t, r in r1.items():
        o = r2.get(t)
        out[t] = r if o is None else {"att": (1 - g) * r["att"] + g * o["att"],
                                       "def": (1 - g) * r["def"] + g * o["def"]}
    return t1, out


def losses(p1, p2, test, g, base, tier=2):
    shrink, blend_k = E.SHRINK_FULL_SEASON, E.BLEND_K
    ptbl, prior_rt = prior_rating(p1, p2, g)
    mu = E.league_goal_rate(ptbl)
    by_date = defaultdict(list)
    for m in test:
        by_date[m[0]].append(m)
    running, per = [], []
    for d in sorted(by_date):
        tbl = E.build_table(running)
        cur = E.strength_from_table(tbl, k=shrink) if running else {}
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
            y = 0 if hg > ag else 1 if hg == ag else 2
            ph, pd, pa = T.outcome(lh, la, E.RHO)
            tt = T.curve_T(max(ph, pd, pa), {"a": base["a"], "b": base["b"]})
            q = [max(x, T.EPS) ** (1.0 / tt) for x in (ph, pd, pa)]
            per.append(-math.log(max(q[y] / sum(q), T.EPS)))
        running.extend(by_date[d])
    return per


def main():
    base = T.live_baseline()
    for s, (s1, s2) in SEASONS.items():
        p1, ok1 = S.fetch_season("en.2", s1, None)
        p2, ok2 = S.fetch_season("en.2", s2, None)
        test, ok3 = S.fetch_season("en.2", s, None)
        if not (ok1 and ok2 and ok3):
            print(s, "unavailable"); continue
        test = [m for m in test if m[3] is not None]
        ref = losses(p1, p2, test, 0.0, base)
        cells = []
        for g in GS:
            d, sd, pw = T.paired(losses(p1, p2, test, g, base), ref)
            cells.append(f"g {g}: {d:+.4f} (p(worse) {pw:.2f})")
        print(f"{s} n={len(test)} live ll {T.mean(ref):.4f} | " + " | ".join(cells), flush=True)


if __name__ == "__main__":
    main()
