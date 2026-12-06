"""In-season league goal rate (Ben, 5 Dec 2026).
The replay (and live build) price every match with the PRIOR season's league
goal rate mu. Test: mu_t = (K*mu_prior + n*mu_running)/(K+n), n = team-matches
played so far this season (2 per match). K=inf is live. Calibration refitted
per setting (rule 4) as well as the live curve.
Run: python3 tools/mu_blend_eval.py  (fetches via tune.load, cached in /tmp/work)"""
import sys, pickle, random, os
from collections import defaultdict
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import tune, replay as R, engine as E
P = '/tmp/work/data.pkl'
if os.path.exists(P): data = pickle.load(open(P, 'rb'))
else:
    os.makedirs('/tmp/work/cache', exist_ok=True)
    data = tune.load('/tmp/work/cache'); pickle.dump(data, open(P, 'wb'))
orig = R.replay_league
def make(K):
    def rl(prior, test, tier, params=None):
        p = params or {}
        shrink = p.get("shrink", E.SHRINK_FULL_SEASON); blend_k = p.get("blend_k", E.BLEND_K)
        form_cap = p.get("form_cap", E.FORM_MAX); form_n = p.get("form_n", 5)
        ha_scale = p.get("ha_scale", 1.0); home_s = p.get("home_s", 1.0)
        ptbl = E.build_table(prior); mu0 = E.league_goal_rate(ptbl)
        prior_rt = E.strength_from_table(ptbl, k=shrink)
        for t, r in (p.get("extra_prior") or {}).items(): prior_rt.setdefault(t, r)
        by_date = defaultdict(list)
        for m in test: by_date[m[0]].append(m)
        running = []; gf = 0; n = 0
        for d in sorted(by_date):
            tbl = E.build_table(running)
            cur = E.strength_from_table(tbl, k=shrink) if running else {}
            mu = (K * mu0 + gf) / (K + n) if running else mu0   # gf goals over n team-matches
            for m in by_date[d]:
                _, h, a, hg, ag = m
                rows = {t: tbl.get(t) for t in (h, a)}
                rate = {t: E.blend(prior_rt.get(t, R.NEUTRAL), cur.get(t),
                                   rows[t]["P"] if rows[t] else 0, k=blend_k) for t in (h, a)}
                fh = E.form_factor(E.form_points(rows[h], n=form_n), cap=form_cap)
                fa = E.form_factor(E.form_points(rows[a], n=form_n), cap=form_cap)
                lh, la = E.expected_goals(rate[h]["att"], rate[h]["def"], rate[a]["att"], rate[a]["def"],
                                          mu, tier=tier, form_h=fh, form_a=fa, ha_scale=ha_scale,
                                          adj_h=home_s, adj_a=1.0 / home_s)
                yield m, lh, la, {"mu": mu, "rows": rows, "prior": {}, "current": {}, "form_n": form_n}
            for x in by_date[d]: gf += x[3] + x[4]; n += 2
            running.extend(by_date[d])
    return rl
def raws(split, K=None):
    R.replay_league = make(K) if K else orig
    try: return tune.raw_probs(tune.lambdas(data, split))
    finally: R.replay_league = orig
def fitcal(rw):
    best = None
    for a in [x/100 for x in range(95, 176, 5)]:
        for b in [-0.6, -0.45, -0.3, -0.15, 0]:
            per, _, _ = tune.score_raw(rw, cal={'a': a, 'b': b}); m = sum(per)/len(per)
            if best is None or m < best[0]: best = (m, a, b)
    return best
def boot(x, y, n=1000):
    d = [a-b for a, b in zip(x, y)]; r = random.Random(1); N = len(d)
    ms = [sum(d[r.randrange(N)] for _ in range(N))/N for _ in range(n)]
    return round(sum(d)/N, 4), sum(1 for m in ms if m > 0)/n, N
live = E.CALIBRATION
base = {s: raws(s) for s in ('fit', 'check')}
bp = {s: tune.score_raw(base[s], cal=live)[0] for s in base}
for K in [200, 500, 1000, 2000]:
    rw = {s: raws(s, K) for s in base}
    for mode in ('live', 'refit'):
        cal = live if mode == 'live' else (lambda f: {'a': f[1], 'b': f[2]})(fitcal(rw['fit']))
        print(K, mode, cal, [(s,) + boot(tune.score_raw(rw[s], cal=cal)[0], bp[s]) for s in base], flush=True)
