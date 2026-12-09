"""The Card as the page holds it, replayed on the pool (9 Dec 2026).

tools/card_replay.py builds each Card day once, from every leg the pool holds
for that day, as if every price were known at the same moment. The page does
not work that way: a group is published by the first build that can make one
(often two or three days ahead), and held until its first start unless a pick
fails the rule (CLAUDE.md, the Card). The nightly review's Fidelity block
found most of the page's groups the replay did not rebuild had every pick
clear: the page held a group made from the legs it had at the time, the
replay grouped the day's legs another way (claude/card-review-fidelity-*).

This tool rebuilds the live rule three ways on the same settled pool legs, at
their first real price:

  day     the replay's own reading: the whole day's legs at once
  held    the page's: the day is rebuilt at each moment a new leg's first
          real price lands (its `firstAt` or `pricedAt`, the later), from the
          legs known by then and not started; a group, once made, is held
          (at the first price a held pick never fails the rule), and later
          moments may add further groups up to the day's limit from legs no
          group holds
  onday   an on-its-day Card: built once, from the legs known by 07:00 UK on
          its day (the Card's day starts then, groupings.lock_time), and held

`held` against `onday` reads the lead-time question (the decisions table's
"An on-its-day Card" row) on the pool instead of waiting for 20 settled
groups first shown 48h+ ahead. Advisory: writes nothing unless --json, no
Card rule moves on it (a variant would be pre-registered first).

    python3 tools/card_hold_replay.py [--since YYYY-MM-DD] [--json FILE]
"""
import json
import os
import random
import sys
from collections import defaultdict
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))
import groupings as G  # noqa: E402
import card_replay as CR  # noqa: E402


def known_at(l):
    """When the page could first have built with this leg at a real price:
    the later of its first pool write and its first real price."""
    ts = [t for t in (l.get("firstAt"), l.get("pricedAt")) if t]
    return max(ts) if ts else None


def _iso(dt):
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _groups_from(legs, used, after, have):
    """Groups the live machinery adds from `legs` beside `have` held ones."""
    out = []
    for seq in (1, 2, 3):
        for name, _, _, _ in G.built_kinds():
            if len(have) + len(out) >= G.CARD_MAX_GROUPS: return out
            g = G.best_card(legs, used, after, name)
            if not g: continue
            used |= {l["event"] for l in g["legs"]}
            g["won"] = all(l["won"] for l in g["legs"]); g["stake"] = G.CARD_STAKE.get(name, 1); g["seq"] = seq
            out.append(g)
    return out


def build_held(day_legs, date, until=None):
    """One day's Card as the page holds it: built at each moment a leg becomes
    known (up to `until`, an ISO time, if given), each group held once made."""
    after = G.lock_time(date, "Day")
    legs = [l for l in day_legs if known_at(l)]
    moments = sorted({known_at(l) for l in legs})
    if until: moments = [m for m in moments if m <= until] or []
    held, used = [], set()
    for m in moments:
        if len(held) >= G.CARD_MAX_GROUPS: break
        # a leg already started at this build is not offered (the page shows
        # only unstarted picks); the lock time keeps the day's own window
        now = [l for l in legs if known_at(l) <= m and (l.get("when") or "") > m and l["event"] not in used]
        if not now: continue
        for g in _groups_from(now, used, after, held):
            g["madeAt"] = m; held.append(g)
    return held


def build_onday(day_legs, date):
    """One day's Card built once, from the legs known by 07:00 UK that day."""
    lock = _iso(G.lock_time(date, "Day"))
    after = G.lock_time(date, "Day")
    now = [l for l in day_legs if known_at(l) and known_at(l) <= lock]
    gs = _groups_from(now, set(), after, [])
    for g in gs: g["madeAt"] = lock
    return gs


def lead_hours(g):
    """Hours from a group's making to its first start."""
    first = min(l["when"] for l in g["legs"])
    a = datetime.fromisoformat(g["madeAt"].replace("Z", "+00:00"))
    b = datetime.fromisoformat(first.replace("Z", "+00:00"))
    return (b - a).total_seconds() / 3600


