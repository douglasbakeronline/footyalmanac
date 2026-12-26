"""Do football ratings built on shots as well as goals call results better?
(26 Dec 2026, claude/near-certain-2026-12-26.md). Advisory, writes nothing.

football-data.co.uk's season files carry shots (HS, AS) and shots on target
(HST, AST) for its 20 or so divisions. A side's goals for and against, in the
prior season and in this one, become

    (1 - m) x goals + m x (shots or shots on target x that division's goals a shot)

with the conversion taken from the PRIOR season only; everything else is the
live engine walked forward (replay.replay_league): form still reads real
results, and the answer scored is always the real result. m 0 is the live
model. m is chosen on the pooled fit seasons, the curve refitted beside it,
then read once on the season being played, with rule 3's gates. No bookmaker
column is read.

Needs www.football-data.co.uk, so it runs in CI (shots-rating-eval.yml).

    python3 tools/shots_rating_eval.py
"""
import csv
import io
import os
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import engine as E  # noqa: E402
import odds as O  # noqa: E402
import replay as R  # noqa: E402
import tune as T  # noqa: E402

FIT = ("2022-23", "2023-24", "2024-25", "2025-26")
CHECK = "2026-27"
COLS = {"on target": ("HST", "AST"), "all shots": ("HS", "AS")}
MIX = (0.25, 0.5, 0.75, 1.0)
_table = E.build_table


def before(season):
    y = int(season[:4]) - 1
    return f"{y}-{str(y + 1)[2:]}"


def season_rows(div, season):
    """[(date, home, away, hg, ag)], {(date, home, away): {col: n}}"""
    url = O.HIST_URL.format(yy=season[2:4] + season[5:7], div=div)
    text = O._get(url)
    if not text:
        return [], {}
    rows, shots = [], {}
    for r in csv.DictReader(io.StringIO(text.lstrip("\ufeff"))):
        d, h, a = O._date(r.get("Date") or ""), (r.get("HomeTeam") or "").strip(), (r.get("AwayTeam") or "").strip()
        try:
            m = (d, h, a, int(r["FTHG"]), int(r["FTAG"]))
        except (KeyError, TypeError, ValueError):
            continue
        if not (d and h and a):
            continue
        rows.append(m)
        try:
            shots[m[:3]] = {c: int(r[c]) for pair in COLS.values() for c in pair}
        except (KeyError, TypeError, ValueError):
            pass
    return sorted(rows), shots


def table_with(shots, cols, conv, m):
    def build(matches):
        t = _table(matches)
        if not matches:
            return t
        gf, ga = defaultdict(float), defaultdict(float)
        for d, h, a, hg, ag in matches:
            s = shots.get((d, h, a))
            xh = (1 - m) * hg + m * s[cols[0]] * conv if s else hg
            xa = (1 - m) * ag + m * s[cols[1]] * conv if s else ag
            gf[h] += xh; ga[h] += xa; gf[a] += xa; ga[a] += xh
        for k, row in t.items():
            row["GF"], row["GA"] = gf[k], ga[k]
        return t
    return build


def walk(data, season, kind=None, m=0.0):
    raw = []
    for div, code in O.DIVS.items():
        (prior, ps), (test, ts) = data[(div, before(season))], data[(div, season)]
        if not prior or not test or len(ps) < 0.9 * len(prior) or len(ts) < 0.9 * len(test):
            continue
        try:
            if kind:
                cols = COLS[kind]
                n = sum(ps[k][c] for k in ps for c in cols)
                goals = sum(x[3] + x[4] for x in prior if x[:3] in ps)
                E.build_table = table_with({**ps, **ts}, cols, goals / n, m)
            rows = [(lh, la, 0 if g[3] > g[4] else 1 if g[3] == g[4] else 2)
                    for g, lh, la, _ in R.replay_league(prior, test, E.LEAGUES[code]["tier"],
                                                        params={"home_s": E.league_home(code)[0]})]
        finally:
            E.build_table = _table
        raw += T.raw_probs(rows)
    return raw


def curve(raw):
    return min((T.mean(T.score_raw(raw, cal={"a": a / 100, "b": b})[0]), a / 100, b)
               for a in range(85, 131, 5) for b in (-0.5, -0.35, -0.2, -0.05, 0.1))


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


def main():
    seasons = sorted({*FIT, CHECK, before(FIT[0])})
    data = {(d, s): season_rows(d, s) for d in O.DIVS for s in seasons}
    live = {"a": E.CALIBRATION["a"], "b": E.CALIBRATION["b"]}
    base = {s: walk(data, s) for s in (*FIT, CHECK)}
    print({s: len(v) for s, v in base.items()}, "fixtures; live curve", live)
    pool = [x for s in FIT for x in base[s]]
    b_l, b_a, b_b = curve(pool)      # goals with their own refitted curve: shots must beat that too
    print(f"goals, curve refitted: {b_l:.5f} at {b_a}, {b_b}")
    tried = []
    for kind in COLS:
        for m in MIX:
            raws = {s: walk(data, s, kind, m) for s in (*FIT, CHECK)}
            l, a, b = curve([x for s in FIT for x in raws[s]])
            tried.append((l, kind, m, {"a": a, "b": b}, raws))
            print(f"fit pooled {kind} m {m}: {l:.5f} ({l - b_l:+.5f}) curve {a}, {b}", flush=True)
    l, kind, m, cal, raws = min(tried, key=lambda x: x[0])
    print(f"\nchosen on the fit seasons: {kind}, m {m}, curve {cal}")
    for s in (*FIT, CHECK):
        for name, c in (("live curve", live), ("goals refitted", {"a": b_a, "b": b_b})):
            old, acc0, _ = T.score_raw(base[s], cal=c)
            new, acc1, _ = T.score_raw(raws[s], cal=cal)
            g, _, pw = T.paired(new, old)
            print(f"  {s} v {name}: {g:+.4f}, p(worse) {pw:.3f}, picked the result {acc0:.2%} -> {acc1:.2%}")
        for lo in (0.70, 0.80, 0.85):
            print(f"    {int(lo * 100)}%+ goals {strong(base[s], live, lo)} | shots {strong(raws[s], cal, lo)}")
    old, new = T.score_raw(base[CHECK], cal=live)[0], T.score_raw(raws[CHECK], cal=cal)[0]
    g, _, pw = T.paired(new, old)
    ok = len(old) >= T.MIN_HOLDOUT and pw <= T.MAX_P_WORSE and -g >= T.MIN_GAIN
    print(f"\nGATE {'PASS' if ok else 'FAIL'}: {len(old)} check fixtures, {g:+.4f}, p(worse) {pw:.3f}")


if __name__ == "__main__":
    main()
