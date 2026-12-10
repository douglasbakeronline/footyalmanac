#!/usr/bin/env python3
"""Championship (en.2): do midweek fixtures (Tue-Fri) behave differently from
weekend ones (Sat, Sun, Mon)? Two untested ideas on top of the live model and
live calibration: (A) a home log-odds shift on midweek games (home share moves),
(B) extra temperature T += k on midweek games. Fit on 2025-26, extra seasons
2023-24 and 2024-25, confirm 2026-27. Paired bootstrap. History only;
record.json is never read. See claude/championship-midweek-2026-12-10.md.

    python3 tools/championship_midweek.py
"""
import os, sys, math, datetime
from collections import defaultdict
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import engine as E, replay as R, tune as T, sources as S

SEASONS = {"2023-24": "2022-23", "2024-25": "2023-24", "2025-26": "2024-25", "2026-27": "2025-26"}
SHIFTS = [-0.20, -0.10, -0.05, 0.05, 0.10, 0.20]
KS = [0.1, 0.2, 0.4]


def rows_for(prior_s, test_s):
    prior, ok1 = S.fetch_season("en.2", prior_s, None)
    test, ok2 = S.fetch_season("en.2", test_s, None)
    if not (ok1 and ok2):
        return []
    out = []
    for m, lh, la, _ in R.replay_league(prior, test, 2):
        wd = datetime.date.fromisoformat(m[0]).weekday()   # Mon 0 .. Sun 6
        y = 0 if m[3] > m[4] else 1 if m[3] == m[4] else 2
        out.append((T.outcome(lh, la, E.RHO) + (y,), 1 if wd in (1, 2, 3, 4) else 0))
    return out


def score(rows, base, shift=0.0, k=0.0):
    per = []
    for (h, d, a, y), mid in rows:
        p = [h, d, a]
        if mid and shift:
            p = [h * math.exp(shift), d, a * math.exp(-shift)]
            s = sum(p); p = [x / s for x in p]
        t = T.curve_T(max(p), {"a": base["a"], "b": base["b"]})
        if mid:
            t += k
        q = [max(x, T.EPS) ** (1.0 / t) for x in p]
        s = sum(q)
        per.append(-math.log(max(q[y] / s, T.EPS)))
    return per


def main():
    base = T.live_baseline()
    data = {s: rows_for(p, s) for s, p in SEASONS.items()}
    for s, r in data.items():
        if not r:
            print(s, "unavailable"); continue
        mid = [x for x in r if x[1]]
        ref = score(r, base)
        m_ll = [v for v, x in zip(ref, r) if x[1]]
        w_ll = [v for v, x in zip(ref, r) if not x[1]]
        def shares(rs):
            n = len(rs) or 1
            return "H %.1f D %.1f A %.1f" % tuple(100.0 * sum(1 for x in rs if x[0][3] == i) / n for i in range(3))
        def pred(rs):
            n = len(rs) or 1
            return "H %.1f D %.1f A %.1f" % tuple(100.0 * sum(x[0][i] for x in rs) / n for i in range(3))
        print(f"{s}: n={len(r)} midweek {len(mid)} ll {T.mean(m_ll):.4f} v weekend {T.mean(w_ll):.4f}")
        print(f"   midweek actual {shares(mid)} | predicted {pred(mid)}")
        print(f"   weekend actual {shares([x for x in r if not x[1]])} | predicted {pred([x for x in r if not x[1]])}")
    fit = data["2025-26"]
    print("\nA: home shift on midweek; delta v live (p(worse)), midweek-games only differ")
    for sh in SHIFTS:
        cells = []
        for s, r in data.items():
            if r:
                d, sd, pw = T.paired(score(r, base, sh), score(r, base))
                cells.append(f"{s} {d:+.4f} (p {pw:.2f})")
        print(f"shift {sh:+.2f}: " + " | ".join(cells))
    print("\nB: extra temperature on midweek")
    for k in KS:
        cells = []
        for s, r in data.items():
            if r:
                d, sd, pw = T.paired(score(r, base, 0, k), score(r, base))
                cells.append(f"{s} {d:+.4f} (p {pw:.2f})")
        print(f"k {k}: " + " | ".join(cells))


if __name__ == "__main__":
    main()
