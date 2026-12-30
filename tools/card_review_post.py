#!/usr/bin/env python3
"""Turn the nightly review's JSON into one GitHub issue (card-review) and,
when the integrity checker found something, an office-backlog issue for the
engineer. Run by card-review.yml; needs GH_TOKEN and REPO. Standard library
only (gh CLI for the API)."""
import json, os, subprocess, sys
from collections import Counter
from datetime import date, datetime, timedelta, timezone

REPO = os.environ.get("REPO", "douglasbakeronline/footyalmanac")
today = datetime.now(timezone.utc).date().isoformat()


def load(p):
    try: return json.load(open(p))
    except Exception: return {}


def gh(*args):
    r = subprocess.run(["gh", "api", *args], capture_output=True, text=True)
    if r.returncode != 0 and "-X" in args:
        # 16 Dec 2026: a refused write was silent, so the day's review went
        # unposted (body over GitHub's limit) on every run with no sign of it.
        msg = " ".join(((r.stderr or "") + " " + (r.stdout or "")).split())[:300]
        print(f"::warning::gh api {args[1] if len(args) > 1 else ''} {args[2] if len(args) > 2 else ''} refused: {msg}")
    return json.loads(r.stdout) if r.returncode == 0 and r.stdout.strip() else None


# GitHub refuses an issue body over 65,536 characters (HTTP 422). The 16 Dec
# 2026 review ran to 65,568 and was posted by none of the day's six runs; the
# 15 Dec body had been 65,516. Room is kept for the refreshed line.
BODY_MAX = 64000


def run_url():
    srv, rep, rid = (os.environ.get(k) for k in ("GITHUB_SERVER_URL", "GITHUB_REPOSITORY", "GITHUB_RUN_ID"))
    return f"{srv}/{rep}/actions/runs/{rid}" if srv and rep and rid else ""


def fit_body(body, limit=BODY_MAX, url=""):
    """The body cut to fit an issue: whole sections dropped from the end, the
    dropped headings named and where the full review is (the run's log prints
    it whole). A body that fits comes back unchanged."""
    if len(body) <= limit:
        return body
    parts = body.split("\n## ")
    head = lambda s: s.split("\n", 1)[0].strip()
    where = f" [this run's log]({url}) (step \"Post the review\")" if url else " the run's log (step \"Post the review\")"
    def note(dropped):
        return ("\n\n## Cut to fit the issue\n\nGitHub takes 65,536 characters; this review ran to "
                f"{len(body):,}. The full review is in{where}. Sections left out here: "
                + "; ".join(dropped) + ".")
    keep = len(parts)
    while keep > 1:
        kept = "\n## ".join(parts[:keep])
        txt = kept + note([head(x) for x in parts[keep:]])
        if keep < len(parts) and len(txt) <= limit:
            return txt
        keep -= 1
    cut = note(["everything after the first " + f"{limit // 2:,} characters"])
    return body[:limit - len(cut)] + cut


def ensure_label(name, colour, desc):
    if gh(f"repos/{REPO}/labels/{name}") is None:
        gh("-X", "POST", f"repos/{REPO}/labels", "-f", f"name={name}", "-f", f"color={colour}", "-f", f"description={desc}")


def already_posted(title):
    """10 Nov 2026: the 03:40 UTC schedule did not fire on 10 Nov (GitHub drops
    scheduled runs under load) and the review was dispatched by hand at 08:40.
    A second, later schedule makes a missed night post itself, so a run whose
    day already has its review posts nothing: one issue a night, as before.
    Looks at the last few card-review issues by title, open or closed."""
    return posted_issue(title) is not None


def posted_issue(title):
    """The day's card-review issue (number, body), or None."""
    got = gh(f"repos/{REPO}/issues?labels=card-review&state=all&per_page=10")
    if not isinstance(got, list): return None
    return next((i for i in got if (i or {}).get("title") == title), None)


def close_older(title):
    """23 Nov 2026: one review was opened a night and none was ever closed, so
    fifteen card-review issues sat open at once and the newest was one of
    many. Once tonight's review is posted, every older open card-review issue
    is closed with a line pointing to it; they stay readable, and
    posted_issue still finds them (it reads state=all). Returns the numbers
    closed."""
    got = gh(f"repos/{REPO}/issues?labels=card-review&state=open&per_page=50")
    if not isinstance(got, list): return []
    done = []
    for i in got:
        i = i or {}
        if i.get("pull_request") or not i.get("number") or i.get("title") == title: continue
        if not str(i.get("title") or "").startswith("Card review "): continue
        gh("-X", "PATCH", f"repos/{REPO}/issues/{i['number']}", "-f", "state=closed", "-f", "state_reason=completed")
        done.append(i["number"])
    return done


def pct(x): return f"{x * 100:+.1f}%" if x is not None else "n/a"


GATE_LEGS, GATE_P = 100, 0.30   # CLAUDE.md, the delegated decisions (9 Nov 2026)


STAKE_KEYS = {"CARD_STAKE"}
STAKE_ONLY_FALLBACK = ("flatstake",)


def stake_only(v):
    """19 Dec 2026: a variant whose patch touches nothing but the stake
    (`flatstake`: live's groups at one unit each) builds live's groups, so
    while live loses it reads "ahead" by losing less, never by picking
    better; the review had listed it among the candidates beating live.
    Read from card_replay.VARIANTS, so a later stake variant is caught too
    (claude/card-review-stake-only-2026-12-19.md)."""
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import card_replay as CR
        patch = CR.VARIANTS.get(v)
    except Exception:
        return v in STAKE_ONLY_FALLBACK
    return bool(patch) and set(patch) <= STAKE_KEYS


def stake_only_line(variants):
    """One line naming the stake-only variants ahead of live, with why their
    lead is no read; [] when none is."""
    names = [v for v, r in (variants or {}).items() if v != "live" and stake_only(v) and (r.get("vsLivePerDay") or 0) > 0]
    if not names: return []
    live = (variants.get("live") or {}).get("return")
    ret = f" (live returns {pct(live - 1)} a unit staked; the same groups return the same a unit)" if live else ""
    return ["Ahead of live only by staking less on live's own groups, so not a candidate however its p(worse) reads: "
            + ", ".join(names) + ret + ". While live loses, any smaller stake looks ahead; a stake change is Douglas's (`CARD_STAKE`).", ""]


def candidates(rep):
    """Variants that beat live on the archive at the decision gate: p(worse)
    at most 0.30 on 100+ legs, ahead per day. 10 Nov 2026: the gate is legs,
    as CLAUDE.md states it; before this the line read 30+ groups. 19 Dec
    2026: a stake-only variant is never a candidate (`stake_only`)."""
    return [(v, r) for v, r in (rep.get("variants") or {}).items()
            if v != "live" and not stake_only(v) and r.get("pWorse") is not None and r["pWorse"] <= GATE_P
            and gate_legs(r) >= GATE_LEGS and (r.get("vsLivePerDay") or 0) > 0]


def gate_legs(r):
    """The legs a variant is gated on. An empty-day filler (10 Nov 2026, #155)
    differs from live only on the days live leaves empty, so its own legs,
    not live's plus its own, are what the gate counts."""
    return ((r.get("fill") or {}).get("legs") or 0) if "fill" in r else (r.get("legs") or 0)


def differs(r):
    """25 Nov 2026: the days a variant's groups differ from live's and its legs
    on them (`daysDiffer`, `legsDiffer` from card_replay.pair_days); blank for
    live and for a replay written before the field existed."""
    if r.get("daysDiffer") is None: return ""
    return f"{r['daysDiffer']} / {r['legsDiffer']}"


CLEAN_FROM = "2026-11-10"   # the first day every Card leg was archived at a real price (card-leg-unreplayable)
CLEAN_RULES = ("rule13", "rule12")   # the 30 Nov question: rule 14 v these (claude/card-rule14-rule8-2026-11-19.md)


def clean_window_reports(since=CLEAN_FROM):
    """28 Nov 2026: the replay from `since` only, at the first and the last
    pre-start price, run in-process (card_replay.main takes argv) so the
    workflow is unchanged. From 10 Nov every Card leg reached the pool at a
    real price, so the live row is the real Card's legs, which the whole
    archive (from 29 Oct, mostly estimates to 9 Nov) is not
    (claude/card-pool-coverage-2026-11-09.md). Returns (first, last); empty
    dicts when the replay cannot run."""
    import contextlib, io
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import card_replay as CR
        out = []
        for extra in ([], ["--closing"]):
            CR.random.seed(7)   # the seed a standalone run starts from
            with contextlib.redirect_stdout(io.StringIO()):
                out.append(CR.main(["card_replay.py", "--since", since] + extra) or {})
        return out[0], out[1]
    except Exception as e:
        print("clean window replay failed:", e, flush=True)
        return {}, {}


def _cw_cells(r):
    if not r: return ["", "", "", "", ""]
    ret = pct(r["return"] - 1) if r.get("return") is not None and r.get("groups") else "n/a"   # 0.0 is every group lost
    return [str(r.get("groups", 0)), f"{r.get('won', 0)} / {r.get('expected', 0)}", ret,
            "" if r.get("vsLivePerDay") is None else f"{r['vsLivePerDay']:+.2f}",
            "" if r.get("pWorse") is None else str(r["pWorse"])]


def _cw_ahead(r):
    """Ahead of live on the days it differs. A rule 6 family variant (`base`
    rule6) is one change to rule 6, not a candidate for the live rule
    (claude/card-replay-rule6-family-2026-11-11.md), and a variant that built
    nothing, or differs from live on no legs (a day live lost and it built
    nothing), is ahead only by live's losses: neither is named."""
    return bool(r) and r.get("base") != "rule6" and gate_legs(r) > 0 and (r.get("legsDiffer") or 0) > 0 \
        and (r.get("vsLivePerDay") or 0) > 0 and r.get("pWorse") is not None \
        and r["pWorse"] <= GATE_P and (r.get("daysDiffer") or 0) > 0


