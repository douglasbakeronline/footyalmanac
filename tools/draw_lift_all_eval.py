"""All-league draw lift and rho by tier / total goals (Ben, 12 Dec 2026).
Run: python3 tools/draw_lift_all_eval.py  (tune.load, cached in /tmp/work)"""
import sys, pickle, random, os, math
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import tune, engine as E
P = '/tmp/work/data.pkl'
if os.path.exists(P): data = pickle.load(open(P, 'rb'))
else:
    os.makedirs('/tmp/work/cache', exist_ok=True)
    data = tune.load('/tmp/work/cache'); pickle.dump(data, open(P, 'wb'))
rows = {s: tune.lambdas(data, s, meta=True) for s in ('fit', 'check')}
print({s: len(v) for s, v in rows.items()}, flush=True)
def raws(split, rho_fn=None, lift=0.0, width=0.30):
    out = []
    for lh, la, y, code, *_ in rows[split]:
        rho = rho_fn(lh, la, code) if rho_fn else E.RHO
        h, d, a = tune.outcome(lh, la, rho)
        if lift:
            d *= 1 + lift * max(0.0, width - abs(h - a)) / width
            s = h + d + a; h, d, a = h/s, d/s, a/s
        out.append((h, d, a, y))
    return out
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
    return round(sum(d)/N, 4), sum(1 for m in ms if m > 0)/n
live = E.CALIBRATION
tier = lambda c: E.LEAGUES[c]["tier"] if c in E.LEAGUES else 9
base = {s: raws(s) for s in rows}
bp = {s: tune.score_raw(base[s], cal=live)[0] for s in rows}
V = [('lift .05', dict(lift=0.05)), ('lift .10', dict(lift=0.10)), ('lift .20', dict(lift=0.20)),
     ('lift -.10', dict(lift=-0.10)),
     ('rho t1 -.03', dict(rho_fn=lambda l, a, c: -0.03 if tier(c) == 1 else E.RHO)),
     ('rho t1 -.09', dict(rho_fn=lambda l, a, c: -0.09 if tier(c) == 1 else E.RHO)),
     ('rho lower -.03', dict(rho_fn=lambda l, a, c: -0.03 if tier(c) > 1 else E.RHO)),
     ('rho lower -.09', dict(rho_fn=lambda l, a, c: -0.09 if tier(c) > 1 else E.RHO)),
     ('rho x tot', dict(rho_fn=lambda l, a, c: E.RHO * 2.7 / (l + a))),
     ('rho x tot^-1 inv', dict(rho_fn=lambda l, a, c: E.RHO * (l + a) / 2.7))]
for name, kw in V:
    rs = {s: raws(s, **kw) for s in rows}
    _, a, b = fitcal(rs['fit'])
    out = [(m, [(s,) + boot(tune.score_raw(rs[s], cal=c)[0], bp[s]) for s in rows])
           for m, c in (('live', live), ('refit', {'a': a, 'b': b}))]
    print(name, out, flush=True)
