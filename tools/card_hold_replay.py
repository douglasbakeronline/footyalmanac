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

    python3 tools/card_hold_replay.py [--since YYYY-MM-DD] [--variants [a,b,...]] [--json FILE]

--variants (9 Dec 2026 (evening)) reads each variant the decisions table gates (or
those named) the same way, paired by day against live held: the first-price
half of the gate as the page builds, not with hindsight of the day.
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


def _cap(variant):
    """The most groups a day under a variant (its own CARD_MAX_GROUPS, else live's)."""
    return CR.patch_of(variant).get("CARD_MAX_GROUPS", G.CARD_MAX_GROUPS)


def _groups_from(legs, used, after, have, variant="live", date=None):
    """Groups the variant's machinery adds from `legs` beside `have` held ones.
    9 Dec 2026 (evening): built by card_replay.build itself, so a payout, leg-rule or
    builder variant is held exactly as the replay builds it; `legs` already
    leaves out every leg a held group holds, and the build is greedy in
    order, so its first `room` groups are the ones the page would add."""
    room = _cap(variant) - len(have)
    if room <= 0: return []
    free = [l for l in legs if l["event"] not in used]
    out = CR.build(free, date, variant)[:room] if free else []
    for g in out: used |= {l["event"] for l in g["legs"]}
    return out


def holdable(variant):
    """A variant the held read can rebuild: not a filler (it builds only on a
    day live leaves empty, which a held day may not be at the moment it
    would) and not one built with two-day groups (a span holds a leg of the
    next day, which this per-day read cannot)."""
    return variant in CR.VARIANTS and "_FILL" not in CR.patch_of(variant) and not CR.spans(variant)


def build_held(day_legs, date, until=None, variant="live"):
    """One day's Card as the page holds it: built at each moment a leg becomes
    known (up to `until`, an ISO time, if given), each group held once made."""
    after = G.lock_time(date, "Day")
    legs = [l for l in day_legs if known_at(l)]
    moments = sorted({known_at(l) for l in legs})
    if until: moments = [m for m in moments if m <= until] or []
    held, used = [], set()
    for m in moments:
        if len(held) >= _cap(variant): break
        # a leg already started at this build is not offered (the page shows
        # only unstarted picks); the lock time keeps the day's own window
        now = [l for l in legs if known_at(l) <= m and (l.get("when") or "") > m and l["event"] not in used]
        if not now: continue
        for g in _groups_from(now, used, after, held, variant, date):
            g["madeAt"] = m; held.append(g)
    return held


def build_onday(day_legs, date, variant="live"):
    """One day's Card built once, from the legs known by 07:00 UK that day."""
    lock = _iso(G.lock_time(date, "Day"))
    after = G.lock_time(date, "Day")
    now = [l for l in day_legs if known_at(l) and known_at(l) <= lock]
    gs = _groups_from(now, set(), after, [], variant, date)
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


# 9 Dec 2026 (evening): the variants the nightly decisions table gates, read as the
# page holds the Card (claude/card-hold-variants-2026-12-09.md). Spanning
# variants (rule12, rule13, span2) and fillers are left to the day read.
GATED = ("comp3", "pay15", "m7near5", "m7near10", "m7opp5", "m7opp7", "m7opp9", "m7pickfair", "m7pickhalf", "m7pickmin",
         "modelcard", "m7short", "m7edge3", "m7cap160")


def variants_held(by, dates, variants=GATED):
    """Each holdable variant's Card held as the page holds it, at the first
    real price, paired by day against live held, beside the same pairing on
    the whole-day read (`day`, card_replay.build). A variant ahead on the
    day read and not held is ahead by hindsight of the whole day's legs,
    which the page never has. Returns {variant: {...}}; a variant that
    cannot be held reads {"skipped": why}."""
    live_h, live_d = {}, {}
    for d in dates:
        gh, gd = build_held(by[d], d), CR.build(by[d], d, "live")
        if gh: live_h[d] = gh
        if gd: live_d[d] = gd
    out = {}
    for v in variants:
        if v not in CR.VARIANTS:
            continue
        if not holdable(v):
            out[v] = {"skipped": "two-day groups" if CR.spans(v) else "an empty-day filler"}; continue
        vh, vd = {}, {}
        for d in dates:
            gh, gd = build_held(by[d], d, variant=v), CR.build(by[d], d, v)
            if gh: vh[d] = gh
            if gd: vd[d] = gd
        out[v] = {"held": tally(vh), "heldVsLive": paired(live_h, vh), "day": tally(vd), "dayVsLive": paired(live_d, vd)}
    return out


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
    if "--variants" in argv:
        arg = argv[argv.index("--variants") + 1] if argv.index("--variants") + 1 < len(argv) else ""
        names = tuple(x for x in arg.split(",") if x and not x.startswith("--")) or GATED
        r["variants"] = variants_held(pool, dates, names)
        print("  variants held as the page holds the Card, paired with live held (the whole-day read beside):")
        for v, x in r["variants"].items():
            if "skipped" in x:
                print(f"    {v:<11} not held ({x['skipped']}); the day read only"); continue
            t, p, q = x["held"], x["heldVsLive"], x["dayVsLive"]
            ret = f"{t['return'] * 100:+.1f}%" if t["return"] is not None else "n/a"
            print(f"    {v:<11} {t['groups']:>2} groups, {t['won']:>2} won v {t['expected']:5.2f}, {ret}; "
                  f"held {p['perDay']:+.2f} a day, p(worse) {p['pWorse']}, differs {p['daysDiffer']} days / {p['legsDiffer']} legs; "
                  f"day {q['perDay']:+.2f}, p(worse) {q['pWorse']}")
    if "--json" in argv:
        with open(argv[argv.index("--json") + 1], "w") as f:
            json.dump({k: v for k, v in r.items() if not k.startswith("_")}, f, indent=1)
    return r


if __name__ == "__main__":
    main()
