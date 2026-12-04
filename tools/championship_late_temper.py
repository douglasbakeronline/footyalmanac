#!/usr/bin/env python3
"""Championship (en.2): does the model deserve extra flattening late in the
season, when the more-played side has N or more games behind it? Extra
temperature T += k on top of the live curve. Fit on 2025-26, extra seasons
2023-24 and 2024-25, confirm 2026-27 (no late games yet). Paired bootstrap.
History only; record.json is never read.
See claude/championship-late-temper-2026-12-03.md.

    python3 tools/championship_late_temper.py
"""
import os, sys, math
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tune as T
import championship_early_temper as C

N_GRID = [34, 36, 38, 40]
K_GRID = [0.1, 0.2, 0.4]


def rows_late(prior_s, test_s):
    """Like early_temper.rows_for but g is the MORE-played side's games."""
    import replay as R, engine as E, sources as S
    from collections import defaultdict
    prior, ok1 = S.fetch_season("en.2", prior_s, None)
    test, ok2 = S.fetch_season("en.2", test_s, None)
    if not (ok1 and ok2):
        return []
    out, played, by_date = [], defaultdict(int), defaultdict(list)
    for m, lh, la, _ in R.replay_league(prior, test, 2):
        by_date[m[0]].append((m, lh, la))
    for d in sorted(by_date):
        for m, lh, la in by_date[d]:
            g = max(played[m[1]], played[m[2]])
            y = 0 if m[3] > m[4] else 1 if m[3] == m[4] else 2
            out.append((T.outcome(lh, la, E.RHO) + (y,), g))
        for m, lh, la in by_date[d]:
            played[m[1]] += 1; played[m[2]] += 1
    return out


def score(rows, base, n, k):
    per = []
    for (h, d, a, y), g in rows:
        p = (h, d, a)
        t = T.curve_T(max(p), {"a": base["a"], "b": base["b"]})
        if g >= n:
            t += k
        q = [max(x, T.EPS) ** (1.0 / t) for x in p]
        s = sum(q)
        per.append(-math.log(max(q[y] / s, T.EPS)))
    return per


def main():
    base = T.live_baseline()
    data = {s: rows_late(p, s) for s, p in C.SEASONS.items()}
    for s, r in data.items():
        ref = score(r, base, 99, 0)
        late = [v for v, x in zip(ref, r) if x[1] >= 36]
        print(f"{s}: n={len(r)} ll {T.mean(ref):.4f}; late(>=36) n={len(late)} ll {T.mean(late) if late else float('nan'):.4f}")
    best = None
    for n in N_GRID:
        for k in K_GRID:
            m = T.mean(score(data["2025-26"], base, n, k))
            if best is None or m < best[0]:
                best = (m, n, k)
    print(f"best on fit: N {best[1]} k {best[2]}")
    for n in N_GRID:
        for k in K_GRID:
            cells = []
            for s, r in data.items():
                nl = sum(1 for x in r if x[1] >= n)
                d, sd, pw = T.paired(score(r, base, n, k), score(r, base, 99, 0))
                cells.append(f"{s} [{nl} late] {d:+.4f} (p {pw:.2f})")
            print(f"N {n} k {k}: " + " | ".join(cells))


if __name__ == "__main__":
    main()