def clean_window_section(first, last, since=CLEAN_FROM, rules=CLEAN_RULES, today_=None):
    """28 Nov 2026: the review agenda's first re-read
    (claude/card-review-agenda-2026-11-30.md, section 3), written into the
    issue each night instead of run by hand: live, rule 13 and rule 12, and
    every variant ahead of live (p(worse) at most 0.30 on days it differs) at
    either price, from `since`, at both prices side by side. A variant is
    named ahead only when it is ahead at both; the 100-leg gate is read on
    the legs it differs on."""
    fv, lv = (first or {}).get("variants") or {}, (last or {}).get("variants") or {}
    if not fv and not lv: return []
    ahead_any = sorted(v for v in set(fv) | set(lv) if v != "live" and v not in rules and (_cw_ahead(fv.get(v)) or _cw_ahead(lv.get(v))))
    rows = [v for v in ("live",) + tuple(rules) if v in fv or v in lv] + ahead_any
    span = f"{(first or last).get('from', since)} to {(first or last).get('to', '')}"
    out = [f"## The Card from {since}, the real-price window ({span})", "",
           "Every Card leg from 10 Nov reached the pool at a real price, so this live row is the real Card's legs; the table above reads from 29 Oct, mostly estimates to 9 Nov. "
           "Rule 14 (live) against the 30 Nov question (rule 13, rule 12) and any variant ahead of live at either price.", "",
           "| variant | first: groups | won / exp | return | v live / day | p(worse) | last: groups | won / exp | return | v live / day | p(worse) | differs, first / last: days / legs |",
           "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for v in rows:
        d1, d2 = differs(fv.get(v) or {}), differs(lv.get(v) or {})
        out.append("| " + " | ".join([v] + _cw_cells(fv.get(v)) + _cw_cells(lv.get(v)) + [f"{d1 or '-'} · {d2 or '-'}" if d1 or d2 else ""]) + " |")
    both = [v for v in sorted(set(fv) & set(lv)) if v != "live" and not stake_only(v) and _cw_ahead(fv[v]) and _cw_ahead(lv[v])]
    if both:
        out.append("Ahead of live at both prices: " + ", ".join(
            f"{v} (differs on {fv[v]['daysDiffer']} day(s) and {fv[v]['legsDiffer']} legs at the first price, {lv[v].get('daysDiffer')} and {lv[v].get('legsDiffer')} at the last; "
            f"{'at' if min(fv[v].get('legsDiffer') or 0, lv[v].get('legsDiffer') or 0) >= GATE_LEGS else 'under'} the {GATE_LEGS}-leg gate)" for v in both) + ".")
        out += lead_split_line(fv, both, " (first price)")
    else:
        out.append("No variant is ahead of live at both prices in this window.")
    out += [l for l in stake_only_line(fv) if l]
    beh =[v for v in rules if (fv.get(v) or {}).get("vsLivePerDay") is not None and (lv.get(v) or {}).get("vsLivePerDay") is not None
           and fv[v]["vsLivePerDay"] < 0 and lv[v]["vsLivePerDay"] < 0]
    if beh: out.append("Behind live at both prices: " + ", ".join(beh) + ".")
    # 29 Nov 2026: after the review day the footer no longer says a read is to
    # come (claude/card-review-after-the-day-2026-11-29.md).
    held = (today_ or today) > REVIEW_DAY
    return out + ["Advisory: a rule change still needs the gate on the whole archive and both football-data seasons; "
                  + ("the 30 Nov read is held; a change goes to Douglas with the numbers." if held else "no Card rule changes before the 30 Nov read."), ""]


def lead_split_line(variants, names, label=""):
    """9 Dec 2026 (night): where each named variant's lead over live comes
    from (card_replay.lead_split): the days it built nothing while live built
    (live's loss turned round, not a better pick) and the days it built its
    own groups. One line, or [] when no named variant carries the split."""
    parts = []
    for v in names:
        r = variants.get(v) or {}
        if r.get("leadAbstain") is None or r.get("vsLivePerDay") is None: continue
        if not r.get("abstainDays"):
            parts.append(f"`{v}` {r['vsLivePerDay']:+.2f}, all from its own groups"); continue
        parts.append(f"`{v}` {r['vsLivePerDay']:+.2f}: {r['leadAbstain']:+.2f} from {r['abstainDays']} day(s) it built nothing,"
                     f" {r['leadBuilt']:+.2f} from its own groups")
    if not parts: return []
    return [f"Where each lead comes from{label}, a unit a day: " + "; ".join(parts) + ". "
            "Live loses, so a day a variant sits out scores live's loss back as a lead; only the own-groups part says the variant picks better "
            "(claude/card-lead-split-2026-12-09.md)."]


HELD_FROM = "2026-10-29"   # the archive table's window (card-review.yml's --since)


def held_reports(since=HELD_FROM):
    """9 Dec 2026 (evening): each gated variant held as the page holds the Card, at the
    first real price, paired with live held, beside the whole-day read
    (tools/card_hold_replay.py `variants_held`, run in-process so the
    workflow is unchanged). {} when it cannot run."""
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import card_hold_replay as H
        pool, _ = H.CR.pool_legs(since=since)
        dates = [d for d in sorted(pool) if pool[d]]
        if not dates: return {}
        return {"from": dates[0], "to": dates[-1], "variants": H.variants_held(pool, dates)}
    except Exception as e:
        print("held replay failed:", e, flush=True)
        return {}


def _held_cells(p):
    if not p: return ["", ""]
    return [f"{p['perDay']:+.2f}", "" if p.get("pWorse") is None else str(p["pWorse"])]


def held_section(res):
    """9 Dec 2026 (evening) (claude/card-hold-variants-2026-12-09.md): the archive table
    pairs every variant with a live Card built from the whole day's legs at
    once; the page builds as each leg's first price lands and holds what it
    made. Each gated variant read both ways at the first price; a lead on the
    day read that shrinks held is hindsight of the day, which the page never
    has. Advisory: the gate's rows still read the day replay."""
    vs = (res or {}).get("variants") or {}
    if not vs: return []
    out = [f"## Gated variants as the page holds the Card ({res['from']} to {res['to']}, first price)", "",
           "The table above builds each day from all its legs at once; the page builds as each leg's first price lands and holds what it made "
           "(tools/card_hold_replay.py). Each variant against live, both ways, on the same legs.", "",
           "| variant | held: groups | won / exp | return | v live held / day | p(worse) | differs: days / legs | day read: v live / day | p(worse) |",
           "|---|---|---|---|---|---|---|---|---|"]
    shrunk, kept, skipped = [], [], []
    for v, x in vs.items():
        if "skipped" in x:
            skipped.append(f"{v} ({x['skipped']})"); continue
        t, ph, pd = x["held"], x["heldVsLive"], x["dayVsLive"]
        ret = pct(t["return"]) if t.get("return") is not None else "n/a"
        out.append("| " + " | ".join([v, str(t["groups"]), f"{t['won']} / {t['expected']}", ret] + _held_cells(ph)
                                     + [f"{ph['daysDiffer']} / {ph['legsDiffer']}"] + _held_cells(pd)) + " |")
        day_ahead = pd.get("pWorse") is not None and pd["pWorse"] <= GATE_P and pd["perDay"] > 0
        held_ahead = ph.get("pWorse") is not None and ph["pWorse"] <= GATE_P and ph["perDay"] > 0
        if day_ahead and not held_ahead: shrunk.append(v)
        if day_ahead and held_ahead: kept.append(v)
    if kept: out.append("Ahead of live both ways (p(worse) 0.30 or under): " + ", ".join(kept) + ".")
    if shrunk: out.append("Ahead on the day read only, not as the page holds the Card: " + ", ".join(shrunk) + ".")
    if skipped: out.append("Read on the day replay only: " + ", ".join(skipped) + ".")
    return out + ["Advisory: held reads the first price only (a leg's last price is not known when the page builds with it); "
                  "the decisions table's gate is unchanged.", ""]


def fill_lines(rep):
    """10 Nov 2026 (#155): each empty-day filler on its own days. fillwide was
    the page's fallback until 11 Nov (CARD_FILLER off since); a filler is worth
    its place only if its own groups pay."""
    rows = [(v, r["fill"], r) for v, r in (rep.get("variants") or {}).items() if "fill" in r]
    if not rows: return []
    out = ["Empty-day fillers on the days live left empty (fillwide was the page's fallback until 11 Nov, when the filler went off; gated on the filler's own legs):"]
    for v, f, r in rows:
        if not f.get("groups"):
            out.append(f"- {v}: no groups on the empty days"); continue
        out.append(f"- {v}: {f['days']} days, {f['groups']} groups, {f['won']} won (expected {f['expected']}), {f['legs']} legs, "
                   f"return {pct((f['return'] or 1) - 1) if f.get('return') else 'n/a'}, v live {r.get('vsLivePerDay', '')} a day, p(worse) {r.get('pWorse', '')}")
    return out + [""]


def funnel_section(today_=None, days=14):
    """10 Nov 2026 (#155): which Card condition keeps groups off the page,
    over the last two weeks of the pool (tools/card_funnel.py). Read here,
    not in the workflow, so the section needs no workflow change. Legs
    archived before 10 Nov are read at their last price (`--recover`)."""
    try:
        from datetime import date, timedelta
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import card_funnel as CF
        t = date.fromisoformat(today_ or today)
        since = max("2026-11-06", (t - timedelta(days=days)).isoformat())   # every day read under the live rule (rule 8 from 11 Nov 2026)
        by, unpriced = CF.pool_days(since, None, recover=True)   # to the last pool file: days not yet played read too
        fn = CF.funnel(by, unpriced)
    except Exception as e:   # advisory: never stop the review over it
        return [f"## Card funnel", f"Not read: {type(e).__name__}: {e}", ""]
    try:
        # 12 Nov 2026: the legs a missing price alone kept off. From 10 Nov
        # only, when every leg began carrying its first real price; before
        # that an estimate in the archive is the archive's gap, not the feed's.
        g0 = max(since, "2026-11-10")
        gaps = CF.gap_lines(CF.price_gaps(g0, None, today_ or today), empty=empty_card_days(g0, today_ or today))
    except Exception as e:
        gaps = [f"Price gaps not read: {type(e).__name__}: {e}", ""]
    return ([f"## Card funnel from {since} (the pool to its last file, each leg's first condition failed)", ""]
            + CF.report_lines(fn)
            + ["A volume read: a condition that costs groups is not a reason to drop it unless the replay says the extra groups pay "
               "(card_replay.py variants, the 30 Nov review). Legs archived before 10 Nov are read at their last price.", ""]
            + ["### Legs kept off by a missing price (from 10 Nov)", ""] + gaps)


def edge_section(since="2026-11-11"):
    """10 Nov 2026: the green Edge flag tested on every sport
    (tools/edge_sports.py). The short-favourite candidate was registered on
    the pool to 10 Nov, so it is judged only on legs from `since`, out of
    sample. Read here, not in the workflow, so no workflow change."""
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import card_replay as CR, edge_sports as ES
        by, _ = CR.pool_legs(since=since)
        rep = ES.report(ES.favourites(by))
    except Exception as e:   # advisory: never stop the review over it
        return ["## Edge flag, every sport", f"Not read: {type(e).__name__}: {e}", ""]
    out = [f"## Edge flag, every sport (pool from {since}, first real prices, out of sample)", "",
           "| sport | candidate legs | landed v bookies | best-price return | short 1.15-1.30 legs | landed v bookies | best-price return |",
           "|---|---|---|---|---|---|---|"]
    fmt = lambda x: (f"{x['n']} | {x['landed'] * 100:.0f}% v {x['quoted'] * 100:.0f}% | {x['returnBest'] * 100:+.1f}%{' **passes**' if ES.passes(x) else ''}"
                     if x.get("n") else "0 | | ")
    for sp, r in rep.items():
        out.append(f"| {'all sports' if sp == '_all' else sp} | {fmt(r['candidate'])} | {fmt(r['short'])} |")
    rec = (load("record.json").get("edge") or {})
    for k, lab in (("all", "every flagged football fixture graded (live and replayed on archived prices)"), ("live", "flagged as published, from 10 Nov")):
        e = rec.get(k) or {}
        if e.get("n"):
            out.append(f"- Football flag, {lab}: {e['won']} of {e['n']} landed v {e['quoted'] * 100:.0f}% quoted, "
                       f"{e['return'] * 100:+.1f}% at the average price, {e['returnBest'] * 100:+.1f}% at the best")
    return out + ["A sport earns the green flag only when a candidate passes: 100+ legs, landed above the bookmakers, "
                  "best-price return positive, p(loss) <= 0.30 (tools/edge_sports.py, claude/edge-sports-2026-11-10.md).", ""]


def star_section():
    """23 Nov 2026 (Douglas: "keep track"): the likely winner star's record,
    the live rule beside the football-and-tennis-at-85% variant he chose not
    to ship (tools/star_record.py, claude/likely-winner-star-2026-11-23.md).
    Advisory: a tally for Douglas, no tripwire acts on it."""
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import star_record as SR
        rep = SR.report(".")
        body = SR.lines(rep)
        read = SR.verdict(rep)   # 17 Dec 2026: the 14-day read, written by the review
        body += SR.opp_lines(SR.opp_tally("."))   # 24 Dec 2026: the opposition mark, graded forward
    except Exception as e:   # advisory: never stop the review over it
        return ["## Likely winner star", f"Not read: {type(e).__name__}: {e}", ""]
    return ["## Likely winner star (live rule v football and tennis at 85%+)", ""] + body + [read, ""]


def ties_section():
    """25 Nov 2026: Card-league football legs on a two-legged tie or play-off
    series (tools/card_ties.py, claude/card-ties-2026-11-25.md). Watch only."""
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import card_ties as CT
        return CT.section()
    except Exception as e:   # advisory: never stop the review over it
        return ["## Two-legged ties and play-off series", f"Not read: {type(e).__name__}: {e}", ""]


def market_pass_lines(name, mk, x, rec, goals=None):
    """23 Nov 2026: one line under a passing market rule saying where the
    pass comes from (each selection, the days, William Hill) and how many
    rules the gate reads, so a pass by luck is read as one; for over / under
    2.5, the same value rule on the football-data seasons (goals-value.json,
    tools/goals_value.py). Advisory; the verdict is the gate's."""
    pc = lambda v: f"{v * 100:+.1f}%" if v is not None else "n/a"
    bits = []
    sel = x.get("bySel") or {}
    if sel:
        lab = {"h": "home", "a": "away", "d": "draw"}
        bits.append(", ".join(f"{lab.get(k, k)} {t['n']} picks {pc(t.get('retBest'))}" for k, t in sel.items()) + " at the best price")
    if x.get("days"):
        bits.append(f"{x['days']} days, {round((x.get('top3') or 0) * 100)}% of the picks on the busiest three")
    h = x.get("hill")
    if h is not None:
        bits.append(f"{BOOK_NAME} priced none of them" if not h.get("n")
                    else f"{BOOK_NAME} priced {h['n']} of {x.get('n')}, {pc(h.get('ret'))} at its price")
    out = [f"- {name}: " + "; ".join(bits) + "." if bits else None]
    seasons = ((goals or {}).get("seasons") or {}) if mk == "o25" else {}
    fd = []
    for s in seasons.values():
        if not s or s.get("roi") is None: continue
        side = ", ".join(f"{k} {pc(t.get('roi'))} ({t.get('bets')} bets)" for k, t in (s.get("bySide") or {}).items())
        fd.append(f"{s.get('season')} {pc(s['roi'])} on {s.get('bets')} bets" + (f", {side}" if side else ""))
    if fd:
        out.append("  The same value rule on football-data prices (goals-value.json): " + "; ".join(fd)
                   + ". CLAUDE.md: no goals-market bets without a goals calibration that passes the gates.")
    return [l for l in out if l]


BOOK_NAME = "William Hill"


def markets_section(rec, goals=None):
    """14 Nov 2026: the football markets beyond the match winner
    (markets.py, markets-record.json): landed against the model, the return
    at the best UK price on live priced picks, and each market's gate. A
    pass is said in bold; nothing here changes the page."""
    if not rec or not rec.get("markets"):
        return []
    lv, rp = rec.get("live") or {}, rec.get("replay") or {}
    g = rec.get("gate") or {}
    out = [f"## Football markets ({lv.get('fixtures', 0)} fixtures priced and graded"
           + (f" from {lv['from']}" if lv.get("from") else "") + f"; {rp.get('fixtures', 0)} replayed without prices)", "",
           "| market | landed v model (all) | priced picks | landed v bookies | average price | best price | William Hill | value rule | every pick |",
           "|---|---|---|---|---|---|---|---|---|"]
    pc = lambda x: f"{x * 100:+.1f}%" if x is not None else ""
    passed, why = [], []
    for mk, m in rec["markets"].items():
        a, l, gt = m.get("all") or {}, m.get("live") or {}, m.get("gate") or {}
        if not a.get("n"): continue
        def verdict(x):
            if not x or not x.get("n"): return "no picks yet"
            if x["verdict"] == "wait": return f"{x['n']} of {x['need']}" + (f", {pc(x.get('retBest'))}" if x.get("retBest") is not None else "")
            return f"{'**passes**' if x['verdict'] == 'pass' else 'fails'}: {x['n']} picks, {pc(x.get('retBest'))}, p(loss) {x.get('pLoss')}"
        for rule in ("value", "all"):
            if (gt.get(rule) or {}).get("verdict") == "pass":
                if rule == "value": passed.append(m["name"])
                why += market_pass_lines(m["name"] + ("" if rule == "value" else ", every pick"), mk, gt[rule], rec, goals)
        out.append(f"| {m['name']} | {a['rate'] * 100:.1f}% v {a['quoted'] * 100:.1f}% (n {a['n']}, z {a.get('z', 0):+.1f}) | {l.get('priced', 0)} | "
                   + (f"{l['fairRate'] * 100:.0f}% v {l['fair'] * 100:.0f}%" if l.get("fairN") else "") + f" | {pc(l.get('ret'))} | {pc(l.get('retBest'))} | "
                   + (f"{pc(l.get('retHill'))} (n {l['atHill']})" if l.get("atHill") else "") + f" | {verdict(gt.get('value'))} | {verdict(gt.get('all'))} |")
    if passed:
        out.append("**Passed the value gate: " + ", ".join(passed) + ". Ready to be offered on the Bets tab (a release, Douglas's call).**")
    if why:
        n = rec.get("tests") or 2 * len(rec["markets"])
        p = g.get("pLoss", 0.1)
        out += ["Where each pass comes from (the gate's verdict stands as pre-registered):"] + why + [
            f"{n} rules are read against the gate at p(loss) {p}, so about {round(n * p)} would pass by chance alone; "
            "a pass carried by one selection, a few days or a book Douglas does not use is a reason to wait."]
    return out + [f"Value rule: the model {int((g.get('edge') or 0.05) * 100)}+ points above the bookmakers' fair chance. A rule passes at "
                  f"{g.get('n', 150)}+ settled priced picks that landed above the bookmakers, a positive return at the best UK price and "
                  f"p(loss) {g.get('pLoss', 0.1)} or less (markets.py, claude/football-markets-2026-11-14.md).", ""]


def list_book_section(r):
    """10 Nov 2026: the Daily List at the book Douglas places with
    (groupings.list_at_book): settled picks it priced, landed and the return
    at its price, and how many it did not offer. A tally, never a fit."""
    if not r: return []
    a, off, none = r.get("atBook") or {}, r.get("notAtBook") or {}, r.get("unchecked") or {}
    out = [f"## The Daily List at {r['book']} (since {r['from']})", "",
           "| | picks | landed | quoted | return at its price |", "|---|---|---|---|---|"]
    def row(lab, t):
        if not t.get("n"): return f"| {lab} | 0 | | | |"
        return (f"| {lab} | {t['n']} | {t['won']} ({t['rate'] * 100:.0f}%) | {t['quoted'] * 100:.0f}% | "
                f"{pct(t['ret']) if t.get('ret') is not None else ''} |")
    out += [row(f"priced at {r['book']}", a), row("UK books, not this one", off), row("no UK price read", none)]
    for sp, t in (r.get("bySport") or {}).items():
        tot = sum((t.get(k) or {}).get("n", 0) for k in ("atBook", "notAtBook", "unchecked"))
        if tot: out.append(f"| {sp} | {tot} settled | {(t.get('atBook') or {}).get('n', 0)} at {r['book']} | | |")
    return out + [""]


def rule13_split_section(r):
    """17 Nov 2026 (CARD_RULE 13): the rule 13 Card's groups and picks split
    by what rule 12 would have said (groupings.card_rule13_split), so the 30
    Nov review reads what the switch added without a replay. A tally of the
    record, never a fit."""
    if not r: return []
    a, b = r.get("rule12") or {}, r.get("rule13only") or {}
    if not (a.get("groups") or b.get("groups") or r.get("unknown")): return []
    def row(lab, t, lg):
        ret = pct(t["returned"] / t["staked"] - 1) if t.get("staked") else ""
        legs = (f"{lg['landed']} of {lg['legs']} v {lg['expected']} expected" if lg.get("legs") else "none settled")
        return (f"| {lab} | {t.get('groups', 0)} | {t.get('settled', 0)} | {t.get('won', 0)} v {t.get('expected', 0)} | "
                f"{ret} | {legs} |")
    lg = r.get("legs") or {}
    out = ["## Rule 13's groups, split by what rule 12 would have said", "",
           "| groups | built | settled | won v expected | return (1 unit) | picks landed |", "|---|---|---|---|---|---|",
           row("rule 12 would have built it too", a, lg.get("rule12") or {}),
           row("holds a pick only rule 13 admits", b, lg.get("rule13only") or {})]
    if r.get("derived"): out.append(f"\n{r['derived']} group(s) read from their legs as frozen at the start: the re-check had dropped "
                                    "`rule12Fault` until 18 Nov (claude/card-rule12-fault-recheck-2026-11-18.md).")
    if r.get("unknown"): out.append(f"\n{r['unknown']} rule 13 group(s) built before `rule12Fault` was kept, left out.")
    return out + ["Read beside the `rule12` replay at the 30 Nov review (claude/card-rule13-split-2026-11-17.md).", ""]


CONTEXT_REVIEW_AT = 30   # "against" picks settled before the veto is judged (claude/context-check-2026-11-11.md)


def context_pause_line(ledger, now=None):
    """14 Nov 2026: the context check pauses itself when the API key reaches
    its usage limit (context_review.PAUSE_KEY in the ledger). Said in bold,
    because no Card pick is read while it lasts and nothing vetoes."""
    from datetime import datetime as _dt, timezone as _tz
    t = (ledger or {}).get("pausedUntil")
    if not t: return []
    try: until = _dt.fromisoformat(str(t).replace("Z", "+00:00"))
    except ValueError: return []
    if until <= (now or _dt.now(_tz.utc)): return []
    return [f"**The context check is paused until {t}: the API key reached its usage limit. No pick is read and nothing "
            "is vetoed until then; raising the limit in the Anthropic console resumes it on the next build.**", ""]


def context_section(r):
    """11 Nov 2026 (CARD_CONTEXT, CARD_RULE 9): the context check graded
    forward, by verdict, from the record (groupings.context_record). The
    pre-registered review: at 30 settled "against" picks, if they land at or
    above the model's own number the veto is not earning its place and the
    next build session sets CARD_CONTEXT = False (reads still show). A tally
    of the scoreboard, never a fit (Rule 1)."""
    if not r: return []
    out = ["## The context check (since 11 Nov)", "",
           "| verdict | picks settled | landed | model | bookmakers | z v model |", "|---|---|---|---|---|---|"]
    for v in ("clear", "caution", "against"):
        t = r.get(v)
        if not t: continue
        fair = f"{t['fair'] * 100:.0f}%" if t.get("fair") is not None else "n/a"
        out.append(f"| {v} | {t['legs']} | {t['landed']} ({t['rate'] * 100:.0f}%) | {t['model'] * 100:.0f}% | "
                   f"{fair} | "
                   f"{t['zModel'] if t.get('zModel') is not None else 'n/a'} |")
    a = r.get("against") or {}
    n = a.get("legs", 0)
    if n >= CONTEXT_REVIEW_AT and a["rate"] >= a["model"]:
        out.append(f"**Context tripwire fired: {n} \"against\" picks landed {a['rate'] * 100:.0f}%, at or above the model's "
                   f"{a['model'] * 100:.0f}%. The next build session sets `CARD_CONTEXT = False` (CARD_RULE bump, note, release).**")
    elif n >= CONTEXT_REVIEW_AT:
        out.append(f"Reviewed at {n} \"against\" picks: they land under the model's number ({a['rate'] * 100:.0f}% v "
                   f"{a['model'] * 100:.0f}%), so the veto stays.")
    else:
        out.append(f"The veto is judged at {CONTEXT_REVIEW_AT} settled \"against\" picks ({n} so far): if they land at or above "
                   "the model's number, `CARD_CONTEXT = False`.")
    return out + [""] + calls_section(r.get("rule2"))


# 6 Dec 2026 (Douglas, after Lens 0-1 Le Havre: "Yes build all"): the check
# commits to a call from named flags (context_review.RULE 2) and a doubt, as
# an avoid always has, is kept off the Card, the Daily 2x and the List card
# and marked "Not for slips" on the page. The owner's call, untested, so it is
# graded forward here, every read pick in the pool, Card or list: the calls
# earn their place if doubts and avoids land under the model's number and
# bankers do not. Pre-registered: at CALLS_REVIEW_AT settled doubts and avoids
# together, landing at or above the model's number, the next session sets
# `groupings.CARD_CONTEXT_DOUBT = False` (the mark and the list's order go with
# it) and tells Douglas. A tally, never a fit (Rule 1).
# claude/context-calls-2026-12-06.md.
CALLS_REVIEW_AT = 50
CALL_NAMES = (("clear", "banker"), ("caution", "doubt"), ("against", "avoid"))


def calls_section(r):
    if not r: return []
    out = ["## The context check's calls (since 6 Dec)", "",
           "| call | picks settled | landed | model | bookmakers | z v model |", "|---|---|---|---|---|---|"]
    for v, name in CALL_NAMES:
        t = r.get(v)
        if not t: continue
        fair = f"{t['fair'] * 100:.0f}%" if t.get("fair") is not None else "n/a"
        out.append(f"| {name} | {t['legs']} | {t['landed']} ({t['rate'] * 100:.0f}%) | {t['model'] * 100:.0f}% | {fair} | "
                   f"{t['zModel'] if t.get('zModel') is not None else 'n/a'} |")
    off = [r[v] for v in ("caution", "against") if r.get(v)]
    n = sum(t["legs"] for t in off)
    if n:
        landed = sum(t["landed"] for t in off) / n
        model = sum(t["model"] * t["legs"] for t in off) / n
    try:
        import groupings as G
        doubt_on = bool(G.CARD_CONTEXT_DOUBT)
    except Exception:
        doubt_on = True
    if n >= CALLS_REVIEW_AT and landed >= model and not doubt_on:
        # 15 Dec 2026: the switch made, so the line reports it, not a task
        out.append(f"Calls tripwire fired and acted on (15 Dec 2026): `CARD_CONTEXT_DOUBT = False`, a doubt is no longer Not for slips; "
                   f"an avoid still is. Tonight {n} doubts and avoids landed {landed * 100:.0f}% v the model's {model * 100:.0f}%.")
    elif n >= CALLS_REVIEW_AT and landed >= model:
        out.append(f"**Calls tripwire fired: {n} doubts and avoids landed {landed * 100:.0f}%, at or above the model's "
                   f"{model * 100:.0f}%. The next build session sets `CARD_CONTEXT_DOUBT = False` (note, release) and tells Douglas.**")
    elif n >= CALLS_REVIEW_AT:
        out.append(f"Reviewed at {n} doubts and avoids: they land under the model's number ({landed * 100:.0f}% v "
                   f"{model * 100:.0f}%), so \"Not for slips\" stays.")
    else:
        out.append(f"\"Not for slips\" is judged at {CALLS_REVIEW_AT} settled doubts and avoids ({n} so far): if they land at or "
                   "above the model's number, `CARD_CONTEXT_DOUBT = False`.")
    return out + [""]


# 18 Nov 2026: every pre-registered Card decision in one table, so the 30 Nov
# review and each build session see what is waiting, what is due and what has
# fired without reading ten notes. Each trigger is copied from the note named
# in the row; nothing here decides anything, and the counts are the record's
# (a tally of the scoreboard, never a fit, Rule 1) or the pool replay's.
REVIEW_DAY = "2026-11-30"
WITHDRAWN_FROM = "2026-11-26"   # the publication log records withdrawals from here (publog.py)
HOLD_REVIEW_AT = 10             # settled withdrawn groups before a hold band is pre-registered
# 8 Dec 2026: the hold band named before it is read (claude/card-withdrawn-margin-2026-12-08.md).
# `hold1` would hold a published group whose only failure at a re-check is the
# value demand missed by under HOLD1_POINTS points. The build keeps each
# withdrawal's margin from 8 Dec (publog `goneMiss`); the row reads those
# groups alone, due at HOLD_REVIEW_AT settled landing at or above the model.
HOLD1_POINTS = 1.0
MARGIN_FROM = "2026-12-08"      # the first day the publication log keeps a withdrawal's margin
# 18 Dec 2026: `holdpub`, the Card held as first published, named before it is
# read as a decision (claude/card-held-as-published-2026-12-18.md). The hold
# rows read the withdrawn groups alone; this reads the whole day both ways:
# the groups the page would have staked had it never withdrawn one (the
# publication log's groups in the order first shown, each at its first
# snapshot, skipping one that shares a pick with a group already held, up to
# HOLDPUB_MAX a day) against the record's groups on the same days, paired by
# day at the page's stakes. Due at HOLDPUB_REVIEW_AT settled held groups,
# ahead of the record with a day-resampled p(worse) of HOLDPUB_P or under.
HOLDPUB_MAX = 3
HOLDPUB_REVIEW_AT = 30
HOLDPUB_P = 0.30


def _settled(t): return (t or {}).get("settled", 0) or 0


def _ret(t):
    t = t or {}
    us, ur = t.get("unitsStaked") or t.get("staked") or 0, t.get("unitsReturned") if t.get("unitsStaked") else t.get("returned")
    return f"{pct(ur / us - 1)} at the page's stakes" if us else "no return yet"


def _tally(t):
    t = t or {}
    if not _settled(t): return "none settled"
    z = t.get("z")
    return f"{t.get('won', 0)} of {_settled(t)} won v {t.get('expected', 0):.2f} expected (z {z if z is not None else 'n/a'}), {_ret(t)}"


# 30 Nov 2026: the publish lead time, read nightly. The 30 Nov review
# (claude/card-review-2026-11-30.md, section 4) read settled Card groups by
# how long before their first start the page first showed them and
# pre-registered: when the 48h+ bucket reaches LEAD_REVIEW_AT settled groups
# under the model's number, pre-register an "on its day" Card variant (the
# Daily 2x and List card are already rebuilt until 07:00 UK on their day).
# The pool replay builds each day from the first price, so it cannot read a
# hold; the record and the archive's `first` stamp are the evidence. A tally
# of the scoreboard, never a fit (Rule 1). claude/card-lead-time-row-2026-11-30.md
LEAD_BUCKETS = ((12, "under 12h"), (24, "12-24h"), (48, "24-48h"), (None, "48h+"))
LEAD_REVIEW_AT = 20


def _instant_of(s):
    s = str(s or "").replace("Z", "+00:00")
    if len(s) == 22 and s[16] == "+": s = s[:16] + ":00" + s[16:]   # "12:00+00:00" with no seconds
    try:
        d = datetime.fromisoformat(s)
    except ValueError:
        return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def lead_time_tally(record=None, archive="groupings-archive"):
    """Every Card group in the record (the filler left out), bucketed by its
    lead: the first leg's start less the archive's `first` (the build that
    first showed it), in the record's tally shape per bucket. A group with no
    archive copy or no times is left out."""
    record = load("groupings-record.json") if record is None else record
    out = {name: {"groups": 0, "settled": 0, "won": 0, "expected": 0.0, "unitsStaked": 0, "unitsReturned": 0.0}
           for _, name in LEAD_BUCKETS}
    for d in record.get("days") or []:
        cards = [g for g in d.get("groups") or [] if str(g.get("name", "")).startswith("Card ") and not g.get("wide")]
        if not cards: continue
        try:
            with open(os.path.join(archive, f"{d.get('date')}.json")) as f:
                arch = json.load(f).get("groups") or []
        except (OSError, ValueError):
            continue
        # keyed by the picks too: before rule 8 a day held one Card 2x a window, all seq None
        key = lambda x: (x.get("name"), x.get("seq"), frozenset(str(l.get("pick")) for l in x.get("legs") or []))
        firsts = {key(a): a.get("first") for a in arch if not a.get("wide")}
        for g in cards:
            first = _instant_of(firsts.get(key(g)))
            starts = [x for x in (_instant_of(l.get("when")) for l in g.get("legs") or []) if x]
            if not first or not starts: continue
            h = (min(starts) - first).total_seconds() / 3600
            name = next(n for lim, n in LEAD_BUCKETS if lim is None or h < lim)
            b = out[name]
            b["groups"] += 1
            if g.get("status") not in ("won", "lost"): continue
            stake = g.get("stake") or 1
            b["settled"] += 1
            b["expected"] = round(b["expected"] + (g.get("p") or 0), 4)
            b["unitsStaked"] += stake
            if g["status"] == "won":
                b["won"] += 1
                b["unitsReturned"] = round(b["unitsReturned"] + (g.get("paid") or g.get("odds") or 0) * stake, 4)
    return out


def _pool(rep, v):
    r = ((rep or {}).get("variants") or {}).get(v)
    if not r: return f"`{v}` not in tonight's replay"
    if r.get("pWorse") is None: return f"`{v}` identical to live on the pool"
    return f"`{v}` v live {r.get('vsLivePerDay', 0):+.2f} a day, p(worse) {r['pWorse']}, {r.get('legs', 0)} legs"


def _ahead(rep, v, p_max=0.30):
    r = ((rep or {}).get("variants") or {}).get(v) or {}
    return r.get("pWorse") is not None and (r.get("vsLivePerDay") or 0) > 0 and r["pWorse"] <= p_max


def rule14_verdict(rep, rep_close, variants=CLEAN_RULES):
    """29 Nov 2026: the 30 Nov read of rule 14 v `rule13` and `rule12`, by the
    agenda's reading rule (claude/card-review-agenda-2026-11-30.md, section 1):
    a variant is ahead only when it is ahead of live at both the first and the
    last pre-start price, p(worse) 0.30 or under at each. The switch was
    Douglas's, so an ahead verdict goes to him; nothing changes the rule here."""
    if not (rep_close or {}).get("variants"):
        return "Verdict: no last-price replay tonight, so the agenda's two-price read cannot be given"
    ahead = [v for v in variants if _ahead(rep, v) and _ahead(rep_close, v)]
    if ahead:
        names = " and ".join(f"`{v}`" for v in ahead)
        return (f"**Verdict: {names} ahead at both prices** (p(worse) 0.30 or under at each); "
                "put the reversal to Douglas with these numbers, rule 14 stays until he answers")
    names = " nor ".join(f"`{v}`" for v in variants)
    return (f"Verdict: neither {names} is ahead at both prices; rule 14 stays "
            "(the agenda's reading: ahead at one price and behind at the other is not ahead)")


def card_tennis_since(rec, rule=10):
    """Settled tennis legs on full-rule Card groups from CARD_RULE `rule` (the
    tennis75 review counts legs under the 85% floor's rule)."""
    n = 0
    for d in (rec or {}).get("days") or []:
        for g in d.get("groups") or []:
            if not str(g.get("name", "")).startswith("Card") or g.get("wide") or g.get("late") or (g.get("rule") or 0) < rule:
                continue
            n += sum(1 for l in g.get("legs") or [] if l.get("sport") == "tennis" and l.get("status") in ("won", "lost"))
    return n


def decisions_section(rec, rep, hist=None, today_=None, floor_z=-2.0, floor_n=50, rep_close=None, withdrawn=None, bookies=None, leads=None, bands=None, sides=None, builder=None, heldpub=None):
    """The pre-registered decisions table: decision, trigger, where it stands,
    status (waiting / **due** / **fired**) and who acts."""
    today_ = today_ or today
    rec, rep = rec or {}, rep or {}
    days_left = (datetime.fromisoformat(REVIEW_DAY).date() - datetime.fromisoformat(today_).date()).days
    vs = rep.get("variants") or {}
    rows = []

    def row(name, trigger, now, status, who): rows.append(f"| {name} | {trigger} | {now} | {status} | {who} |")

    # 1. A sport off the Card (claude/card-tripwire-at-floor-2026-11-14.md)
    for sp, t in (rec.get("cardLegsBySport") or {}).items():
        a = t.get("atFloor") if t.get("atFloor") is not None else t
        z = a.get("z")
        if not (t.get("tripwire") or sp == "tennis"): continue
        row(f"{sp.capitalize()} off the Card", f"{floor_n}+ legs{' at the floor' if t.get('atFloor') is not None else ''}, z {floor_z:g} or under",
            f"{a.get('legs', 0)} legs, z {z if z is not None else 'n/a'}", "**fired**" if t.get("tripwire") else "waiting",
            "the next session, without asking")
    # 2. The floor line (CARD_FLOOR_Z, the page's verdict on the Card record)
    k = rec.get("card") or {}
    z = k.get("z")
    fired = z is not None and _settled(k) >= floor_n and z <= floor_z
    row("The Card's floor line", f"{floor_n}+ settled groups, z {floor_z:g} or under", _tally(k),
        "**fired**" if fired else "waiting", "the page says so; the rule is Douglas's")
    # 22 Nov 2026: the table read rule 13's decisions for three days after
    # rule 14 (19 Nov) set rule 8's constants live: "Rule 13 v rule 12" asked
    # about a rule no longer staked, and the tennis 75% and core-league rows
    # waited on changes rule 14 had already made (their variants equal live).
    # From the record's live rule (`cardLiveRule`) 14 on, the row is rule 14 v
    # the rules it replaced, read on 30 Nov with no change before
    # (claude/card-rule14-rule8-2026-11-19.md); the settled rows become a line.
    live_rule = rec.get("cardLiveRule") or 0
    settled_by14 = []
    if live_rule >= 14:
        t14 = rec.get("cardLive") if rec.get("cardLive") is not None else (rec.get("cardByRule") or {}).get(str(live_rule))
        r13 = vs.get("rule13") or {}
        lead = ""
        if r13.get("pWorse") is not None:
            ahead = (r13.get("vsLivePerDay") or 0) > 0 and r13["pWorse"] <= 0.30
            lead = (f"; **rule 13 ahead on the pool** ({r13.get('legs', 0)} legs; on football-data, dropping the value demand was behind in all five seasons)"
                    if ahead else "; rule 14 not behind on the pool")
        # 24 Nov 2026: the same pairs at each leg's last pre-start price. Rule
        # 14's value demand is read on the price, and the first price is often
        # three days out: Hammarby (23 Nov) passed at 1.22 and failed at 1.16,
        # so the replay at first prices built a group the page refused, while
        # rule 13 (no value demand) barely moves. Read both before the 30 Nov
        # call (claude/card-replay-price-fidelity-2026-11-24.md).
        close = ""
        if (rep_close or {}).get("variants"):
            close = (f"; at the last pre-start price: {_pool(rep_close, 'rule13')}; {_pool(rep_close, 'rule12')}")
        verdict = "; " + rule14_verdict(rep, rep_close) if days_left <= 0 else ""
        # 29 Nov 2026: from the review day the status is the verdict's, so a
        # "rule 14 stays" read is not **due** every night after 30 Nov; ahead
        # at both prices (on any later night too) goes to Douglas, and a night
        # with no last-price replay is due to be read by hand
        # (claude/card-review-after-the-day-2026-11-29.md).
        if days_left > 0: st14 = "waiting"
        elif "Verdict: neither" in verdict: st14 = "reviewed, stays"
        else: st14 = "**due**"
        row(f"Rule {live_rule} (rule 8's constants) v rule 13 and rule 12",
            f"{REVIEW_DAY}, read beside `rule13` and `rule12` on the same days; no Card rule change before then",
            f"{_tally(t14)}; {_pool(rep, 'rule13')}; {_pool(rep, 'rule12')}{lead}{close}{verdict}",
            st14, "Douglas (the switch was his)")
        settled_by14 = ["Settled by rule 14 (19 Nov): tennis back at 75% and core leagues only, so `tennis75` and `m7core` "
                        "equal live and their rows are retired (claude/card-rule14-rule8-2026-11-19.md)."]
    else:
        # 3. Rule 13 v rule 12 (claude/card-rule13-model-only-2026-11-17.md)
        t13 = (rec.get("cardByRule") or {}).get("13")
        due = days_left <= 0 or _settled(t13) >= 50
        r12 = vs.get("rule12") or {}
        lead = ""
        if r12.get("pWorse") is not None:
            lead = "; rule 12 ahead on the pool" if (r12.get("vsLivePerDay") or 0) > 0 and r12["pWorse"] <= 0.30 else "; rule 13 not behind on the pool"
        row("Rule 13 (the model alone) v rule 12", f"{REVIEW_DAY} or 50 settled rule 13 groups; rule 12 ahead at p(worse) 0.30 or under",
            f"{_tally(t13)}; {_pool(rep, 'rule12')}{lead}", "**due**" if due else "waiting", "Douglas (the switch was his)")
        # 4. Tennis floor back to 75% (claude/tennis-floor-85-2026-11-11.md)
        n_t = card_tennis_since(rec)
        t75 = vs.get("tennis75") or {}
        beat = t75.get("pWorse") is not None and (t75.get("vsLivePerDay") or 0) > 0 and t75["pWorse"] <= 0.30
        row("Tennis floor back to 75%", "30 tennis Card legs under rule 10+, `tennis75` ahead at p(worse) 0.30 or under",
            f"{n_t} tennis legs; {_pool(rep, 'tennis75')}", "**due**" if n_t >= 30 and beat else "waiting", "the next session")
        # 5. Core leagues only again (claude/card-wider-leagues-2026-11-11.md)
        mc = vs.get("m7core") or {}
        beat = mc.get("pWorse") is not None and (mc.get("vsLivePerDay") or 0) > 0 and mc["pWorse"] <= 0.30
        row("Core leagues only again", f"{REVIEW_DAY}, `m7core` ahead at p(worse) 0.30 or under", _pool(rep, "m7core"),
            "**due**" if days_left <= 0 and beat else ("waiting (ahead)" if beat else "waiting"), "the 30 Nov review")
    # 6. The opposition floor again (claude/card-m7opp-2026-11-15.md, overtaken by rule 13)
    # m7opp7 since 12 Dec 2026 (claude/card-m7opp7-2026-12-12.md)
    for v in ("m7opp5", "m7opp7", "m7opp9"):
        r = vs.get(v) or {}
        legs = (r.get("legs") or 0)
        pool = r.get("pWorse") is not None and (r.get("vsLivePerDay") or 0) > 0 and r["pWorse"] <= 0.30 and legs >= 100
        fd = fd_side(hist, v)
        fd_ok = len(fd) >= 2 and all(fd_beats(x) for _, x, _ in fd)
        fd_txt = (f"; football-data ahead in {sum(1 for _, x, _ in fd if fd_beats(x))} of {len(fd)} season(s)" if fd
                  else "; no football-data read on file")
        row(f"Opposition floor `{v}`", "beats live on both football-data seasons and the pool, 100+ legs", _pool(rep, v) + fd_txt,
            "**due**" if pool and fd_ok else "waiting",
            ("Douglas (a Card rule change)" if days_left < 0 else "Douglas (no Card rule change before the 30 Nov read)") if live_rule >= 14
            else "Douglas (rule 13 dropped it at his call)")
    # 7. The context veto (claude/context-check-2026-11-11.md)
    a = (rec.get("cardContext") or {}).get("against") or {}
    n = a.get("legs", 0)
    fired = n >= CONTEXT_REVIEW_AT and a.get("rate", 0) >= a.get("model", 1)
    row("Context veto off", f"{CONTEXT_REVIEW_AT} settled \"against\" picks landing at or above the model",
        f"{n} settled" + (f", {a['rate'] * 100:.0f}% v {a['model'] * 100:.0f}%" if n else ""),
        "**fired**" if fired else ("reviewed, stays" if n >= CONTEXT_REVIEW_AT else "waiting"), "the next session, without asking")
    # 8. The Daily 2x (claude/daily-2x-2026-11-17.md)
    d = rec.get("cardDaily") or {}
    dz = d.get("z")
    row("The Daily 2x's rule", "50 settled slips, z -2 or under", _tally(d),
        "**fired**" if _settled(d) >= 50 and dz is not None and dz <= -2 else ("**due**" if _settled(d) >= 50 else "waiting"), "the next session")
    # 9. The List 2x and List long (claude/list-card-2026-11-17.md)
    for key, name, rule in (("cardList", "The List 2x as a method", "30 settled, positive, p(loss) under 0.30"),
                            ("cardListLong", "The List long dropped", "30 settled, under the stake")):
        t = rec.get(key) or {}
        row(name, rule, _tally(t), "**due**" if _settled(t) >= 30 else "waiting", "the next session reads it; a stake line is Douglas's")
    # 10. A hold band for published groups (28 Nov 2026). Rule 14 re-reads the
    # value demand at each build's price and withdraws a published group when a
    # pick fails by any margin (27 Nov: three winners withdrawn on a sub-point
    # miss). The pool replay reads one price a leg, so it cannot test a hold;
    # the withdrawn groups themselves are the evidence. At HOLD_REVIEW_AT
    # settled, landing at or above the model's number, the next session
    # pre-registers a hold-band variant (claude/card-withdrawn-groups-2026-11-28.md,
    # claude/card-hold-band-row-2026-11-28.md). A tally, nothing fitted (Rule 1).
    if withdrawn is not None:
        n, won, exp = _settled(withdrawn), withdrawn.get("won", 0), withdrawn.get("expected", 0) or 0
        st = ("**due**" if won >= exp else "reviewed, no hold band") if n >= HOLD_REVIEW_AT else "waiting"
        row("Hold band for published Card groups",
            f"{HOLD_REVIEW_AT} settled withdrawn groups (the publication log, from {WITHDRAWN_FROM}) landing at or above the model's number",
            f"{withdrawn.get('groups', 0)} withdrawn; " + (f"{won} of {n} won v {exp:.2f} expected, {_ret(withdrawn)}" if n else "none settled"),
            st, "the next session pre-registers the variant; a rule change is Douglas's")
        # 10b. `hold1`, named 8 Dec 2026 (claude/card-withdrawn-margin-2026-12-08.md):
        # the withdrawn groups whose only failure was the value demand missed by
        # under HOLD1_POINTS, read from the margins the build keeps from MARGIN_FROM.
        h = withdrawn.get("sub1") or {}
        hn, hw, he = _settled(h), h.get("won", 0), h.get("expected", 0) or 0
        hst = ("**due**" if hw >= he else "reviewed, no hold band") if hn >= HOLD_REVIEW_AT else "waiting"
        row(f"Hold band `hold1` (value demand missed by under {HOLD1_POINTS:g} point)",
            f"{HOLD_REVIEW_AT} settled such withdrawn groups (margins kept from {MARGIN_FROM}) landing at or above the model's number",
            f"{withdrawn.get('margined', 0)} withdrawal(s) with a margin, {h.get('groups', 0)} under {HOLD1_POINTS:g} point; "
            + (f"{hw} of {hn} won v {he:.2f} expected, {_ret(h)}" if hn else "none settled"),
            hst, "Douglas (a Card rule change the pool replay cannot test)")
    # 10c. `holdpub`, named 18 Dec 2026 (claude/card-held-as-published-2026-12-18.md):
    # the whole Card held as first published against the record, by day.
    if heldpub is not None:
        hp, rc = heldpub.get("held") or {}, heldpub.get("record") or {}
        pd, pw = heldpub.get("perDay"), heldpub.get("pWorse")
        hn = _settled(hp)
        due = hn >= HOLDPUB_REVIEW_AT and (pd or 0) > 0 and pw is not None and pw <= HOLDPUB_P
        now = (f"held {hp.get('groups', 0)} group(s), " + (f"{hp.get('won', 0)} of {hn} won v {hp.get('expected', 0):.2f} expected, {_ret(hp)}" if hn else "none settled")
               + f"; the record on the same days {rc.get('groups', 0)}, "
               + (f"{rc.get('won', 0)} of {_settled(rc)} won v {rc.get('expected', 0):.2f} expected, {_ret(rc)}" if _settled(rc) else "none settled")
               + (f"; held v the record {pd:+.2f} units a day over {heldpub.get('days', 0)} settled day(s)" if pd is not None else "")
               + (f", p(worse) {pw}" if pw is not None else ""))
        row("The Card held as first published (`holdpub`)",
            f"{HOLDPUB_REVIEW_AT}+ settled held groups (the publication log, from {WITHDRAWN_FROM}), ahead of the record at the page's stakes, day-resampled p(worse) {HOLDPUB_P:g} or under",
            now, "**due**" if due else "waiting", "Douglas (a Card rule change the pool replay cannot test)")
    # 11. The Bookies mark (29 Nov 2026). claude/bookies-mark-2026-11-20.md
    # asked for `tools/market_gap.py` at the 30 Nov review: "if marked picks
    # stop landing under the model, the mark goes". Display only, so the next
    # session acts. Read from the results ledger (market_gap.warned, the
    # page's BOOK_GAP, 5 points since 24 Dec 2026), never fitted (Rule 1).
    if bookies and bookies.get("n"):
        n, ld, md, bk = bookies["n"], bookies.get("landed") or 0, bookies.get("model") or 0, bookies.get("bookies") or 0
        sd = (md * (1 - md) / n) ** 0.5 if 0 < md < 1 else 0
        z = round((ld - md) / sd, 1) if sd else 0
        st = "waiting" if days_left > 0 else ("**fired**" if ld >= md else "reviewed, stays")
        row("The Bookies mark", f"{REVIEW_DAY}: marked picks (model 5+ points above the bookmakers, 10+ until 24 Dec 2026) landing at or above the model; the mark goes",
            f"{n} marked picks landed {ld * 100:.1f}% v the model's {md * 100:.1f}% and the bookmakers' {bk * 100:.1f}% (z {z:+.1f} v the model)",
            st, "the next session, without asking (display only)")
    # 12, 13. The Model card's rule and the empty-day filler (29 Nov 2026). The
    # 30 Nov agenda (claude/card-review-agenda-2026-11-30.md, section 2) lists
    # both as gates, and the table had no row for either. Triggers copied from
    # claude/card-modelcard-2026-11-10.md (pool 100+ legs at p(worse) 0.30 or
    # under, and `cardModel` not worse than `card` on both football-data
    # seasons) and claude/card-fillers-2026-11-10.md (`fillrule5` passes the
    # gate on its own legs and the football-data seasons). Either is a Card
    # rule change, and the filler was switched off at Douglas's call, so both
    # name him. A read of the replays, never the record (Rule 1).
    for v, label, key, legs_of, who in (
            ("modelcard", "The Model card's rule", "cardModel", lambda r: r.get("legs") or 0,
             "Douglas (a Card rule change)" if days_left < 0 else "Douglas (a Card rule change; no change before the 30 Nov read)"),
            ("fillrule5", "A filler again (`fillrule5`)", "cardFillRule5", gate_legs,
             "Douglas (the filler went off at his call, 11 Nov)")):
        r = vs.get(v) or {}
        n = legs_of(r)
        pool = _ahead(rep, v) and n >= GATE_LEGS
        fd = [(s.get("season") or k, s[key].get("return"), s["card"].get("return"))
              for k, s in ((hist or {}).get("seasons") or {}).items()
              if isinstance(s, dict) and isinstance(s.get(key), dict) and isinstance(s.get("card"), dict)]
        if v == "modelcard":
            ok = sum(1 for _, a, b in fd if a is not None and b is not None and a >= b)
            fd_txt = f"; football-data not worse in {ok} of {len(fd)} season(s)" if fd else "; no football-data read on file"
        else:
            ok = sum(1 for _, a, b in fd if a is not None and b is not None and a > b)
            fd_txt = f"; football-data ahead in {ok} of {len(fd)} season(s)" if fd else "; no football-data read on file"
        fd_ok = len(fd) >= 2 and ok == len(fd)
        now = (_pool(rep, v) if v == "modelcard" else
               (f"`{v}` {n} filler legs, v live {r.get('vsLivePerDay', 0):+.2f} a day, p(worse) {r['pWorse']}"
                if r.get("pWorse") is not None else _pool(rep, v)))
        row(label, f"beats live on the pool at {GATE_LEGS}+ {'filler ' if v != 'modelcard' else ''}legs, p(worse) {GATE_P:.2f} or under, "
            f"and {'not worse than' if v == 'modelcard' else 'ahead of'} the Card on both football-data seasons",
            now + fd_txt, "**due**" if pool and fd_ok else "waiting", who)
    # 14. An on-its-day Card (30 Nov 2026, claude/card-review-2026-11-30.md
    # section 4): groups published 48h+ before their first start, read from
    # lead_time_tally. Pre-registering a variant is the next session's; a
    # rule change is Douglas's.
    if leads:
        far = leads.get("48h+") or {}
        n, won, exp = _settled(far), far.get("won", 0), far.get("expected", 0) or 0
        st = ("**due**" if won < exp else "reviewed, no change") if n >= LEAD_REVIEW_AT else "waiting"
        now = "; ".join(f"{k} {b.get('won', 0)} of {_settled(b)} won v {b.get('expected', 0) or 0:.2f} expected, {_ret(b)}"
                        for k, b in leads.items() if _settled(b))
        row("An on-its-day Card (publish lead time)",
            f"{LEAD_REVIEW_AT} settled groups first shown 48h+ before their first start, under the model's number",
            now or "none settled", st, "the next session pre-registers the variant; a rule change is Douglas's")
    # 15. The Card's 1.30-1.60 price band (30 Nov 2026,
    # claude/card-price-band-row-2026-11-30.md): the 19 Nov note's revisit
    # line, read nightly on the Card-rule legs of the results ledger.
    if bands:
        wk = f"{PRICE_BAND_WATCH[0]:.2f}-{PRICE_BAND_WATCH[1]:.2f}"
        w = bands.get(wk) or {}
        fired = (w.get("n") or 0) >= PRICE_BAND_AT and w.get("z") is not None and w["z"] <= PRICE_BAND_Z
        now = "; ".join(f"{k} {b['n']} legs landed {b['landed']} v the model's {b['model']:.1f} (z {b['z']:+.2f}), "
                        f"{b['ret'] * 100:+.1f}% flat" for k, b in bands.items() if b.get("n") and b.get("z") is not None)
        row("The Card's 1.30-1.60 legs", f"{PRICE_BAND_AT}+ Card-rule legs at 1.30-1.60 on the results ledger (from {PRICE_BAND_FROM}), "
            f"landing z {PRICE_BAND_Z:g} or under v the model", now or "none settled",
            "**due**" if fired else "waiting", "the next session pre-registers a variant; a rule change takes the gate")
    # 16. Three picks a competition (`comp3`, 30 Nov 2026). The 30 Nov review
    # named it the real-price window's one variant to watch (ahead of live at
    # both prices, changing only NBA-heavy nights) and the table had no row,
    # so its gate lived only in claude/card-comp3-2026-11-16.md. Pool: ahead
    # at the first and the last pre-start price, p(worse) GATE_P or under at
    # each, GATE_LEGS+ legs (the agenda's two-price reading). Football-data:
    # no season behind and at least one ahead. A football-data season can be
    # identical (no league puts three clear picks in one 2x), which beats
    # nothing and refuses nothing: all seasons ahead goes to the next session,
    # as the note pre-registered; a pass with an identical season goes to
    # Douglas. A read of the replays, never the record (Rule 1).
    r = vs.get("comp3")
    if r:
        rc = ((rep_close or {}).get("variants") or {}).get("comp3") or {}
        fd = fd_side(hist, "comp3")
        n_ahead = sum(1 for _, x, _ in fd if fd_beats(x))
        n_same = sum(1 for _, x, _ in fd if x.get("identical"))
        n_behind = len(fd) - n_ahead - n_same
        both = _ahead(rep, "comp3") and _ahead(rep_close, "comp3")
        legs_ok = (r.get("legs") or 0) >= GATE_LEGS and (rc.get("legs") or 0) >= GATE_LEGS
        fd_ok = len(fd) >= 2 and n_behind == 0 and n_ahead >= 1
        now = _pool(rep, "comp3")
        if r.get("daysDiffer") is not None:
            now += f", differs on {r['daysDiffer']} day(s), {r['legsDiffer']} leg(s)"
        now += (f"; at the last pre-start price {rc.get('vsLivePerDay', 0):+.2f} a day, p(worse) {rc['pWorse']}, {rc.get('legs', 0)} legs"
                if rc.get("pWorse") is not None else "; no last-price read tonight")
        now += (f"; football-data ahead in {n_ahead}, identical in {n_same}, behind in {n_behind} of {len(fd)} season(s)"
                if fd else "; no football-data read on file")
        due = both and legs_ok and fd_ok
        row("Three picks a competition (`comp3`)",
            f"ahead of live on the pool at the first and last price, {GATE_LEGS}+ legs, p(worse) {GATE_P:.2f} or under at each; "
            "no football-data season behind",
            now, "**due**" if due else "waiting",
            "the next session, without asking (`COMP_MAX` 3, a `CARD_RULE` bump)" if n_same == 0
            else "Douglas (a football-data season is identical, so only the pool has read it)")
    # 17. The 1.5x payout (`pay15`, 30 Nov 2026). The 30 Nov review named it,
    # with `comp3`, ahead of live at both prices in the real-price window, and
    # its gate lived only in claude/card-payout-bands-2026-11-11.md ("its own
    # legs reach 100 with p(worse) <= 0.30 against live"). Read here by
    # CLAUDE.md's whole gate: the pool at the first and the last pre-start
    # price, GATE_LEGS+ legs and p(worse) GATE_P or under at each, and ahead on
    # every football-data season (an identical season beats nothing). The
    # payout order is Douglas's own (3x, 2.5x, 2x, 1.5x, 11 Nov), and a second
    # group is a change of the Card's shape, so a pass goes to him. A read of
    # the replays, never the record (Rule 1). claude/card-pay15-row-2026-11-30.md
    r = vs.get("pay15")
    if r:
        rc = ((rep_close or {}).get("variants") or {}).get("pay15") or {}
        fd = fd_side(hist, "pay15")
        n_ahead = sum(1 for _, x, _ in fd if fd_beats(x))
        both = _ahead(rep, "pay15") and _ahead(rep_close, "pay15")
        legs_ok = (r.get("legs") or 0) >= GATE_LEGS and (rc.get("legs") or 0) >= GATE_LEGS
        fd_ok = len(fd) >= 2 and n_ahead == len(fd)
        now = _pool(rep, "pay15")
        if r.get("daysDiffer") is not None:
            now += f", differs on {r['daysDiffer']} day(s), {r['legsDiffer']} leg(s)"
        now += (f"; at the last pre-start price {rc.get('vsLivePerDay', 0):+.2f} a day, p(worse) {rc['pWorse']}, {rc.get('legs', 0)} legs"
                if rc.get("pWorse") is not None else "; no last-price read tonight")
        now += (f"; football-data ahead in {n_ahead} of {len(fd)} season(s)" if fd else "; no football-data read on file")
        row("The 1.5x payout (`pay15`)",
            f"ahead of live on the pool at the first and last price, {GATE_LEGS}+ legs, p(worse) {GATE_P:.2f} or under at each; "
            "ahead on both football-data seasons",
            now, "**due**" if (both and legs_ok and fd_ok) else "waiting",
            "Douglas (the payout order is his; a second, labelled group changes the Card's shape)")
    # 19. A ceiling on the model's lead over the bookmakers (`m7near5`,
    # `m7near10`, 7 Dec 2026, claude/card-near-market-2026-12-07.md). Read by
    # CLAUDE.md's whole gate as for `pay15`: the pool at the first and the
    # last pre-start price, GATE_LEGS+ legs and p(worse) GATE_P or under at
    # each, ahead on every football-data season. A pass sets
    # CARD_MODEL_ABOVE_MAX with a CARD_RULE bump; the leg rule was Douglas's
    # own choice (rule 14), so a pass goes to him with the numbers.
    # 8 Dec 2026: the builder variants (`m7pickfair`, `m7pickhalf`,
    # claude/card-builder-fair-2026-12-08.md) read by the same whole gate;
    # a pass sets groupings.CARD_CHOOSE_BY with a CARD_RULE bump, Douglas's.
    # 10 Dec 2026: the 1.30 price floor (`m7floor130`, CARD_ODDS 1.30-1.90,
    # pre-registered by #727, claude/card-floor130-2026-12-09.md) read by the
    # same whole gate; a pass sets CARD_ODDS with a CARD_RULE bump, Douglas's
    # (claude/card-floor130-row-2026-12-10.md).
    # 12 Dec 2026: the model at 70%+ (`m7min70`, CARD_FAIR_MIN 0.70) the same
    # way; a pass sets CARD_FAIR_MIN with a CARD_RULE bump, Douglas's
    # (claude/card-m7min70-2026-12-12.md).
    named = {"m7pickfair": "The group chosen on the bookmakers' fair chance (`m7pickfair`)",
             "m7pickhalf": "The group chosen halfway between the model and the bookmakers (`m7pickhalf`)",
             "m7floor130": "No Card leg under 1.30 (`m7floor130`)",
             "m7min70": "The model at 70%+ on every Card leg (`m7min70`)"}
    who = {"m7pickfair": "Douglas (how the Card chooses; the model as the source of truth was his call)",
           "m7pickhalf": "Douglas (how the Card chooses; the model as the source of truth was his call)"}
    for v, line in (("m7near5", 5), ("m7near10", 10), ("m7pickfair", None), ("m7pickhalf", None),
                    ("m7floor130", None), ("m7min70", None)):
        r = vs.get(v)
        if not r:
            continue
        rc = ((rep_close or {}).get("variants") or {}).get(v) or {}
        fd = fd_side(hist, v)
        n_ahead = sum(1 for _, x, _ in fd if fd_beats(x))
        both = _ahead(rep, v) and _ahead(rep_close, v)
        legs_ok = (r.get("legs") or 0) >= GATE_LEGS and (rc.get("legs") or 0) >= GATE_LEGS
        fd_ok = len(fd) >= 2 and n_ahead == len(fd)
        now = _pool(rep, v)
        if r.get("daysDiffer") is not None:
            now += f", differs on {r['daysDiffer']} day(s), {r['legsDiffer']} leg(s)"
        now += (f"; at the last pre-start price {rc.get('vsLivePerDay', 0):+.2f} a day, p(worse) {rc['pWorse']}, {rc.get('legs', 0)} legs"
                if rc.get("pWorse") is not None else "; no last-price read tonight")
        now += (f"; football-data ahead in {n_ahead} of {len(fd)} season(s)" if fd else "; no football-data read on file")
        row(named.get(v) or f"The model at most {line} points above the bookmakers (`{v}`)",
            f"ahead of live on the pool at the first and last price, {GATE_LEGS}+ legs, p(worse) {GATE_P:.2f} or under at each; "
            "ahead on both football-data seasons",
            now, "**due**" if (both and legs_ok and fd_ok) else "waiting",
            who.get(v, "Douglas (a Card rule change; rule 14 was his call)"))
    # 18. The college side tripwires (4 Dec 2026). sports.WARY_TRIP_N /
    # WARY_TRIP_Z (15 Nov, away picks) and NEUTRAL_TRIP_FROM (4 Dec, neutral
    # picks published after the 28 Nov neutral-court fix) were pre-registered
    # with "a release, a note, no further question", but no review printed
    # them. Read from sports-record.json `bySide`, a tally of the record
    # (Rule 1: the record is read to act on a pre-registered line, never fitted).
    # claude/reserve-other-sports-gap-2026-12-04.md
    for sp, t in sorted((sides or {}).items()):
        rule = t.get("rule") or {}
        for kind, key, fired_key, since in (("away", "away", "tripwire", None),
                                            ("neutral", "neutralSinceFix", "neutralTripwire", rule.get("neutralFrom"))):
            if since is None and kind == "neutral":
                continue
            a = t.get(key)
            now = (f"{a['n']} picks, {a['landed']} landed ({a['rate'] * 100:.0f}% v {a['quoted'] * 100:.0f}% quoted), z {a['z']:+.2f}"
                   if a else "no picks yet")
            row(f"College {kind} picks off the reserve ({sp})",
                f"{rule.get('n', 100)}+ {kind} picks at {rule.get('min', 0.7) * 100:.0f}%+"
                + (f" published from {since}" if since else "") + f", z {rule.get('z', -2.0):g} or under",
                now, "**fired**" if t.get(fired_key) else "waiting", "the next session, without asking (a release, a note)")
    # 20. The builder's choice (8 Dec 2026, claude/card-builder-choice-2026-12-08.md):
    # the legs the Card chose against a same-day random draw from the rule's
    # own admitted legs, counted from BUILDER_FROM; the read from
    # PRICE_BAND_FROM that set the line is shown beside it.
    if builder and (builder.get("forward") or builder.get("window")):
        fw, wn = builder.get("forward") or {}, builder.get("window") or {}

        def says(b):
            c, o = b["chosen"], b["other"]
            pr = lambda x: (f" and the price's {x['price']:.1f} (z {x['zPrice']:+.2f})"
                            if x.get("price") is not None and x.get("zPrice") is not None else "")
            return (f"chosen {c['n']} legs landed {c['landed']} v the model's {c['model']:.1f} (z {c['z']:+.2f}){pr(c)}, "
                    f"{c['ret'] * 100:+.1f}% flat; the rule's other {o['n']} landed {o['landed']} v {o['model']:.1f}"
                    + (f" (z {o['z']:+.2f})" if o.get("z") is not None else "") + pr(o)
                    + f"; same-day random draws as bad {b['p']:.2f} of the time")
        n = (fw.get("chosen") or {}).get("n", 0)
        due = n >= BUILDER_AT and fw.get("p") is not None and fw["p"] <= BUILDER_P and fw["chosen"]["landed"] < fw["chosen"]["model"]
        now = (f"from {BUILDER_FROM}: {says(fw)}" if fw else f"from {BUILDER_FROM}: none settled")
        if wn:
            now += f"; the read that set the line, from {wn.get('since')}: {says(wn)}"
        row("The builder's choice (chosen legs v the rule's other legs)",
            f"{BUILDER_AT}+ settled chosen legs from {BUILDER_FROM}, under the model, a same-day random draw "
            f"from the rule's admitted legs as bad {BUILDER_P:.2f} of the time or less",
            now, "**due**" if due else "waiting",
            "the next session pre-registers a builder variant on the replay; a rule change takes the gate")
    fill_off = ["Settled at Douglas's call (11 Nov, `CARD_FILLER` False): the wider-rule filler `fillwide` is off, "
                                   "so its pre-registered drop has nothing left to drop; it keeps replaying (claude/card-filler-off-2026-11-11.md)."]
    head = [f"## Pre-registered decisions ({REVIEW_DAY} review in {days_left} day(s))" if days_left > 0
            else f"## Pre-registered decisions (the {REVIEW_DAY} review is due)" if days_left == 0
            else f"## Pre-registered decisions (the {REVIEW_DAY} review was held)", "",
            "| decision | trigger | now | status | who acts |", "|---|---|---|---|---|"]
    live = [r for r in rows if "**fired**" in r or "**due**" in r]
    tail = [f"**{len(live)} decision(s) due or fired: the next build session acts on each as its row says.**" if live
            else "Nothing due or fired; every trigger is copied from the note behind it."]
    return head + rows + [""] + fill_off + tail + settled_by14 + [""]


CHAIN_FROM = "2026-11-17"   # first full UK day of the briefing chain (16 Nov's morning predates it)
BRIEF_LATE = 60    # minutes: a slot whose median push is later than this is named in bold


def briefing_section(st, days=14, today_=None):
    """13 Nov 2026: how late each briefing push went, from
    groupings-archive/briefed.json "log" (notify.mark_sent). The pushes come
    from the first build at or after each slot's hour, and GitHub runs
    scheduled builds late at busy times (12 Nov lunch 2h18 late, night 1h40),
    so a late slot is a late price for Douglas. Health only."""
    from datetime import date as _d, timedelta as _td
    log = [e for e in ((st or {}).get("log") or []) if isinstance(e, dict)]
    if today_: log = [e for e in log if e.get("date", "") >= (_d.fromisoformat(today_) - _td(days=days)).isoformat()]
    if not log: return []
    out = [f"## Briefing pushes (last {days} days, minutes after the slot's hour)", "",
           "| slot | sent | median | worst | skipped |", "|---|---|---|---|---|"]
    late = []
    for name in ("morning", "lunch", "evening", "night"):
        sent = sorted(e["late"] for e in log if e.get("slot") == name and e.get("late") is not None)
        skip = sum(1 for e in log if e.get("slot") == name and e.get("skipped"))
        if not sent and not skip: continue
        med = sent[len(sent) // 2] if sent else None
        out.append(f"| {name} | {len(sent)} | {med if med is not None else 'n/a'} | {sent[-1] if sent else 'n/a'} | {skip} |")
        if (med is not None and med > BRIEF_LATE) or skip: late.append(name)
    out.append(f"**Late or skipped: {', '.join(late)}.**" if late else f"Every slot's median push within {BRIEF_LATE} minutes, none skipped.")
    # 16 Nov 2026: the 14-day medians mix the cron days with the chain's
    # (briefing_watch.py --wait from CHAIN_FROM), so the chain gets its own line.
    chain = sorted(e["late"] for e in log if e.get("date", "") >= CHAIN_FROM and e.get("late") is not None)
    cskip = sum(1 for e in log if e.get("date", "") >= CHAIN_FROM and e.get("skipped"))
    if chain or cskip:
        med = chain[len(chain) // 2] if chain else None
        out.append(f"Since the briefing chain ({CHAIN_FROM}, `briefing_watch.py --wait`): {len(chain)} sent, median "
                   f"{med if med is not None else 'n/a'} minutes late, worst {chain[-1] if chain else 'n/a'}, {cskip} skipped. "
                   "A slot the chain sends lands about five minutes after its hour; later means the chain broke "
                   "(a build that did not dispatch `briefing-next`).")
    return out + [""]


def coverage_lines(rep, record):
    """10 Nov 2026: the live row of the replay beside the live Card the record
    holds over the same days. Until 10 Nov most live legs were archived only as
    estimates, so the replay rebuilt none of the live Card (0 groups against 21
    from 29 Oct to 9 Nov) and its "live" row read as if the Card had made
    nothing. Full-rule groups only: the wider-rule filler and late groups apart."""
    live = (rep.get("variants") or {}).get("live")
    if not live or not rep.get("from") or not rep.get("to"): return []
    by_rule = rule_coverage(rep, record)
    if by_rule is not None: return by_rule
    held = sum(1 for d in record.get("days") or [] if rep["from"] <= d.get("date", "") <= rep["to"]
               for g in d.get("groups") or [] if str(g.get("name", "")).startswith("Card") and not g.get("wide") and not g.get("late"))
    if not held: return []
    if live["groups"] >= held:
        return [f"Coverage: the replay's live row rebuilt {live['groups']} groups; the record holds {held} live Card groups over these days."]
    return [f"Coverage: the record holds **{held}** live Card groups over these days; the replay rebuilt {live['groups']}. "
            "The gap is legs archived only as estimates (every leg from 10 Nov carries its first real price), so the replay "
            "reads the rules against each other on the legs it has, not the live Card's own return."]


POOL_REAL_FROM = "2026-11-10"  # every pool leg from here carries its first real price


def rule_coverage(rep, record, today_=None):
    """24 Nov 2026: the record's Card groups beside the replay of the rule each
    one ran under, on that rule's own live days. The old line set every live
    group over the window (rules 1 to 14) against the replay's live row (rule
    14 alone) and blamed the gap on estimate-only legs: 33 v 10 on 24 Nov, when
    most of the gap was the rule. None when the replay predates `groupDays`."""
    rules = rep.get("rules") or []
    if not rules or any("groupDays" not in r for r in rules): return None
    today_ = today_ or today
    lo, hi = rep["from"], min(rep["to"], today_)
    held, pending = {}, set()
    for d in record.get("days") or []:
        day = d.get("date", "")
        if not (lo <= day < hi): continue
        for g in d.get("groups") or []:
            if not str(g.get("name", "")).startswith("Card") or g.get("wide") or g.get("late"): continue
            if g.get("status") not in ("won", "lost"): pending.add(day); continue
            held.setdefault(g.get("rule"), []).append(day)
    if not held: return []
    spans = {r["rule"]: r for r in rules}
    parts, n_held, n_rep, early = [], 0, 0, 0
    for rule in sorted(held, key=lambda x: (x is None, x if isinstance(x, int) else 0)):
        days = held[rule]; r = spans.get(rule)
        if not r:
            parts.append(f"rule {rule} {len(days)} v not replayed"); n_held += len(days); continue
        a, b = max(r["from"], lo), min(r["to"] or hi, hi)
        live_days = {d for d in r["groupDays"] if a <= d <= b and d < hi and d not in pending}
        h = sum(1 for d in days if a <= d <= b)
        out = len(days) - h  # held on a day outside the rule's own span (a group built the day before a switch)
        k = sum(r["groupDays"][d] for d in live_days)
        n_held += len(days); n_rep += k
        early += sum(1 for d in days if d < POOL_REAL_FROM)
        parts.append(f"rule {rule} {len(days)} v {k}" + (f" ({out} dated outside its span)" if out else ""))
    last = max(d for v in held.values() for d in v)
    return [f"Coverage, by the rule each day ran: the record holds {n_held} settled live Card group(s) from {lo} to {last}; the replay of the rule live that day rebuilt {n_rep} on the same days ({'; '.join(parts)}). "
            + (f"{early} of the record's groups fall before {POOL_REAL_FROM}, when most legs were archived only as estimates, "
               "so the replay misses them; from then on a gap is the price the rule was read on (the Fidelity line). "
               if early else "")
            + "The variant table reads the rules against each other on the legs the pool has, not the live Card's own return."]


def _published(rec, rule, start, end):
    """{date: [picks]} of the record's full-rule Card groups under `rule`,
    settled days only (a pending leg is not in the replay's pool)."""
    out, pending = {}, set()
    for d in rec.get("days") or []:
        day = d.get("date", "")
        if not (start <= day <= end): continue
        for g in d.get("groups") or []:
            if not str(g.get("name", "")).startswith("Card") or g.get("wide") or g.get("late") or g.get("rule") != rule:
                continue
            if g.get("status") not in ("won", "lost"): pending.add(day); continue
            out.setdefault(day, []).append(sorted(l.get("pick") for l in g.get("legs") or []))
    return out, pending


def fidelity_lines(rec, rep, rep_close=None, today_=None):
    """24 Nov 2026: the replay's live row against the Card the page published
    on the live rule's own days, at first and at last pre-start prices. The
    pool replay reads each leg at its first real price, written up to three
    days before the start; the page rebuilds every group until its first
    kick-off on that build's prices. A rule that reads the price (rule 14's
    value demand) can pass a leg at the first price that the page refused
    later, so the replay's live row is not the page's Card. This names how
    often they agree, so the 30 Nov read knows which price to trust."""
    rec, rep = rec or {}, rep or {}
    rule = rec.get("cardLiveRule")
    if not rule or not (rep.get("variants") or {}).get("live"): return []
    start = next((r.get("from") for r in rep.get("rules") or [] if r.get("rule") == rule and r.get("from")), None)
    if not start: return []
    today_ = today_ or today
    end = min(rep.get("to") or today_, today_)
    pub, pending = _published(rec, rule, start, end)
    # every settled day of the live rule counts, a day with no group included
    alld = [d for d in sorted({x.get("date", "") for x in rec.get("days") or []}) if start <= d < today_ and d not in pending]
    if not alld: return []
    n_pub = sum(len(pub.get(d, [])) for d in alld)
    parts = []
    for label, r in (("first", rep), ("last pre-start", rep_close)):
        gl = ((r or {}).get("variants") or {}).get("live", {}).get("groupList")
        if gl is None: continue
        if any("picks" not in g for g in gl): continue
        rp = {}
        for g in gl:
            if g.get("date") in alld: rp.setdefault(g["date"], []).append(sorted(g["picks"]))
        same = sum(1 for d in alld for p in rp.get(d, []) if p in pub.get(d, []))
        off = [d for d in alld if bool(rp.get(d)) != bool(pub.get(d))]
        parts.append(f"at {label} prices {sum(len(v) for v in rp.values())} group(s), {same} with the page's picks"
                     + (f", a group on one side only on {', '.join(d[5:] for d in off)}" if off else ""))
    if not parts: return []
    return [f"Fidelity (rule {rule}, {alld[0]} to {alld[-1]}, {len(alld)} settled day(s)): the page published {n_pub} group(s); "
            f"the replay's live row {'; '.join(parts)}. The replay reads a leg at one price, the page at each build's; "
            "a gap here is the price the rule was read on, or the page holding a group from an earlier build, not a different rule."]


def _first_published(day, picks, archive="groupings-archive"):
    """When the page first published the Card group with these picks, from the
    day's archive file (`first`), or None."""
    try:
        with open(os.path.join(archive, f"{day}.json")) as f: arch = json.load(f)
    except Exception:
        return None
    for g in arch.get("groups") or []:
        if str(g.get("name", "")).startswith("Card") and sorted(l.get("pick") for l in g.get("legs") or []) == picks:
            return g.get("first")
    return None


def _pool_held(day, archive="groupings-archive"):
    """29 Nov 2026: pick -> why the replay left out a leg the pool holds for
    a Card day ("no result on file yet" or "at the model's estimate only"),
    over the pool files from the day before to the day after
    (card_integrity.pool_index: a Card day runs 07:00 UK to 07:00, so a late
    game sits in the next file). Empty when the pool cannot be read."""
    try:
        import card_integrity as CI
        idx = CI.pool_index(day, archive)
    except Exception:
        return {}
    out = {}
    for (_, pick), row in idx.items():
        moved = _moved_to(day, row, archive)
        out[pick] = (f"moved to {moved[5:]} (replayed there)" if moved else
                     "no result on file yet" if CI.replayable(row) else "at the model's estimate only")
    return out


_KEPT = {}


def _moved_to(day, row, archive):
    """8 Dec 2026: the Card day a pool row's fixture was last placed on, when
    that is not `day`, else None. The replay keeps a moved fixture on its
    latest placement (groupings.pool_rows), so a pick the page grouped on its
    first day is read on the day it moved to; the review had called such a
    pick "no result on file yet" (Tatjana Maria, 2 Dec's Card, played 3 Dec,
    graded; claude/card-review-fidelity-moved-2026-12-08.md)."""
    try:
        import groupings as G
        own = G.uk_slot(row)
        if not own or own[0] != day:
            return None     # a game of the day before or after, read in its own file
        if archive not in _KEPT:
            kept = {}
            for _, r in G.pool_rows(archive):
                kept.setdefault((r.get("sport"), r.get("event"), r.get("pick")), []).append(r)
            _KEPT[archive] = kept
        for k in _KEPT[archive].get((row.get("sport"), row.get("event"), row.get("pick")), []):
            if G._same_fixture(row, k):
                slot = G.uk_slot(k)
                return slot[0] if slot and slot[0] != day else None
    except Exception:
        return None
    return None


def _why_group(picks, faults, held=None):
    """One group's picks read against one price's leg faults: (kind, words).
    kind is "missing" (a pick not in the pool), "held" (in the pool but not
    replayed: no result on file yet, or an estimate only; 29 Nov 2026, UPNFM
    on 28 Nov had been called "not in the pool"), "moved" (every such pick's
    game moved to another day, where the replay reads it; 8 Dec 2026),
    "price" (a pick refused at
    this price) or "choice" (every pick clear: the same legs grouped another
    way)."""
    held = held or {}
    gone = [p for p in picks if p not in faults]
    bad = [(p, faults[p]) for p in picks if faults.get(p)]
    kept = [p for p in gone if p in held]
    if kept:
        whys = {}
        for p in kept: whys.setdefault(held[p], []).append(p)
        words = "; ".join(f"in the pool, {w}: " + ", ".join(ps) if w.startswith(("no ", "moved ")) else f"in the pool {w}: " + ", ".join(ps)
                          for w, ps in whys.items())
        lost = [p for p in gone if p not in held]
        if lost: words += "; not in the pool: " + ", ".join(lost)
        # 8 Dec 2026: a pick read on the day its fixture moved to is not a gap
        moved = not lost and all(held[p].startswith("moved ") for p in kept)
        return ("moved" if moved else "held"), words
    if gone: return "missing", "not in the pool: " + ", ".join(gone)
    if bad: return "price", "; ".join(f"{p} {why}" for p, why in bad)
    return "choice", "every pick clear"


def _page_read(day, picks, archive="groupings-archive"):
    """25 Nov 2026: what the page saw of a replay-only group's picks, from the
    empty-day log (groupings.log_short, groupings-archive/card-short.json):
    whether any build had them all clear of the rule together, else how many
    builds each was clear at, and the last build's reason. None when the log
    has no entry for the day (days before it was kept)."""
    try:
        with open(os.path.join(archive, "card-short.json")) as f: es = (json.load(f) or {}).get(day) or []
    except Exception:
        return None
    if not es: return None
    clear = [{c[0] for c in e.get("clear") or []} for e in es]
    together = sum(1 for c in clear if set(picks) <= c)
    head = f"the page's own reads, {len(es)} logged from {es[0]['at'][5:16].replace('T', ' ')} UTC"
    last = es[-1].get("why")
    if together:
        return f"{head}: all clear together at {together} (the page grouped them another way or held a group); last read {last}"
    each = ", ".join(f"{p} {sum(1 for c in clear if p in c)}" for p in picks)
    return f"{head}: never all clear together (clear in: {each}); last read {last}"


# 16 Dec 2026 (night): the block below named every differing group from the
# live rule's first day, about 500 characters more each day; the 16 Dec review
# stood 168 characters under BODY_MAX. Groups of the last FIDELITY_FULL_DAYS
# settled days are named; earlier ones are counted in the tally and in one
# closing line (claude/review-fidelity-short-2026-12-16.md).
FIDELITY_FULL_DAYS = 7


def fidelity_why(rec, rep, rep_close=None, today_=None, archive="groupings-archive", full_days=None):
    """24 Nov 2026 (evening): why each group differs between the page and the
    replay's live row on the live rule's settled days, read on the replay's
    own leg faults (card_replay `legFaults`) at first and at last pre-start
    prices. On 21 Nov the page held a group published the evening before
    (Galatasaray, FK Mlada Boleslav, Rapid Wien) whose picks were all clear
    at both prices: the replay grouped the same legs another way, which is
    the page's hold (a group stands from its first build), not the price."""
    rec, rep = rec or {}, rep or {}
    rule = rec.get("cardLiveRule")
    live = (rep.get("variants") or {}).get("live") or {}
    if not rule or "legFaults" not in live or any("picks" not in g for g in live.get("groupList") or []): return []
    start = next((r.get("from") for r in rep.get("rules") or [] if r.get("rule") == rule and r.get("from")), None)
    if not start: return []
    today_ = today_ or today
    end = min(rep.get("to") or today_, today_)
    pub, pending = _published(rec, rule, start, end)
    alld = [d for d in sorted({x.get("date", "") for x in rec.get("days") or []}) if start <= d < today_ and d not in pending]
    prices = [("first", live)]
    cl = ((rep_close or {}).get("variants") or {}).get("live") or {}
    if "legFaults" in cl and all("picks" in g for g in cl.get("groupList") or []): prices.append(("last pre-start", cl))
    rp = {d: [sorted(g["picks"]) for g in live.get("groupList") or [] if g.get("date") == d] for d in alld}
    tally, page_lines, rep_lines = Counter(), [], []
    full_days = FIDELITY_FULL_DAYS if full_days is None else full_days
    cut = (date.fromisoformat(alld[-1]) - timedelta(days=full_days - 1)).isoformat() if alld else ""
    older = {"page": 0, "replay": 0, "days": []}
    for d in alld:
        named = d >= cut
        for picks in pub.get(d, []):
            if picks in rp[d]: continue
            if not named:
                held = _pool_held(d, archive) if any(p not in ((live.get("legFaults") or {}).get(d) or {}) for p in picks) else {}
                tally[_why_group(picks, (live.get("legFaults") or {}).get(d) or {}, held)[0]] += 1
                older["page"] += 1; older["days"].append(d)
                continue
            reads = []
            held = _pool_held(d, archive) if any(p not in ((live.get("legFaults") or {}).get(d) or {}) for p in picks) else {}
            for label, r in prices:
                kind, words = _why_group(picks, (r.get("legFaults") or {}).get(d) or {}, held)
                if label == "first": tally[kind] += 1
                reads.append(f"at {label} prices {words}")
            first = _first_published(d, picks, archive)
            page_lines.append(f"{d[5:]} {', '.join(picks)}" + (f" (first published {first[5:16].replace('T', ' ')} UTC)" if first else "")
                              + ": " + "; ".join(reads))
        for picks in rp[d]:
            if picks in pub.get(d, []): continue
            if not named:
                older["replay"] += 1; older["days"].append(d)
                continue
            reads = []
            for label, r in prices[1:]:
                faults = (r.get("legFaults") or {}).get(d) or {}
                kind, words = _why_group(picks, faults, _pool_held(d, archive) if any(p not in faults for p in picks) else {})
                reads.append(f"at {label} prices {words}")
            pr = _page_read(d, picks, archive)
            if pr: reads.append(pr)
            rep_lines.append(f"{d[5:]} {', '.join(picks)}" + (": " + "; ".join(reads) if reads else ""))
    if not page_lines and not rep_lines and not older["days"]: return []
    out = []
    if tally:
        n = sum(tally.values())
        out.append(f"Why the replay did not rebuild {n} of the page's group(s), read at first prices: "
                   f"{tally['price']} a pick refused at that price, {tally['choice']} every pick clear (the replay grouped the same legs "
                   f"another way; the page holds a group from the build that first published it), "
                   + (f"{tally['held']} a pick in the pool the replay could not settle or price, " if tally["held"] else "")
                   + (f"{tally['moved']} a pick whose game moved to another day (the replay reads it there), " if tally["moved"] else "")
                   + f"{tally['missing']} a pick not in the pool.")
    out += [f"- page: {x}" for x in page_lines]
    out += [f"- replay at first prices, not on the page: {x}" for x in rep_lines]
    if older["days"]:
        out.append(f"- earlier, {min(older['days'])[5:]} to {max(older['days'])[5:]}: {older['page']} page group(s) and "
                   f"{older['replay']} replay-only group(s) differ, counted above, not named "
                   f"(the last {full_days} days are named in full)")
    return out


def kelly_line(s):
    """Kelly stakes nothing when the sample lands at or under the bookmakers'
    chance (tools/staking.py `sim`): say so rather than print a 0% return and
    a 0% drawdown, which read as a safe strategy (10 Nov 2026)."""
    if (s.get("landedOverExpected") or 0) <= 1:
        return (f"- Kelly (quarter and half): stakes nothing, the groups landed {s.get('landedOverExpected')} times the bookmakers' "
                "expectation, so no group shows an edge to size")
    q, h = s["quarterKelly"], s["halfKelly"]
    return (f"- quarter Kelly: median {pct(q['median'])}, drawdown (95%) {q['p95Drawdown'] * 100:.0f}%; "
            f"half Kelly: median {pct(h['median'])}, drawdown (95%) {h['p95Drawdown'] * 100:.0f}%")


def rule6_lines(rep):
    """11 Nov 2026: the variants pre-registered on the rule 6 Card are built on
    it (card_replay.RULE6_FAMILY) and also paired against `rule6`, their own
    base: whether the change helps the old rule, apart from rule 6 v live."""
    fam = [(v, r) for v, r in sorted(rep.get("variants", {}).items()) if r.get("base") == "rule6" and "vsRule6PerDay" in r]
    if not fam: return []
    return ["Rule 6 family (each one change to the rule 6 Card, as pre-registered before 11 Nov; v live above, v rule6 here): "
            + "; ".join(f"{v} {r['vsRule6PerDay']:+.2f} a day" + (f", p(worse) {r['pWorseVsRule6']}" if r.get("pWorseVsRule6") is not None else ", identical")
                        for v, r in fam) + "."]


def rules_section(rep, rec):
    """19 Nov 2026 (Douglas: "which rule has performed the best over the entire
    timeline"): every CARD_RULE rebuilt on the whole pool (card_replay.RULES),
    the same days for each, beside its own live record (groupings-record.json
    cardByRule, the days it ran). The replay column is the comparison; the
    live column is what the page staked."""
    rules = (rep or {}).get("rules") or []
    if not rules: return []
    by = (rec or {}).get("cardByRule") or {}
    lines = [f"## Every Card rule on the same days ({rep.get('from')} to {rep.get('to')})", "",
             "| rule | live | replayed on the whole archive: groups | won / expected | return | v live / day | p(worse) | live record: groups | won / expected | return at stakes |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    for r in rules:
        t = by.get(str(r["rule"])) or {}
        live = f"{t.get('settled', 0)}" if t else "0"
        lret = pct(t["unitsReturned"] / t["unitsStaked"] - 1) if t.get("unitsStaked") else "n/a"
        lines.append(f"| {r['rule']}: {r['what']} | {r['from']} to {r['to'] or 'now'} | {r['groups']} | {r['won']} / {r['expected']} | "
                     f"{pct(r['return'] - 1) if r['groups'] else 'n/a'} | {r['vsLivePerDay'] if r.get('vsLivePerDay') is not None else ('live' if r['variant'] == 'live' else '')} | "
                     f"{r['pWorse'] if r.get('pWorse') is not None else ''} | {live} | {t.get('won', 0)} / {t.get('expected', 0)} | {lret} |")
    lines += ["", "Rule 9 (the context veto) is not rebuilt: it depends on reads made on the day. Rules 2 and 3 changed the windows and the page, not the picks. "
              "The replay column reads every rule on the same legs; the live column is only the days each ran, so it is the smaller sample.", ""]
    return lines


def fd_side(hist, v):
    """One variant's football-data read, season by season (12 Nov 2026): the
    rule 7 variants are paired by day against live in each replayed season
    (`card_legs_history.py` `cardM7Paired`, committed by tune.yml on Mondays).
    Returns [(season, paired)] in file order, or [] when none is on file."""
    out = []
    for k, r in ((hist or {}).get("seasons") or {}).items():
        x = (r.get("cardM7Paired") or {}).get(v) if isinstance(r, dict) else None
        if x: out.append((r.get("season") or k, x, k))
    return out


def fd_beats(x):
    """A football-data season the variant beats live on, at the gate's p(worse)."""
    return (not x.get("identical")) and (x.get("perDay") or 0) > 0 and x.get("pWorse") is not None and x["pWorse"] <= GATE_P


def fd_gate_lines(rep, hist, rep_close=None):
    """12 Nov 2026: both sides of the gate in one place. CLAUDE.md's rule
    needs a variant to beat live on the pool (p(worse) <= 0.30 on 100+ legs)
    and on both football-data seasons (fit and check). Until now the review
    showed only the pool, so a pool lead the seasons had already refused
    (m7under5 on 12 Nov: pool p(worse) 0.014, football-data behind in all
    five seasons, pooled 0.99) read as a variant to watch. Rule 7 variants
    only: the rule 6 family is not paired on football-data."""
    vs = rep.get("variants") or {}
    rows = [(v, r, fd_side(hist, v)) for v, r in vs.items() if v != "live" and r.get("vsLivePerDay") is not None]
    rows = [x for x in rows if x[2]]
    if not rows:
        return ["Football-data side: no paired season read on file yet (`cardM7Paired` in card-legs-history.json, tune.yml on Mondays).", ""]
    seasons = [s for s, _, _ in rows[0][2]]
    out = ["### Both sides of the gate (the rule 7 variants)", "",
           "| variant | pool v live / day | pool p(worse) | pool legs | " + " | ".join(f"{s} v live / day, p(worse)" for s in seasons) + " | gate |",
           "|---|---|---|---|" + "---|" * len(seasons) + "---|"]
    passed = []
    for v, r, fd in rows:
        by = {k: x for _, x, k in fd}
        cells = []
        for _, x, _ in fd:
            cells.append("identical" if x.get("identical") else f"{x.get('perDay', 0):+.2f}, {x.get('pWorse')}")
        pool_ok = (r.get("pWorse") is not None and r["pWorse"] <= GATE_P and gate_legs(r) >= GATE_LEGS and (r.get("vsLivePerDay") or 0) > 0)
        fd_ok = all(fd_beats(by.get(k) or {}) for k in ("fit", "check")) and "fit" in by and "check" in by
        if all(x.get("identical") for _, x, _ in fd):
            verdict = "no football-data read (identical to live there)"
        elif pool_ok and fd_ok and rep_close is not None and not _ahead(rep_close, v):
            # 15 Dec 2026: the pool read is at the first real price; a variant
            # behind live at the last pre-start price is not a pass, the
            # reading rule 14's verdict, comp3's and pay15's rows already use
            # (`ladder` on 15 Dec: +0.34, p 0.283 first; -1.04, p 0.977 last).
            # claude/card-gate-last-price-2026-12-15.md
            verdict = f"fails: at the last pre-start price {_pool(rep_close, v).replace(f'`{v}` ', '')}"
        elif pool_ok and fd_ok:
            verdict = "**passes**"; passed.append(v)
        else:
            why = []
            if r.get("pWorse") is None and not (r.get("vsLivePerDay") or 0): why.append("identical to live on the pool")
            elif (r.get("vsLivePerDay") or 0) <= 0: why.append("behind on the pool")
            elif r.get("pWorse") is None or r["pWorse"] > GATE_P: why.append(f"pool p(worse) {r.get('pWorse')}")
            elif gate_legs(r) < GATE_LEGS: why.append(f"pool {gate_legs(r)} legs of {GATE_LEGS}")
            if not fd_ok:
                bad = [s + (" identical" if x.get("identical") else "") for s, x, k in fd if k in ("fit", "check") and not fd_beats(x)]
                why.append("football-data " + (", ".join(bad) if bad else "fit and check not both on file"))
            verdict = "fails: " + ", ".join(why)
        out.append(f"| {v} | {r['vsLivePerDay']:+.2f} | {r.get('pWorse') if r.get('pWorse') is not None else 'identical'} | {gate_legs(r)} | " + " | ".join(cells) + f" | {verdict} |")
    refused = [v for v, r, fd in rows if (r.get("vsLivePerDay") or 0) > 0 and any((not x.get("identical")) and (x.get("perDay") or 0) < 0 for _, x, _ in fd)]
    if refused:
        out.append("Ahead on the pool but behind live on football-data in at least one season, so not a candidate however the pool reads: " + ", ".join(refused) + ".")
    if passed:
        if rep_close is None:
            out.append("Gate passed at the first price: " + ", ".join(passed) + ". No last-price replay tonight, so this is not yet a pass: "
                       "a rule changes only when the variant is ahead at both the first and the last pre-start price.")
        else:
            out.append("**Full gate passed: " + ", ".join(passed) + " (ahead at both the first and the last pre-start price). The next build session changes the rule (CARD_RULE bump with these numbers, note, release).**")
    return out + [""]


def book_vs_lines(vb):
    """13 Nov 2026 (#156): each UK book against the Card's own book on the
    picks both priced, paired, and the best UK price against it. A side is
    read only on 50+ paired picks at day-resampled p <= 0.10. The Card's book
    is Douglas's account, so a book that pays more is a question for him."""
    if not vb or not vb.get("books"): return []
    base, out, ahead = vb["base"], [], []
    for b, r in sorted(vb["books"].items(), key=lambda kv: (kv[0] == "best UK price", -kv[1]["first"]["meanPct"])):
        f, se = r["first"], r.get("settled") or {}
        line = (f"- {b} v {base}, the same picks: {f['meanPct']:+.2f}% a pick at the first price (n {f['n']} over {f.get('days', '?')} days, ahead {f['aheadShare'] * 100:.0f}%, behind {f['behindShare'] * 100:.0f}%"
                + (f", p {f['p']:.3f}" if f.get("p") is not None else "") + f"; {f['read']}), about {f['group3Pct']:+.1f}% on a three-pick group")
        if se.get("n"): line += f"; settled singles {se['returnBasePct']:+.2f}% at {base} v {se['returnPct']:+.2f}% (n {se['n']})"
        if r.get("sports"): line += "; " + ", ".join(f"{k} {v}" for k, v in r["sports"].items())
        out.append(line)
        if b != "best UK price" and f["read"].endswith("pays more") and f["read"].startswith(b) and se.get("read", "").startswith(b): ahead.append((b, f))
    for b, f in ahead:
        out.append(f"- **{b} pays more than {base} on {f['n']} paired picks (about {f['group3Pct']:+.1f}% a Card 2x). `CARD_BOOK` is Douglas's book, so this is his call, not the session's.**")
    return out


def empty_card_days(since, today_, archive="groupings-archive"):
    """18 Nov 2026: the started days from `since` to yesterday on which the
    live Card published no group (the full-rule Card only, as in
    live_days_section: not the filler, the paper cards or retired kinds).
    The archive holds a day file only for days that published something."""
    import re as _re
    from datetime import date as _date, timedelta as _td
    end = _date.fromisoformat(today_) - _td(days=1)
    d, days = _date.fromisoformat(since), []
    while d <= end:
        days.append(d.isoformat()); d += _td(days=1)
    have = set()
    if os.path.isdir(archive):
        for f in os.listdir(archive):
            if _re.fullmatch(r"\d{4}-\d{2}-\d{2}\.json", f) and f[:-5] in days:
                gs = load(os.path.join(archive, f)).get("groups") or []
                if any(str(g.get("name") or "").startswith("Card ") and not g.get("wide") for g in gs):
                    have.add(f[:-5])
    return {x for x in days if x not in have}


def _gid(g):
    """publog.gid: a group's identity, its sorted event>pick pairs."""
    return "|".join(sorted(f"{l.get('event')}>{l.get('pick')}" for l in (g or {}).get("legs") or [] if isinstance(l, dict)))


def shown_not_archived(archive, span, got, now=None):
    """26 Nov 2026: staked Card groups the page showed that the day archive
    never received, read from the publication log (publog.py,
    `<archive>/published/<day>.json`). Two kinds: the groups the build logs
    show were lost before the log existed (`lost`, seeded: 13 and 25 Nov), and
    build-logged groups, not withdrawn (`gone`), whose first pick started two
    hours or more before `now` and whose legs match no archived group (the
    integrity check's `group-unarchived`). A build-logged group not yet
    started is still open, not lost. Only the full-rule Card (name "Card ",
    not `wide`), as the rest of the section. Returns ({day: [(name, picks)]},
    {day: [(name, picks, start)]}). A tally of what the page showed; nothing
    here enters the record (Rule 1). A build-logged pick is (name, start)
    where the log kept the leg's start, so `shown_results` reads that game."""
    from datetime import datetime as _dt, timedelta as _td, timezone as _tz
    t_now = _dt.fromisoformat(str(now).replace("Z", "+00:00")) if now else _dt.now(_tz.utc)
    if t_now.tzinfo is None: t_now = t_now.replace(tzinfo=_tz.utc)
    shown, still = {}, {}
    for d in span:
        doc = load(os.path.join(archive, "published", f"{d}.json"))
        if not isinstance(doc, dict): continue
        have = {_gid(g) for g in got.get(d, [])}
        try: have |= {_gid(g) for g in (load(os.path.join(archive, f"{d}.json")).get("groups") or [])}
        except AttributeError: pass
        for e in (doc.get("items") or {}).values():
            if not isinstance(e, dict) or e.get("kind") != "card" or e.get("gone"): continue
            last = e.get("last") or {}
            name = str(last.get("name") or e.get("name") or "")
            if not name.startswith("Card ") or last.get("wide"): continue
            if e.get("lost"):
                shown.setdefault(d, []).append((name, list(e.get("picks") or [])))
                continue
            if e.get("source") != "build" or _gid(last) in have: continue
            picks = [(str(l.get("pick")), l.get("when")) if l.get("when") else str(l.get("pick"))
                     for l in last.get("legs") or [] if isinstance(l, dict)]
            try: st = _dt.fromisoformat(str(e.get("start")).replace("Z", "+00:00"))
            except ValueError: continue
            if st.tzinfo is None: st = st.replace(tzinfo=_tz.utc)
            if t_now - st >= _td(hours=2):
                shown.setdefault(d, []).append((name, picks))
            elif st > t_now:
                still.setdefault(d, []).append((name, [x[0] if isinstance(x, tuple) else x for x in picks], e.get("start")))
    return shown, still


def bookies_tally(rows=None):
    """The Bookies mark's picks on the results ledger (market_gap.warned
    "warn": n, landed, model, bookies), or {} when the ledger is missing."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import market_gap
    rows = _ledger_rows() if rows is None else rows
    return market_gap.warned(rows)["warn"] if rows else {}


# 30 Nov 2026: the Card's price bands on the results ledger, a decisions-table
# row. HQ's planner has flagged "Card legs priced 1.3-1.6 land below their
# chance" on every build since 19 Nov, from the Card's own ~70 legs against
# the bookmakers' chance. claude/card-mid-price-band-2026-11-19.md read the
# band on the ledger by hand and set the revisit line: z -2 or under on 150+
# legs. This reads it nightly on every settled leg the live rule admits
# (sport on the Card, football from the core leagues and clear of Celtic's
# Law, the model at CARD_FAIR_MIN and the sport's floor, the model at or
# above the bookmakers' fair chance at the first real price, taken as
# 1 / price / 1.05 as tools/market_gap.py does), landed against the model.
# A tally, never a fit (Rule 1); a variant is pre-registered only when the
# line is crossed. claude/card-price-band-row-2026-11-30.md
PRICE_BANDS = ((1.15, 1.30), (1.30, 1.60), (1.60, 1.90))
PRICE_BAND_WATCH = (1.30, 1.60)
PRICE_BAND_FROM = "2026-10-29"     # the window the planner and the 19 Nov note read
PRICE_BAND_AT, PRICE_BAND_Z = 150, -2.0
LEDGER_MARGIN = 1.05               # tools/market_gap.py LEDGER_MARGIN


def card_rule_leg(r, G=None):
    """Whether a settled ledger row is a leg the live Card rule could take
    (the conditions the ledger can see: the opposition price, the tested rate
    and the Daily List's exclusions beyond Celtic's Law are not on a row)."""
    if G is None:
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        import groupings as G
    o = (r.get("first") or {}).get("o")
    conf = r.get("conf") or 0
    if not o or o <= 1 or r.get("result") not in ("won", "lost"): return False
    if not (G.CARD_ODDS[0] <= o <= G.CARD_ODDS[1]): return False
    sp = r.get("sport")
    if sp in G.CARD_SPORTS_OFF: return False
    if sp == "football":
        lg = G.core_league if G.CARD_CORE_ONLY else G.card_league
        if not lg(r.get("comp")) or r.get("celtic"): return False
    if conf < max(G.CARD_FAIR_MIN, G.CARD_SPORT_MIN.get(sp, 0)): return False
    edge = G.CARD_MODEL_EDGE
    return edge is None or conf >= (1 / o) / LEDGER_MARGIN + edge


def price_band_tally(rows=None, since=PRICE_BAND_FROM, G=None):
    """{"1.30-1.60": {n, landed, model, z, ret}, ...} over the Card-rule legs
    on the results ledger from `since`, ret the flat return a unit at the
    first price; {} when the ledger is missing."""
    rows = _ledger_rows() if rows is None else rows
    if not rows: return {}
    acc = {f"{lo:.2f}-{hi:.2f}": [0, 0, 0.0, 0.0, 0.0] for lo, hi in PRICE_BANDS}
    for r in rows:
        if (r.get("date") or "") < since or not card_rule_leg(r, G): continue
        o = r["first"]["o"]
        for lo, hi in PRICE_BANDS:
            if lo <= o < hi or (hi == PRICE_BANDS[-1][1] and o == hi):
                t = acc[f"{lo:.2f}-{hi:.2f}"]
                won = r["result"] == "won"
                t[0] += 1; t[1] += won; t[2] += r["conf"]; t[3] += r["conf"] * (1 - r["conf"]); t[4] += (o - 1) if won else -1
                break
    return {k: {"n": n, "landed": w, "model": round(m, 2), "z": round((w - m) / v ** 0.5, 2) if v > 0 else None,
                "ret": round(ret / n, 4) if n else None} for k, (n, w, m, v, ret) in acc.items()}


# 8 Dec 2026: the builder's choice, a decisions-table row. Rule 14's own
# groups stood at 2 of 17 won v 7.07 expected on the 7 Dec review. On the
# results ledger the Card-rule legs the Card put in a group (29 Oct to 7 Dec)
# landed 33 of 56 v the model's 41.9 (z -2.78) and under the bookmakers' fair
# chance too, while the 168 the same rule admitted and the Card left out
# landed 118 v 116.9. No confidence band, price or model lead separates the
# two; within each day a random draw of as many admitted legs does as badly
# about one time in eight (p 0.12; 0.10 from 19 Nov). Read after the fact, so
# the line is drawn forward from BUILDER_FROM: the chosen legs against a
# same-day random draw from the rule's own admitted legs. A tally, never a
# fit (Rule 1). claude/card-builder-choice-2026-12-08.md
BUILDER_FROM = "2026-12-08"
BUILDER_AT, BUILDER_P = 100, 0.10
BUILDER_PERMS = 2000


def card_chosen_keys(rec):
    """(event, pick) of every leg of a full-rule Card group in the record
    (not the wider rule, not late), any CARD_RULE."""
    out = set()
    for d in (rec or {}).get("days") or []:
        for g in d.get("groups") or []:
            if not str(g.get("name", "")).startswith("Card") or g.get("wide") or g.get("late"): continue
            for l in g.get("legs") or []:
                out.add((l.get("event"), l.get("pick")))
    return out


def _ledger_key(r):
    """A ledger row as the record's (event, pick)."""
    pick = r.get("pick")
    if pick in ("h", "a"): pick = r.get("home") if pick == "h" else r.get("away")
    return (f"{r.get('home')} v {r.get('away')}", pick)


def builder_tally(rows=None, rec=None, since=PRICE_BAND_FROM, perms=BUILDER_PERMS, seed=1, G=None):
    """The Card's chosen legs against the other legs the live rule admitted
    on the same days, on the results ledger from `since`: {"chosen": {n,
    landed, model, z, ret}, "other": {...}, "days": days with a chosen leg,
    "p": the share of same-day random draws (as many admitted legs a day as
    the Card chose) landing as far or further under the model}; {} when the
    ledger or the record is missing or nothing was chosen."""
    import random
    rows = _ledger_rows() if rows is None else rows
    rec = load("groupings-record.json") if rec is None else rec
    chosen = card_chosen_keys(rec)
    if not rows or not chosen: return {}
    adm = [r for r in rows if (r.get("date") or "") >= since and card_rule_leg(r, G)]
    inn = [r for r in adm if _ledger_key(r) in chosen]
    if not inn: return {}
    out = [r for r in adm if _ledger_key(r) not in chosen]

    def t(rs):
        n = len(rs); w = sum(r["result"] == "won" for r in rs)
        m = sum(r["conf"] for r in rs); v = sum(r["conf"] * (1 - r["conf"]) for r in rs)
        ret = sum((r["first"]["o"] - 1) if r["result"] == "won" else -1 for r in rs)
        # 18 Dec 2026: the first price's implied chance beside the model's, so a
        # shortfall on both reads as the choosing, on the model alone as the model
        # (claude/card-builder-price-2026-12-18.md)
        q = [1 / r["first"]["o"] for r in rs]; pv = sum(x * (1 - x) for x in q if x < 1)
        return {"n": n, "landed": w, "model": round(m, 2), "z": round((w - m) / v ** 0.5, 2) if v > 0 else None,
                "ret": round(ret / n, 4) if n else None,
                "price": round(sum(q), 2), "zPrice": round((w - sum(q)) / pv ** 0.5, 2) if pv > 0 else None}
    byday = {}
    for r in adm: byday.setdefault(r["date"], []).append(r)
    resid = lambda r: (r["result"] == "won") - r["conf"]
    obs = sum(resid(r) for r in inn)
    k = {d: sum(_ledger_key(r) in chosen for r in rs) for d, rs in byday.items()}
    rng, worse = random.Random(seed), 0
    for _ in range(perms):
        s = sum(resid(r) for d, rs in byday.items() if k[d] for r in rng.sample(rs, k[d]))
        worse += s <= obs + 1e-9
    return {"chosen": t(inn), "other": t(out), "days": sum(1 for v in k.values() if v),
            "p": round(worse / perms, 3), "since": since}


def builder_read(rows=None, rec=None):
    """The builder row's two reads: `forward` from BUILDER_FROM (the line)
    and `window` from PRICE_BAND_FROM (the read that drew it)."""
    rows = _ledger_rows() if rows is None else rows
    rec = load("groupings-record.json") if rec is None else rec
    return {"forward": builder_tally(rows, rec, since=BUILDER_FROM),
            "window": builder_tally(rows, rec, since=PRICE_BAND_FROM)}


def _ledger_rows(path="results-ledger.json.gz"):
    """The results ledger's rows (ledger.py), or [] when it is not on disk."""
    import gzip
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from market_gap import own_row      # 30 Dec 2026: a re-rated football row read at the model's own number
        with gzip.open(path, "rt") as f: return [own_row(r) for r in json.load(f).get("rows") or []]
    except Exception:
        return []


def _instant(s):
    """An ISO time as an aware UTC datetime, or None ("2026-11-28T00:30Z" and
    "2026-11-28T00:30:00Z" are the same instant)."""
    from datetime import datetime as _dt, timezone as _tz
    try: t = _dt.fromisoformat(str(s).replace("Z", "+00:00"))
    except ValueError: return None
    return t if t.tzinfo else t.replace(tzinfo=_tz.utc)


def _uk_date(t):
    """An aware instant's UK calendar date (Europe/London, BST in summer)."""
    try:
        from zoneinfo import ZoneInfo
        return t.astimezone(ZoneInfo("Europe/London")).date().isoformat()
    except Exception:
        return t.date().isoformat()


def withdrawn_card_groups(archive, span, now=None):
    """28 Nov 2026: staked Card groups the page published and then took off
    before their first pick started (the publication log's `gone`), and whose
    picks no archived group of the day holds. The rule re-checks a published
    group on every build and withdraws it when a pick fails (the value demand
    re-read at each build's price), so a reader who backed the group at a
    briefing still holds a bet the record never sees: 27 Nov's Al Qadsiah,
    Philadelphia 76ers and Detroit Pistons, published at 20:11 UTC the night
    before, withdrawn at 07:10 when Al Qadsiah's fair chance passed the
    model's by a fraction of a point, won all three. Why, from the page's own
    read (card-short.json): the picks that were no longer clear of the rule at
    the build that withdrew it. Returns [{day, name, picks, first, gone,
    builds, price, stake, p, why}], picks as (name, when) where the log kept a
    start. A tally of what the page showed; nothing enters the record (Rule 1).
    claude/card-withdrawn-groups-2026-11-28.md"""
    t_now = _instant(now) if now else None
    short = load(os.path.join(archive, "card-short.json"))
    short = short if isinstance(short, dict) else {}
    out = []
    for d in span:
        doc = load(os.path.join(archive, "published", f"{d}.json"))
        if not isinstance(doc, dict): continue
        try: have = {_gid(g) for g in (load(os.path.join(archive, f"{d}.json")).get("groups") or [])}
        except AttributeError: have = set()
        for e in (doc.get("items") or {}).values():
            if not isinstance(e, dict) or e.get("kind") != "card" or e.get("source") != "build" or not e.get("gone"): continue
            last = e.get("last") or {}
            name = str(last.get("name") or "")
            if not name.startswith("Card ") or last.get("wide") or _gid(last) in have: continue
            gone, st = _instant(e.get("gone")), _instant(e.get("start"))
            if gone is None or st is None or gone >= st: continue      # off after its start: underway, not withdrawn
            if t_now is not None and gone > t_now: continue
            legs = [l for l in last.get("legs") or [] if isinstance(l, dict)]
            seen = _instant(e.get("lastSeen"))
            reads = [x for x in short.get(d) or [] if isinstance(x, dict) and _instant(x.get("at"))
                     and (seen is None or _instant(x.get("at")) > seen) and _instant(x.get("at")) <= gone]
            why, miss = None, [m for m in e.get("goneMiss") or [] if isinstance(m, dict)]
            if miss:
                why = "; ".join(_miss_text(m) for m in miss)
            elif reads:
                r = reads[-1]
                clear = {c[0] for c in r.get("clear") or [] if isinstance(c, (list, tuple)) and c}
                off = [str(l.get("pick")) for l in legs if l.get("pick") not in clear]
                why = (", ".join(off) + " no longer clear of the rule") if off else \
                    ("every pick still clear; regrouped" if r.get("why") == "built" else f"every pick still clear ({r.get('why')})")
            out.append({"day": d, "name": name, "first": e.get("firstSeen"), "gone": e.get("gone"), "builds": e.get("builds"),
                        "picks": [(str(l.get("pick")), l.get("when")) if l.get("when") else str(l.get("pick")) for l in legs],
                        "price": last.get("bookOdds") or last.get("odds"), "book": last.get("book"),
                        "stake": last.get("stake") or 1, "p": last.get("p"), "why": why,
                        "band": hold_band(miss)})
    return out


def _miss_text(m):
    """One failing leg in words, with the margin where the build kept it."""
    pk = m.get("pick")
    if m.get("cond") == "value" and m.get("gap") is not None:
        # 18 Dec 2026: a miss of a few hundredths had read "by 0.0 point(s)
        # (model 65.5% v the bookmakers' 65.5%)"; two decimals when one
        # shows nothing (claude/value-miss-wording-2026-12-18.md).
        gap, d = abs(m["gap"]), (1 if round(abs(m["gap"]), 1) > 0 else 2)
        if m.get("model") is not None and m.get("fair") is not None and f"{m['model'] * 100:.1f}" == f"{m['fair'] * 100:.1f}":
            d = 2
        by = "under 0.01" if round(gap, 2) == 0 else f"{gap:.{d}f}"
        out = f"{pk} missed the value demand by {by} point(s)"
        if m.get("model") is not None and m.get("fair") is not None:
            out += f" (model {m['model'] * 100:.{d}f}% v the bookmakers' {m['fair'] * 100:.{d}f}%)"
        return out
    if m.get("cond") == "board": return f"{pk} no longer on the board"
    if m.get("cond") in ("price", "chance", "rule"):
        return {"price": "the combined price left its band", "chance": "the combined chance fell under its floor",
                "rule": "the Card rule changed"}[m["cond"]]
    return str(m.get("fault") or f"{pk} failed the rule")


def hold_band(miss):
    """8 Dec 2026: "sub1" when every failure is the value demand missed by
    under HOLD1_POINTS points (what `hold1` would have held), "other" when
    anything else failed, None when the build kept no margin (before
    MARGIN_FROM)."""
    miss = [m for m in miss or [] if isinstance(m, dict)]
    if not miss: return None
    ok = all(m.get("cond") == "value" and m.get("gap") is not None and m["gap"] > -HOLD1_POINTS for m in miss)
    return "sub1" if ok else "other"


def _withdrawn_settled(w, rows):
    """Each withdrawn group with its picks' results and verdict, and the
    totals: (items [(g, res, v)], tally, staked, returned, expected)."""
    items, tally, staked, back, exp = [], Counter(), 0.0, 0.0, 0.0
    for g in w:
        res = shown_results(g["day"], g["picks"], rows)
        v = group_verdict(res)
        tally[v or "open"] += 1
        if v in ("won", "lost"):
            staked += g["stake"]; exp += g["p"] or 0
            if v == "won" and g["price"]: back += g["stake"] * g["price"]
        items.append((g, res, v))
    return items, tally, staked, back, exp


def withdrawn_tally(archive="groupings-archive", today_=None, now=None, ledger=None):
    """28 Nov 2026: every withdrawn Card group since the publication log began
    recording withdrawals (WITHDRAWN_FROM) to today, in the record's tally
    shape (groups, settled, won, expected, unitsStaked, unitsReturned) for the
    decisions table's hold-band row. A tally of what the page showed (Rule 1)."""
    from datetime import date as _date, timedelta as _td
    a, b = _date.fromisoformat(WITHDRAWN_FROM), _date.fromisoformat(today_ or today)
    span = [(a + _td(days=i)).isoformat() for i in range((b - a).days + 1)]
    w = withdrawn_card_groups(archive, span, now)
    rows = (_ledger_rows() if ledger is None else ledger) if w else []
    _, tally, staked, back, exp = _withdrawn_settled(w, rows)
    sub = [g for g in w if g.get("band") == "sub1"]
    _, t1, s1, b1, e1 = _withdrawn_settled(sub, rows)
    return {"groups": len(w), "settled": tally["won"] + tally["lost"], "won": tally["won"], "expected": round(exp, 4),
            "unitsStaked": staked, "unitsReturned": back,
            "margined": sum(1 for g in w if g.get("band")),
            "sub1": {"groups": len(sub), "settled": t1["won"] + t1["lost"], "won": t1["won"], "expected": round(e1, 4),
                     "unitsStaked": s1, "unitsReturned": b1}}


def _card_groups(groups):
    return [g for g in groups or [] if isinstance(g, dict) and str(g.get("name") or "").startswith("Card ") and not g.get("wide")]


def held_published(doc, cap=HOLDPUB_MAX):
    """18 Dec 2026: the Card groups a day's publication log shows, held as
    first published: page-built Card groups in the order first seen, each at
    its first snapshot, a group sharing a pick with one already held left out
    (the page never builds two groups on one pick), up to `cap`."""
    items = [e for e in ((doc or {}).get("items") or {}).values()
             if isinstance(e, dict) and e.get("kind") == "card" and e.get("source") == "build"]
    items.sort(key=lambda e: str(e.get("firstSeen") or ""))
    out, used = [], set()
    for e in items:
        f = e.get("first") or {}
        if not _card_groups([f]): continue
        picks = {str(l.get("pick")) for l in f.get("legs") or [] if isinstance(l, dict)}
        if not picks or picks & used or len(out) >= cap: continue
        out.append(f); used |= picks
    return out


def _group_units(day, g, rows):
    """(verdict, stake, returned, p) for one group, its picks settled on the ledger."""
    picks = [(str(l.get("pick")), l.get("when")) if l.get("when") else str(l.get("pick"))
             for l in g.get("legs") or [] if isinstance(l, dict)]
    v = group_verdict(shown_results(day, picks, rows))
    st, price = g.get("stake") or 1, g.get("bookOdds") or g.get("odds") or 0
    return v, st, (st * price if v == "won" else 0.0), g.get("p") or 0


def held_published_tally(archive="groupings-archive", today_=None, now=None, ledger=None, n=4000, seed=7):
    """18 Dec 2026: `holdpub` against the record, day by day from
    WITHDRAWN_FROM to the day before `today_`: each side's tally (groups,
    settled, won, expected, unitsStaked, unitsReturned), the days, the units a
    day held minus the record on days both settled, and p(worse), the share of
    day-resampled means at or under 0. A tally of what the page showed; nothing
    is fitted on the record (Rule 1)."""
    import random as _random
    a = date.fromisoformat(WITHDRAWN_FROM)
    b = date.fromisoformat(today_ or today) - timedelta(days=1)
    rows = ledger
    sides = {k: {"groups": 0, "settled": 0, "won": 0, "expected": 0.0, "unitsStaked": 0.0, "unitsReturned": 0.0}
             for k in ("held", "record")}
    diffs = []
    for i in range((b - a).days + 1):
        d = (a + timedelta(days=i)).isoformat()
        doc = load(os.path.join(archive, "published", f"{d}.json"))
        if not isinstance(doc, dict) or not doc.get("items"): continue
        arch = load(os.path.join(archive, f"{d}.json"))
        day = {"held": held_published(doc), "record": _card_groups((arch if isinstance(arch, dict) else {}).get("groups"))}
        if not day["held"] and not day["record"]: continue
        if rows is None: rows = _ledger_rows()
        net, open_ = {}, False
        for k, gs in day.items():
            t, net[k] = sides[k], 0.0
            for g in gs:
                v, st, back, p = _group_units(d, g, rows)
                t["groups"] += 1
                if v not in ("won", "lost"):
                    open_ = True; continue
                t["settled"] += 1; t["won"] += v == "won"; t["expected"] += p
                t["unitsStaked"] += st; t["unitsReturned"] += back
                net[k] += back - st
        if not open_:
            diffs.append(net["held"] - net["record"])
    for t in sides.values():
        t["expected"] = round(t["expected"], 4)
    out = dict(sides, days=len(diffs), perDay=None, pWorse=None)
    if diffs:
        out["perDay"] = round(sum(diffs) / len(diffs), 3)
        if any(diffs):
            rnd = _random.Random(seed)
            bs = [sum(rnd.choice(diffs) for _ in diffs) / len(diffs) for _ in range(n)]
            out["pWorse"] = round(sum(x <= 0 for x in bs) / n, 3)
    return out


# 16 Dec 2026: the withdrawn-group line had grown to 4,768 characters (16
# groups over 14 days, each with its shown and withdrawn times and why) and,
# with it, the review past GitHub's issue limit (claude/review-body-limit-2026-12-16.md).
# Groups of the last WITHDRAWN_FULL_DAYS days of the span are named in full;
# earlier ones by their picks' results alone. Every group is still counted.
WITHDRAWN_FULL_DAYS = 3


def withdrawn_lines(span, archive="groupings-archive", now=None, ledger=None, full_days=None):
    """The review's line for withdrawn_card_groups, each group with its picks'
    results on the ledger and the return at the last price the page showed;
    groups older than the span's last `full_days` days in short (16 Dec 2026)."""
    w = withdrawn_card_groups(archive, span, now)
    if not w: return []
    rows = _ledger_rows() if ledger is None else ledger
    items, tally, staked, back, exp = _withdrawn_settled(w, rows)
    full_days = WITHDRAWN_FULL_DAYS if full_days is None else full_days
    recent = set(span[-full_days:]) if full_days > 0 else set()
    named, short = [], []
    for g, res, v in items:
        hm = lambda s: str(s or "")[5:16].replace("T", " ")
        if g["day"] not in recent:
            short.append(f"{g['day'][5:]} ({', '.join(f'{n} {r or 'pending'}' for n, r in res)}): {v or 'not settled'}")
            continue
        named.append(f"{g['day']} {g['name']} ({', '.join(f'{n} {r or 'pending'}' for n, r in res)})"
                     + (f" at {g['price']:.2f}" if g["price"] else "")
                     + (f", shown {hm(g['first'])}" if g["first"] else ", shown") + f" to its withdrawal {hm(g['gone'])} UTC"
                     + (f" over {g['builds']} build(s)" if g["builds"] else "")
                     + (f": {g['why']}" if g["why"] else "") + f": {v or 'not settled'}")
    if short:
        named.append(f"earlier, in short: {'; '.join(short)}")
    line = (f"Withdrawn after publication: {len(w)} Card group(s) the page published and took off before the first pick "
            f"started, its picks in no archived group (the publication log's `gone`): {'; '.join(named)}. A reader who backed "
            "one when it was shown still holds it; none is in the record or the counts above (Rule 1). On the results ledger: "
            f"{tally['won']} won, {tally['lost']} lost, {tally['open']} not settled")
    if staked:
        line += f"; settled {tally['won']} won v {exp:.2f} expected, {pct(back / staked - 1)} at the page's stakes and last shown price"
    return [line + "."]


def shown_results(day, picks, rows):
    """26 Nov 2026: each pick of a Card group the archive never received,
    looked up on the results ledger: the row with that pick whose start falls
    in the Card's day (07:00 UK on `day` to 07:00 UK the next morning, read as
    06:00 to 08:00 UTC to allow for summer time), or at the leg's own start
    when the publication log kept one (`picks` items are names or (name,
    when)). Returns [(pick, "won" | "lost" | "void" | None)], None for no
    result yet or no row. A tally of what the page showed; nothing here
    enters the record (Rule 1)."""
    from datetime import date as _date, timedelta as _td
    lo, hi = f"{day}T06:00:00Z", f"{(_date.fromisoformat(day) + _td(days=1)).isoformat()}T08:00:00Z"
    out = []
    for item in picks:
        name, when = (item if isinstance(item, (tuple, list)) else (item, None))
        # 28 Nov 2026: compared as instants, as the publication log keeps some
        # legs' starts without seconds ("00:30Z") where the ledger writes "00:30:00Z"
        at = _instant(when) if when else None
        cand = [r for r in rows if r.get("pick") == name and r.get("result") != "duplicate"
                and ((at is not None and _instant(r.get("start")) == at) if when else lo <= str(r.get("start") or "") < hi)]
        if not cand and at is not None:
            # 15 Dec 2026: a football leg timed from API-Football (`whenSrc`)
            # whose ledger row is openfootball's untimed one (start T00:00Z,
            # `timed` False) never met it: Porto and Stuttgart read "pending"
            # for good. An untimed row of the pick on the leg's UTC or UK date
            # is the same game; a timed row at another start never is.
            days = {at.date().isoformat(), _uk_date(at)}
            cand = [r for r in rows if r.get("pick") == name and r.get("result") != "duplicate"
                    and r.get("timed") is False and str(r.get("date") or str(r.get("start") or "")[:10]) in days]
        cand.sort(key=lambda r: str(r.get("start") or ""))
        res = cand[0].get("result") if cand else None
        out.append((name, res if res in ("won", "lost", "void") else None))
    return out


def group_verdict(res):
    """A group's result from its picks' (shown_results): lost once any pick
    lost, won when every pick that played won (voids drop out), else None."""
    if any(r == "lost" for _, r in res): return "lost"
    if res and all(r in ("won", "void") for _, r in res) and any(r == "won" for _, r in res): return "won"
    return None


CARD_OFF_NOTE = ("**The Card was stopped on {day} by Douglas** (`groupings.CARD_ON` False): an empty day is expected. The Card rows and "
                 "replays below are for information only. No session changes a Card constant, pre-registers a variant or turns the "
                 "Card back on; that is his decision (`claude/card-stopped-2026-12-24.md`).")


def live_days_section(archive="groupings-archive", today_=None, days=14, record=None, now=None, ledger=None):
    """13 Nov 2026: the live Card's own output, day by day. The Card has built
    nothing since 10 Nov (rule 6's last group; rules 7 to 11 went live on
    11 Nov), and nothing in the review said so: the replay tables read rules
    against each other, not what the page published. Counts the groups in each
    day archive (the archive holds days that published a group) over the last
    `days` finished days and the run of empty days to yesterday. A tally of the
    record, nothing fitted (Rule 1)."""
    import re as _re
    from datetime import date as _date, timedelta as _td
    end = _date.fromisoformat(today_ or today) - _td(days=1)
    span = [(end - _td(days=i)).isoformat() for i in range(days - 1, -1, -1)]
    got, last = {}, None
    files = sorted(f for f in os.listdir(archive) if _re.fullmatch(r"\d{4}-\d{2}-\d{2}\.json", f)) if os.path.isdir(archive) else []
    for f in files:
        d = f[:-5]
        if d > end.isoformat(): continue
        # the full-rule Card only: not the wider-rule filler (`wide`), the paper Model card or retired kinds
        gs = [g for g in (load(os.path.join(archive, f)).get("groups") or [])
              if str(g.get("name") or "").startswith("Card ") and not g.get("wide")]
        if gs:
            last = d
            if d in got or d >= span[0]: got[d] = gs
    shown, still = shown_not_archived(archive, span, got, now)
    run = 0
    for d in reversed(span):
        if d in got or d in shown or d in still: break
        run += 1
    built = sum(1 for d in span if d in got)
    lines = [f"## The live Card, {span[0]} to {span[-1]}", "",
             f"Days with a group: {built} of {len(span)}; groups {sum(len(got.get(d, [])) for d in span)}; "
             f"last group published for {last or 'no day on file'}."]
    rules = sorted({g['rule'] for d in span for g in got.get(d, [])})
    if rules: lines[-1] += " Rules: " + ", ".join(str(r) for r in rules) + "."
    # 15 Nov 2026: two-day groups (CARD_SPAN, 12 Nov) named, and the record of
    # the model's-picks Card (CARD_RULE 7 on, 11 Nov) on its own, so the review
    # says whether the Card as it is now built is landing, not the mix of rules
    two = sum(1 for d in span for g in got.get(d, []) if g.get("span"))
    if two: lines[-1] += f" Two-day groups (`CARD_SPAN`): {two}."
    rec = load("groupings-record.json") if record is None else record
    by = {int(k): v for k, v in (rec.get("cardByRule") or {}).items() if str(k).isdigit() and int(k) >= 7}
    if by:
        n = sum(v.get("groups", 0) for v in by.values()); done = sum(v.get("settled", 0) for v in by.values())
        won = sum(v.get("won", 0) for v in by.values()); exp = sum(v.get("expected", 0) for v in by.values())
        us = sum(v.get("unitsStaked", 0) for v in by.values()); ur = sum(v.get("unitsReturned", 0) for v in by.values())
        line = (f"The model's-picks Card (rules {', '.join(str(r) for r in sorted(by))}, from 11 Nov): {n} group(s), "
                f"{done} settled, {won} won v {exp:.2f} expected")
        line += f", {pct(ur / us - 1)} at the page's stakes." if us else "; none settled yet."
        lines.append(line)
    if shown:
        # 26 Nov 2026: each named group with its picks' results from the
        # results ledger, so the review says how the lost groups went
        rows = _ledger_rows() if ledger is None else ledger
        tally, named = Counter(), []
        for d in sorted(shown):
            for nm, p in shown[d]:
                if not p:
                    named.append(f"{d} {nm} (picks not kept)"); tally["unknown"] += 1; continue
                res = shown_results(d, p, rows)
                v = group_verdict(res)
                tally[v or "open"] += 1
                named.append(f"{d} {nm} ({', '.join(f'{n} {r or 'pending'}' for n, r in res)}): "
                             + (v or "not settled"))
        lines.append(f"The page also showed {sum(len(v) for v in shown.values())} Card group(s) that never reached the archive "
                     f"(the publication log, `groupings-archive/published/`): {'; '.join(named)}. They are not in the record or the "
                     "counts above (Rule 1: the archive is written by the build); their days are not counted as empty. "
                     f"On the results ledger: {tally['won']} won, {tally['lost']} lost, {tally['open'] + tally['unknown']} not settled.")
    lines += withdrawn_lines(span, archive, now, ledger)
    for d in sorted(still):
        lines.append(f"Still open from {d}: " + "; ".join(f"{nm} ({', '.join(p)}), first start {st}" for nm, p, st in still[d]) + ".")
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    import groupings as _G
    if not _G.CARD_ON:
        lines.append(CARD_OFF_NOTE.format(day=_G.CARD_STOPPED))
    elif run >= 3:
        lines.append(f"**{run} days running with no Card group (to {span[-1]}).** Empty days stay empty by Douglas's decision "
                     "(11 Nov, `CARD_FILLER` False); the funnel below names the condition that costs them, and every volume "
                     "relief replayed so far (m7under5, m7legs2, pay25, with3x) failed the gate.")
    return lines + [""]


def review_body():
    """The review's markdown, built from the files on disk (16 Nov 2026:
    split from main so a later run can refresh the day's issue)."""
    integ, rep, pt, st = load("integrity.json"), load("card-replay.json"), load("price-timing.json"), load("staking.json")
    rep_close = load("card-replay-closing.json")   # 24 Nov 2026: the same replay at last pre-start prices
    lines = [f"# Card review {today}", ""]
    f = integ.get("findings", [])
    lines += [f"## Integrity: {len(f)} finding(s)"] + [f"- `{x['check']}` " + " ".join(f"{k}={v}" for k, v in x.items() if k != "check") for x in f[:20]] + [""]
    lines += live_days_section()
    lines += decisions_section(load("groupings-record.json"), rep, load("card-legs-history.json"), rep_close=rep_close,
                               withdrawn=withdrawn_tally(now=datetime.now(timezone.utc).isoformat()),
                               bookies=bookies_tally(), leads=lead_time_tally(),
                               bands=price_band_tally(), sides=load("sports-record.json").get("bySide"),
                               builder=builder_read(),
                               heldpub=held_published_tally(now=datetime.now(timezone.utc).isoformat()))
    if rep.get("variants"):
        lines += [f"## The Card on the archive, {rep['from']} to {rep['to']} ({rep['days']} days)", "",
                  "| variant | groups | won | expected | legs | return | empty days | v live / day | p(worse) | differs: days / legs |", "|---|---|---|---|---|---|---|---|---|---|"]
        for v, r in rep["variants"].items():
            lines.append(f"| {v} | {r['groups']} | {r['won']} | {r['expected']} | {r.get('legs', '')} | {pct((r['return'] or 1) - 1) if r['return'] else 'n/a'} | {r['emptyDays']} | {r.get('vsLivePerDay', '')} | {r.get('pWorse', '')} | {differs(r)} |")
        lines += ["`differs`: the days a variant's groups are not live's and its legs on them (25 Nov 2026). A p(worse) on few differing days is thin, however low.", ""]
        src = rep.get("source") or {}
        if src.get("pool"):
            # 9 Nov 2026: the legs come from the archived pool from poolFrom
            legs = ", ".join(f"{k} {v}" for k, v in sorted((src.get("poolLegs") or {}).items(), key=lambda x: -x[1])) or "none"
            lo = src.get("poolLeftOut") or {}
            # 16 Nov 2026: legs kept with an opposition price from the football
            # archive are counted apart from the legs left out
            out = ", ".join(f"{k} {v}" for k, v in sorted(lo.items()) if "(kept)" not in k) or "none"
            kept = "".join(f"; {k.replace(' (kept)', '')}: {v} legs" for k, v in sorted(lo.items()) if "(kept)" in k)
            lines.append(f"Source: the archived pool from {src['poolFrom']} (settled priced legs: {legs}; left out: {out}{kept})"
                         f"{', closing prices' if src.get('closing') else ''}; football-data archive rows before that. "
                         "A leg archived before any bookmaker priced it counts only once its first real price is on file (`priced`, 9 Nov 2026).")
        lines += coverage_lines(rep, load("groupings-record.json"))
        lines += fidelity_lines(load("groupings-record.json"), rep, rep_close)
        lines += fidelity_why(load("groupings-record.json"), rep, rep_close)
        lines += rule6_lines(rep)
        lines.append("")
        lines += clean_window_section(*clean_window_reports())   # 28 Nov 2026: the agenda's re-read from 10 Nov
        lines += held_section(held_reports())   # 9 Dec 2026 (evening): the gated variants as the page holds the Card
        lines += rules_section(rep, load("groupings-record.json"))
        lines.append("")
        lines += fill_lines(rep)
        cands = candidates(rep)
        if cands:
            lines += ["**Candidates beating live on the archive (p(worse) <= 0.30 on 100+ legs):** " + ", ".join(v for v, _ in cands) + ". A rule change still needs the football-data replay to agree on both seasons (tune.yml, Mondays), then CARD_RULE bumped with the numbers.", ""]
        # 12 Nov 2026: a variant that built nothing is "ahead" only because live
        # lost on those days (short, notennis, tennis80 read +0.44 a day on 0
        # legs); it is named apart, not listed as one to watch
        near = [v for v, r in rep["variants"].items() if v != "live" and r.get("pWorse") is not None and r["pWorse"] <= 0.30
                and (r.get("vsLivePerDay") or 0) > 0 and (v, r) not in cands and gate_legs(r) > 0 and not stake_only(v)]
        empty = [v for v, r in rep["variants"].items() if v != "live" and (r.get("vsLivePerDay") or 0) > 0 and not gate_legs(r)]
        if near:
            lines += ["Ahead of live but under the 100-leg gate (watch, do not act): " + ", ".join(f"{v} ({gate_legs(rep['variants'][v])} legs" + (f", differs on {rep['variants'][v]['daysDiffer']} day(s), {rep['variants'][v]['legsDiffer']} legs" if rep['variants'][v].get('daysDiffer') is not None else "") + ")" for v in near) + ".", ""]
        if empty:
            lines += ["Built nothing on these days, so ahead of live only by live's losses (not a read): " + ", ".join(empty) + ".", ""]
        lines += stake_only_line(rep["variants"])
        split = lead_split_line(rep["variants"], [v for v, _ in cands] + near)
        if split: lines += split + [""]
        lines += fd_gate_lines(rep, load("card-legs-history.json"), rep_close=rep_close if (rep_close or {}).get("variants") else None)
    if pt.get("timing"):
        t = pt["timing"]
        lines += [f"## Price timing ({pt['legs']} Card-rule legs)", f"- first price to last pre-start price: drifted {t['drifted']}, shortened {t['shortened']}, unchanged {t['unchanged']}; mean move {t['meanMovePct']:+.2f}% ({t['read']})"]
        if t.get("pNoDrift") is not None: lines[-1] += f", day-resampled p(no drift) {t['pNoDrift']:.3f}"
        se = pt.get("settled") or {}
        if se.get("n"):
            # 10 Nov 2026 (#156): the move only pays on legs that won, so the return itself, first v last price, paired
            lines.append(f"- singles on {se['n']} settled legs ({se['won']} won): {se['returnFirstPct']:+.2f}% at the first price, {se['returnLastPct']:+.2f}% at the last pre-start price, "
                         f"late {se['lateGainPct']:+.2f} points" + (f", p(late no better) {se['pLateNoBetter']:.3f}" if se.get("pLateNoBetter") is not None else "") + f" ({se['read']})")
        if pt.get("notStarted"): lines.append(f"- not started yet, left out until their last price is in: {pt['notStarted']} leg(s)")
        for b, r in sorted(pt.get("books", {}).items(), key=lambda kv: -kv[1]["vsAvgPct"]):
            lines.append(f"- {b}: {r['vsAvgPct']:+.2f}% v the average price, best price {r['bestShare'] * 100:.0f}% of the time (n {r['n']})")
        lines += book_vs_lines(pt.get("vsBook"))
        for sp, r in (pt.get("bySport") or {}).items():
            # 9 Nov 2026 (#156): each sport apart; a book ranked on football says nothing about tennis or the NBA
            t = r["timing"]; best = max(r["books"].items(), key=lambda kv: kv[1]["vsAvgPct"]) if r.get("books") else None
            lines.append(f"- {sp}: {t['n']} legs, mean move {t['meanMovePct']:+.2f}% ({t['read']})" + (f"; best book {best[0]} {best[1]['vsAvgPct']:+.2f}% (n {best[1]['n']})" if best else "; no book priced 10+ legs"))
        # 9 Nov 2026 (#156): the move by how far ahead the first price was taken, for the push time
        if pt.get("leads"):
            lines.append("- by first price's lead on the start: " + "; ".join(f"{k} {v['meanMovePct']:+.2f}% (n {v['n']})" for k, v in pt["leads"].items()))
        ll = pt.get("lastLead") or {}
        if ll.get("n"):
            lines.append(f"- last price a median {ll['medianH']}h before the start, {ll['within3h']} of {ll['n']} within 3h")
        if pt.get("lastAfterStart"):
            by = ", ".join(f"{k} {v}" for k, v in (pt.get("lastAfterStartBySport") or {}).items())
            lines.append(f"- left out: {pt['lastAfterStart']} leg(s) whose last price came after the start on file" + (f" ({by})" if by else ""))
        if pt.get("carried"):
            # 1 Dec 2026: a last price read no later than the first is a copy
            # carried through a feed lapse, not a late price
            by = ", ".join(f"{k} {v}" for k, v in (pt.get("carriedBySport") or {}).items())
            lines.append(f"- left out: {pt['carried']} leg(s) whose last price is the first copy carried forward, no later read (a feed lapse)" + (f" ({by})" if by else ""))
        lines.append("")
    # 18 Nov 2026: the replay row is the live rule on football-data (it was
    # rule 5/6 football only), and the pool row the live rule on every sport
    stake_label = {"replay": "replay, football-data, the live rule", "pool": "replay, the archived pool, the live rule", "live": "live"}
    for k in ("replay", "pool", "live"):
        s = st.get(k) or {}
        if s.get("flat1pct"):
            fl = s["flat1pct"]
            lines += [f"## Staking, {stake_label[k]} ({s['groups']} groups, landed/expected {s['landedOverExpected']})",
                      f"- flat 1% a group: median season {pct(fl['median'])}, 10th-90th {pct(fl['p10'])} to {pct(fl['p90'])}, worst drawdown (95%) {fl['p95Drawdown'] * 100:.0f}%",
                      kelly_line(s),
                      ] + [f"- {lab} ({b['groups']} groups at {s.get('groupsPerDay')} a day{' since ' + s['rateFrom'] if s.get('rateFrom') else ''}, the page's stakes): 95%-worst drawdown {b['p95DrawdownUnits']} units, "
                           f"median {b['medianPnlUnits']:+} units on {b['staked']} staked; a bankroll of {b['units']} units keeps that drawdown to half"
                           for lab, b in ((k2, (s.get("bankroll") or {}).get(k2)) for k2 in ("month", "season")) if b] + [""]
    by = load("groupings-record.json").get("cardLegsBySport") or {}
    if by:
        # 9 Nov 2026: the Card's legs by sport from the record, with the sport-off
        # test (CLAUDE.md, the delegated decisions: tennis off the Card at 50
        # legs two standard errors under quote). The scoreboard read, never a fit.
        lines += ["## Legs by sport (the Card's full rule, the record)", "", "| sport | legs | landed | quoted | z | tripwire |", "|---|---|---|---|---|---|"]
        for sp, t in by.items():
            lines.append(f"| {sp} | {t['legs']} | {t['landed']} ({t['rate'] * 100:.0f}%) | {t['quoted'] * 100:.0f}% | {t['z'] if t['z'] is not None else 'n/a'} | {'**fired**' if t['tripwire'] else 'no'} |")
        # 14 Nov 2026: a sport with its own floor (CARD_SPORT_MIN) is judged on
        # the legs today's floor admits (`atFloor`), the row above is every leg.
        for sp, t in by.items():
            a = t.get("atFloor")
            if a is None: continue
            got = (f"{a['landed']} of {a['legs']} landed ({a['rate'] * 100:.0f}%) v {a['quoted'] * 100:.0f}% quoted, z {a['z'] if a['z'] is not None else 'n/a'}"
                   if a["legs"] else "none yet")
            lines.append(f"- {sp} at today's {t['floor'] * 100:.0f}% floor (the legs the sport-off test counts): {got}; "
                         f"every leg {'would fire' if t.get('tripwireAll') else 'would not fire'} on its own.")
        fired = [sp for sp, t in by.items() if t["tripwire"]]
        lines += [("**Tripwire fired for " + ", ".join(fired) + ": the next build session adds it to `CARD_SPORTS_OFF` (CARD_RULE bump, note, release).**" if fired
                   else "A sport comes off the Card at 50+ legs two standard errors or more under quote (the Daily List's rule)."), ""]
    lines += context_pause_line(load("groupings-archive/context-ledger.json"))
    lines += rule13_split_section(load("groupings-record.json").get("cardRule13Split"))
    lines += context_section(load("groupings-record.json").get("cardContext"))
    lines += list_book_section(load("groupings-record.json").get("listAtBook"))
    lines += funnel_section()
    lines += edge_section()
    lines += star_section()
    lines += ties_section()
    lines += markets_section(load("markets-record.json"), load("goals-value.json"))
    lines += briefing_section(load("groupings-archive/briefed.json"), today_=today)
    lines += ["Artifacts: integrity.json, card-replay.json, price-timing.json, staking.json on this run. Advisory: nothing here changes a rule."]
    return "\n".join(lines)


REFRESHED = "\n\n_Refreshed "


def refreshed(body, when):
    """The body with a closing line naming when a later run rewrote it."""
    return body + REFRESHED + when + " UTC by a later run, on newer files (tune.yml's Monday football-data read lands after the morning review)._"


def unrefreshed(body):
    """The body without its refreshed line, to compare two runs' reviews."""
    i = (body or "").rfind(REFRESHED)
    return body[:i] if i >= 0 else (body or "")


def main():
    full = review_body()
    body = fit_body(full, url=run_url())
    f = load("integrity.json").get("findings", [])
    title = f"Card review {today}"
    issue = posted_issue(title)
    if issue and os.environ.get("FORCE_POST") != "1":
        # 16 Nov 2026: the day's review posted at 12:02, tune.yml committed the
        # football-data paired read at 13:16, and the 19:41 run posted nothing,
        # so the issue said "no paired season read on file yet" all day. A
        # later run now rewrites the day's body when its files say something
        # new; it never opens a second review or a second integrity issue.
        if issue.get("number") and unrefreshed(issue.get("body")).strip() != body.strip():
            gh("-X", "PATCH", f"repos/{REPO}/issues/{issue['number']}", "-f",
               "body=" + refreshed(body, datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M")))
            print(f"{title} was already posted; its body was refreshed with this run's read.")
        else:
            print(f"{title} is already posted and unchanged; nothing posted this run (FORCE_POST=1 posts anyway).")
        print(full)
        return
    ensure_label("card-review", "c8102e", "The nightly Card review")
    ensure_label("office-backlog", "0e8a16", "A task for the office sprint")
    posted = gh("-X", "POST", f"repos/{REPO}/issues", "-f", f"title={title}", "-f", f"body={body}", "-f", "labels[]=card-review")
    if isinstance(posted, dict) and posted.get("number"):
        closed = close_older(title)
        if closed: print(f"closed the older card-review issue(s): {', '.join('#' + str(n) for n in closed)}")
    failed = posted is None
    if f:
        fb = "\n".join(f"- `{x['check']}` " + " ".join(f"{k}={v}" for k, v in x.items() if k != "check") for x in f[:30])
        gh("-X", "POST", f"repos/{REPO}/issues", "-f", f"title=Card integrity: {len(f)} finding(s) on {today}",
           "-f", f"body=The nightly checker (tools/card_integrity.py) found:\n\n{fb}\n\nFix the cause in the pipeline (grading, pricing or archiving), not the record by hand; add a test that would have caught it. Deliverable: a change that passes the gates.",
           "-f", "labels[]=office-backlog", "-f", "labels[]=agent:engineer")
    print(full)
    if failed:
        print(f"::error::{title} was not posted (see the warning above); the full review is printed here.")
        sys.exit(1)

if __name__ == "__main__":
    main()