def tally(days):
    gs = [g for gl in days.values() for g in gl]
    st = sum(g["stake"] for g in gs); rt = sum(g["stake"] * g["odds"] for g in gs if g["won"])
    return {"days": len(days), "groups": len(gs), "won": sum(g["won"] for g in gs),
            "expected": round(sum(g["p"] for g in gs), 2), "units": st,
            "return": round(rt / st - 1, 3) if st else None,
            "legs": sum(len(g["legs"]) for g in gs), "legsWon": sum(l["won"] for g in gs for l in g["legs"])}


def paired(a, b, n=4000, seed=7):
    """b against a, day by day: units a day, p(worse), the days and legs they differ on."""
    alld, diffs, ddays, dlegs = CR.pair_days(a, b)
    if not diffs or not any(diffs):
        return {"perDay": 0.0, "pWorse": None, "daysDiffer": ddays, "legsDiffer": dlegs, "days": len(alld)}
    rnd = random.Random(seed)
    bs = [sum(rnd.choice(diffs) for _ in diffs) / len(diffs) for _ in range(n)]
    return {"perDay": round(sum(diffs) / len(diffs), 3), "pWorse": round(sum(x < 0 for x in bs) / n, 3),
            "daysDiffer": ddays, "legsDiffer": dlegs, "days": len(alld)}


def by_lead(days):
    """Held groups by hours from making to first start, the review's buckets."""
    out = defaultdict(lambda: [0, 0, 0.0, 0, 0.0])
    for gl in days.values():
        for g in gl:
            h = lead_hours(g)
            k = "under 12h" if h < 12 else "12-24h" if h < 24 else "24-48h" if h < 48 else "48h+"
            r = out[k]; r[0] += 1; r[1] += g["won"]; r[2] += g["p"]; r[3] += g["stake"]
            r[4] += g["stake"] * g["odds"] if g["won"] else 0
    return {k: {"groups": v[0], "won": v[1], "expected": round(v[2], 2),
                "return": round(v[4] / v[3] - 1, 3) if v[3] else None} for k, v in out.items()}


def run(by, dates):
    reads = {"day": {}, "held": {}, "onday": {}}
    for d in dates:
        for k, f in (("day", lambda: CR.build(by[d], d, "live")), ("held", lambda: build_held(by[d], d)),
                     ("onday", lambda: build_onday(by[d], d))):
            gs = f()
            if gs: reads[k][d] = gs
    return {"tally": {k: tally(v) for k, v in reads.items()},
            "heldVsDay": paired(reads["day"], reads["held"]),
            "ondayVsHeld": paired(reads["held"], reads["onday"]),
            "heldByLead": by_lead(reads["held"]),
            "_days": reads}


def main(argv=None):
    argv = sys.argv if argv is None else argv
    since = argv[argv.index("--since") + 1] if "--since" in argv else None
    pool, skipped = CR.pool_legs(since=since)
    dates = [d for d in sorted(pool) if pool[d]]
    if not dates:
        print("no legs"); return {}
    print(f"pool from {since or CR.POOL_FROM}: {sum(len(pool[d]) for d in dates)} settled legs at the first real price "
          f"over {len(dates)} days, {dates[0]} to {dates[-1]}; live rule CARD_RULE {G.CARD_RULE}")
    r = run(pool, dates)
    for k, t in r["tally"].items():
        ret = f"{t['return'] * 100:+.1f}%" if t["return"] is not None else "n/a"
        print(f"  {k:<6} {t['days']:>2} days, {t['groups']:>2} groups, {t['won']:>2} won v {t['expected']:5.2f} expected, "
              f"{ret} at the page's stakes, legs {t['legsWon']}/{t['legs']}")
    for k, lab in (("heldVsDay", "held v day"), ("ondayVsHeld", "onday v held")):
        p = r[k]
        print(f"  {lab}: {p['perDay']:+.2f} units a day, p(worse) {p['pWorse']}, differs on {p['daysDiffer']} of {p['days']} days, {p['legsDiffer']} legs")
    print("  held groups by lead (making to first start):")
    for k in ("under 12h", "12-24h", "24-48h", "48h+"):
        v = r["heldByLead"].get(k)
        if v: print(f"    {k:<9} {v['groups']} groups, {v['won']} won v {v['expected']} expected, "
                    f"{(v['return'] or 0) * 100:+.1f}%")
    if "--json" in argv:
        with open(argv[argv.index("--json") + 1], "w") as f:
            json.dump({k: v for k, v in r.items() if not k.startswith("_")}, f, indent=1)
    return r


if __name__ == "__main__":
    main()
