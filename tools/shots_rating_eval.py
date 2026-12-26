"""Do football ratings built on shots as well as goals call results better?
(26 Dec 2026, claude/shots-rating-2026-12-26.md). Advisory, writes nothing.

Every division football-data.co.uk gives shot counts for, walked forward with
the live engine (replay.replay_league) and shots.add, the build's own code:
the conversion comes from the prior season, form reads real results and the
answer scored is the real result. Chosen on four pooled fit seasons, the
curve refitted beside every candidate, then read on the season being played
with rule 3's gates. No bookmaker column is read.

The mix and the shrink were chosen on 26 Dec 2026 (the note's table). This asks
what else moves beside them, one change at a time: the season before last in
the prior (`older`), the home edge, form, the draw term and the prior's hold;
then the best of those against the live shots rating, and against goals.

Needs www.football-data.co.uk, so it runs in CI (shots-rating-eval.yml).

    python3 tools/shots_rating_eval.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import engine as E  # noqa: E402
import odds as O  # noqa: E402
import replay as R  # noqa: E402
import shots as X  # noqa: E402
import tune as T  # noqa: E402

FIT = ("2022-23", "2023-24", "2024-25", "2025-26")
CHECK = "2026-27"
_table, _strength = E.build_table, E.strength_from_table


def before(season):
    y = int(season[:4]) - 1
    return f"{y}-{str(y + 1)[2:]}"


def walk(data, season, mix=None, older=0.0, rho=None, **params):
    """mix {"all": m, "target": m}: the share each kind of shot takes."""
    raw = []
    for code in X.CODES:
        prior, test = data[(code, before(season))], data[(code, season)]
        if len(prior) < 90 or not test:
            continue
        key = lambda r: (r["date"], r["home"], r["away"])
        if mix:
            conv = X.conversion(prior)
            by = {key(r): r for r in prior + test}
            old = data.get((code, before(before(season)))) if older else None
            last = {key(r) for r in prior}

            def build(matches):
                t = X.add(_table(matches), matches, {i: by[m[:3]] for i, m in enumerate(matches)}, conv, mix)
                if old and matches and matches[0][:3] in last:
                    # the season before last, each game counting `older` of one
                    om = [(*key(r), r["hg"], r["ag"]) for r in old]
                    ot = X.add(_table(om), om, dict(enumerate(old)), X.conversion(old), mix)
                    f = E.league_goal_rate(t) / E.league_goal_rate(ot)
                    for k, row in t.items():
                        o = ot.get(k)
                        if o:
                            row["P"] += older * o["P"]
                            for g in ("GF", "GA", "xGF", "xGA"):
                                row[g] += older * f * o[g]
                return t
            E.build_table, E.strength_from_table = build, lambda t, k=None: _strength(t, k, shots=True)
        try:
            rows = [(lh, la, 0 if g[3] > g[4] else 1 if g[3] == g[4] else 2) for g, lh, la, _ in R.replay_league(
                [(*key(r), r["hg"], r["ag"]) for r in prior], [(*key(r), r["hg"], r["ag"]) for r in test],
                E.LEAGUES[code]["tier"], params={"home_s": E.league_home(code)[0], **params})]
        finally:
            E.build_table, E.strength_from_table = _table, _strength
        raw += T.raw_probs(rows, rho)
    return raw


def curve(raw):
    return min((T.mean(T.score_raw(raw, cal={"a": a / 100, "b": b})[0]), a / 100, b)
               for a in range(85, 131, 5) for b in (-0.65, -0.5, -0.35, -0.2, -0.05, 0.1))


def strong(raw, cal, lo):
    n = won = 0
    said = 0.0
    for h, d, a, y in raw:
        p = [h, d, a]
        t = T.curve_T(max(p), cal)
        q = [x ** (1 / t) for x in p]
        c = max(q) / sum(q)
        if c >= lo:
            n, said, won = n + 1, said + c, won + (q.index(max(q)) == y)
    return f"{won} of {n}" + (f" ({won / n:.1%} v {said / n:.1%})" if n else "")


def load(code, season):
    text = O._get(O.HIST_URL.format(yy=O._yy(season), div=X.CODES[code]))
    return sorted(X.parse(text, code), key=lambda r: r["date"])


def main():
    data = {(c, s): load(c, s) for c in X.CODES for s in sorted({*FIT, CHECK, before(FIT[0]), before(before(FIT[0]))})}
    live = {"a": E.CALIBRATION["a"], "b": E.CALIBRATION["b"]}
    print("leagues with shots:", " ".join(c for c in X.CODES if len(data[(c, "2025-26")]) >= 90))
    base = {s: walk(data, s) for s in (*FIT, CHECK)}
    print({s: len(v) for s, v in base.items()}, "fixtures; live curve", live)
    pool = lambda raws: [x for s in FIT for x in raws[s]]
    zero = curve(pool(base))
    print(f"goals, curve refitted: {zero[0]:.5f} at {zero[1:]}")

    def trial(mix, **params):
        l, a, b = curve([x for s in FIT for x in walk(data, s, mix, **params)])
        print(f"  {mix} {params or ''}: {l:.5f} ({l - zero[0]:+.5f}) curve {a}, {b}", flush=True)
        return l, mix, params, {"a": a, "b": b}

    print("\nthe live shots rating, and one change at a time (rule 4)")
    now = trial(X.MIX, shrink=X.SHRINK)
    more = [trial(X.MIX, **{"shrink": X.SHRINK, **p}) for p in (
        {"shrink": 0.5}, {"older": 0.15}, {"older": 0.3}, {"older": 0.5}, {"ha_scale": 0.9}, {"ha_scale": 0.95}, {"ha_scale": 1.05},
        {"form_cap": 0.0}, {"form_cap": 0.1}, {"rho": 0.0}, {"rho": -0.1}, {"blend_k": 8.0},
        {"older": 0.3, "ha_scale": 0.95}, {"older": 0.3, "blend_k": 8.0}, {"older": 0.5, "blend_k": 8.0})]
    pick = min([now, *more], key=lambda x: x[0])
    was = {s: walk(data, s, X.MIX, shrink=X.SHRINK) for s in (*FIT, CHECK)}
    for s in (*FIT, CHECK):
        new = T.score_raw(walk(data, s, pick[1], **pick[2]), cal=pick[3])[0]
        g, _, pw = T.paired(new, T.score_raw(was[s], cal=X.CALIBRATION)[0])
        print(f"  best {pick[2]} v the live shots rating, {s}: {g:+.4f}, p(worse) {pw:.3f}")
    for name, (l, mix, params, cal) in {"LIVE (shots.py)": (*now[:3], X.CALIBRATION), "best of all": pick}.items():
        print(f"\n3. {name}: {mix} {params} curve {cal}")
        raws = {s: walk(data, s, mix, **params) for s in (*FIT, CHECK)}
        for s in (*FIT, CHECK):
            old, acc0, _ = T.score_raw(base[s], cal=live)
            new, acc1, _ = T.score_raw(raws[s], cal=cal)
            g, _, pw = T.paired(new, old)
            print(f"  {s}: {g:+.4f}, p(worse) {pw:.3f}, picked {acc0:.2%} -> {acc1:.2%}; on the live curve "
                  f"{T.paired(T.score_raw(raws[s], cal=live)[0], old)[0]:+.4f}")
        every = {n: [x for s in (*FIT, CHECK) for x in r[s]] for n, r in (("goals", base), ("shots", raws))}
        for lo in (0.45, 0.50, 0.55, 0.60, 0.65, 0.70, 0.75, 0.80, 0.85, 0.88, 0.90):
            print(f"    {lo:.0%}+ all five: goals {strong(every['goals'], live, lo)} | shots {strong(every['shots'], cal, lo)}"
                  f" | this season {strong(raws[CHECK], cal, lo)}")
        old, new = T.score_raw(base[CHECK], cal=live)[0], T.score_raw(raws[CHECK], cal=cal)[0]
        g, _, pw = T.paired(new, old)
        ok = len(old) >= T.MIN_HOLDOUT and pw <= T.MAX_P_WORSE and -g >= T.MIN_GAIN
        print(f"  GATE {'PASS' if ok else 'FAIL'}: {len(old)} check fixtures, {g:+.4f}, p(worse) {pw:.3f}")


if __name__ == "__main__":
    main()
