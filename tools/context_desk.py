#!/usr/bin/env python3
"""
The context desk (6 Dec 2026). Douglas, shown that the context check reads
about ten list picks a day inside the API key's limit: "Can I have it for all
list picks above 70%?"

Not on the key: a Saturday shows thirty to eighty such picks. So the reading
is done by a scheduled Claude session on his plan, which costs no API money,
and this is its tool. The session has web search; this file tells it which
picks to read, gives it the same rubric the API reader has, and takes its
reads back, cleaned and settled by the same code (context_review.read_of,
settle, merge), into desk/<UK day>.json on the `context-desk` branch. The
build fetches that file (context_review.desk_load) and a desk read newer
than the stored one takes its place on the page, the Card and every slip.

    python3 tools/context_desk.py brief
        the flags, the call rule and the JSON a read is written in
    python3 tools/context_desk.py due --desk DIR [--out FILE] [--limit N] [--hours H] [--min 0.70]
        the picks to read now, in order: Daily List and reserve picks at
        70%+ still to start within H hours that the desk has not read, or
        read before their 8-hour window and now inside it
    python3 tools/context_desk.py record READS.json --desk DIR
        check each read against the picks on the board, settle its call from
        its flags, and write it into DIR/desk/<UK day>.json

DIR is a checkout of the `context-desk` branch. Nothing here touches main, a
bot-written file or the API key; nothing is fetched. Standard library only.
claude/context-desk-2026-12-06.md.
"""
import argparse, json, os, re, sys
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import context_review as CX
import daylist as DL

LEAD_H = 16          # a pick is first read once it starts within this many hours
LIMIT = 40           # picks a run, strongest and most bettable first
KEEP_DAYS = 10       # desk files older than this are dropped from the branch
MAX_READS = 200      # a run's reads file is refused past this
WORTH = 1.10         # groupings.CX_ODDS_MIN: a price under this adds nothing to a slip
FIELDS = ("call", "flags", "reason", "news", "numbers", "sources")


def stamp(t):
    return t.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def board(now, here=HERE, min_conf=None, hours=LEAD_H, started=False):
    """Every Daily List and reserve pick at min_conf+ of today's and
    tomorrow's UK days still to start within `hours`, one a fixture, as the
    page pins them (daylist.pinned), each with the price on the ledger. A
    pick with no kick-off time counts as starting at the end of its day.
    `started` keeps picks already under way (record tells a late read so)."""
    min_conf = CX.DESK_MIN if min_conf is None else min_conf
    today = datetime.fromisoformat(DL.uk_day(now)).date()
    try: prices = DL.ledger_prices(here)
    except Exception: prices = {}
    out, seen = [], set()
    for k in (0, 1):
        day = (today + timedelta(days=k)).isoformat()
        try:
            items = DL.pinned(day, DL.read_archives(day, here), now)
            DL.attach_prices(items, prices)
        except Exception as e:
            print(f"context desk: {day} not read ({type(e).__name__}: {e})", file=sys.stderr); continue
        for i in items:
            if not (i.get("list") or i.get("reserve")) or (i.get("confidence") or 0) < min_conf: continue
            timed = i.get("timed") is not False
            start = DL.parse_utc(i.get("start")) if timed else None
            if timed and not start: continue
            # an untimed pick is read on its own day: in the window as if it kicked off at noon UK,
            # and never counted as started before the day ends
            ends = start or datetime.fromisoformat(day + "T23:59:00").replace(tzinfo=DL.UK)
            opens = start or datetime.fromisoformat(day + "T12:00:00").replace(tzinfo=DL.UK)
            if ends <= now and not started: continue
            if opens - now > timedelta(hours=hours): continue
            key = CX.page_key(i.get("sport"), i.get("home"), i.get("away"))
            if key in seen: continue
            seen.add(key)
            out.append({"key": key, "day": day, "sport": i.get("sport"), "comp": i.get("comp") or "", "home": i.get("home"),
                        "away": i.get("away"), "pick": i.get("pick"), "start": stamp(start) if start else None,
                        "startUK": start.astimezone(DL.UK).strftime("%a %H:%M") if start else f"{day}, time not set",
                        "rated": round(100 * (i.get("confidence") or 0)), "tier": "list" if i.get("list") else "reserve",
                        "price": i.get("px"), "started": bool(start and start <= now)})
    return out


def desk_file(desk, day):
    return os.path.join(desk, "desk", f"{day}.json")


def have(desk, day):
    """The desk's file for a UK day, {} when there is none."""
    try:
        with open(desk_file(desk, day), encoding="utf-8") as f: data = json.load(f)
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def earlier(desk, p):
    """The desk's earlier read of a pick, cleaned as the build cleans it, or
    None (no read, or one of another pick)."""
    raw = have(desk, p["day"]).get(p["key"]) if desk else None
    if not isinstance(raw, dict) or raw.get("pick") != p["pick"]: return None
    v = CX.read_of(raw)
    if not v or not CX.parse_when(raw.get("at")): return None
    v.pop("cleared", None)
    return dict(v, at=raw["at"], reads=raw.get("reads") or 1)


def need(p, old, now):
    """"first", "refresh" or None: what the desk owes a pick. A first read
    when it has none; again inside the pick's refresh window when the last
    read was made before it (context_review.due, REFRESH_LIST), which is also
    when a pick it found no news for is tried again; never after an avoid."""
    if not old: return "first"
    if not p.get("start"): return None
    return "refresh" if CX.due(dict(old, rule=CX.RULE), {"when": p["start"]}, now) else None


def order(p):
    """Daily List picks before the reserve, a pick priced WORTH or better
    before one too short to add to a slip or priced by nobody, then the
    sports in the API reader's order, the strongest first, the earliest
    start."""
    sp = p.get("sport")
    return (0 if p["tier"] == "list" else 1, 0 if (p.get("price") or 0) >= WORTH else 1,
            CX.PRIORITY.index(sp) if sp in CX.PRIORITY else len(CX.PRIORITY), -p["rated"], p.get("start") or "9")


def due(now, desk, here=HERE, limit=LIMIT, hours=LEAD_H, min_conf=None):
    """(the picks to read this run, how many more are waiting)."""
    todo = []
    for p in board(now, here, min_conf, hours):
        old = earlier(desk, p)
        n = need(p, old, now)
        if not n: continue
        row = dict(p, need=n)
        row.pop("started", None)
        if n == "refresh":
            row["earlier"] = {k: old.get(k) for k in ("call", "flags", "reason", "news", "at")}
        todo.append(row)
    # a refresh is cheap and close to its start: those first, then first reads in order
    todo.sort(key=lambda r: (0 if r["need"] == "refresh" else 1,) + order(r))
    return todo[:limit], max(0, len(todo) - limit)


def brief():
    flags = "\n".join(f'  "{k}": {v}.' for k, v in CX.FLAGS.items())
    return f"""THE CONTEXT DESK: how to read a pick

You are checking picks for a sports prediction site. A reader decides whether to put each one on an
accumulator from what you say, so commit to a call: do not hedge.

For each pick, search the web as an experienced, sceptical bettor would (two or three searches):
  1. Team news for both sides: injuries, suspensions, illness, players rested or likely rotated,
     confirmed line-ups if published. Tennis: fitness, retirements, schedule, surface.
  2. Context: manager or coach changes, the next and last fixtures of each side, what the result
     means to each, travel, weather, off-field turmoil.
  3. This season's numbers: position and points, goals or points for and against, home or away
     record as relevant, the last six results of each side.

Then go through the flags one by one. A flag applies only when a page you found states the fact;
a feeling, a general risk or "anything can happen" is not a flag.
{flags}

The call follows from the flags:
  "banker": no flag applies.
  "doubt":  one flag applies. The pick may well win, but it does not belong on an accumulator.
  "avoid":  two or more flags apply, or one is decisive on its own. Needs at least one source.
  "unread": you could not find reliable current information about this fixture. Never guess.

A pick marked need "refresh" was read earlier (its "earlier" block). Search only for what is newer:
line-ups, squad lists, late injuries, illness, anything from the last 24 hours. An earlier flag
stands unless a page you found now shows it no longer applies: list such a flag under "cleared".

Write the reads as one JSON list, one object a pick, and give it to `record`:
[{{"key": "<the pick's key, copied exactly>", "pick": "<the pick, copied exactly>",
  "call": "banker" | "doubt" | "avoid" | "unread", "flags": ["absence", ...], "cleared": [],
  "reason": "one plain sentence of 25 words or fewer that reads on a phone: the facts that decided it, with names, no percentages, no brackets, no source names",
  "numbers": "one or two sentences: position, points, goals for and against, last six, for both sides",
  "news": "one sentence: the team news that matters, or 'nothing significant'",
  "sources": [{{"title": "...", "url": "https://..."}}]}}]

Never invent a fact: every claim must come from a page you found. `record` settles the call from the
flags itself (a doubt with no flag becomes a banker, a banker with a flag a doubt), so list the flags
honestly and the call will be right."""


def record(reads, now, desk, here=HERE):
    """Write a run's reads into the desk's files. Returns (accepted, refused):
    accepted as [(pick row, verdict)], refused as [(key, why)]. A read is
    refused when its key is not a pick on the board, names another pick, is
    for a game already under way, or is not a call."""
    if not isinstance(reads, list): raise ValueError("the reads file must hold a JSON list")
    if len(reads) > MAX_READS: raise ValueError(f"{len(reads)} reads in one file; at most {MAX_READS}")
    picks = {p["key"]: p for p in board(now, here, hours=48, started=True)}
    ok, bad, files = [], [], {}
    at = stamp(now)
    for r in reads:
        key = str((r or {}).get("key") or "") if isinstance(r, dict) else ""
        p = picks.get(key)
        if not p: bad.append((key or "(no key)", "not a list or reserve pick at 70%+ on the board")); continue
        if p.get("started"): bad.append((key, "already under way")); continue
        if r.get("pick") is not None and str(r["pick"]) != str(p["pick"]):
            bad.append((key, f"names {r['pick']!r}; the pick is {p['pick']!r}")); continue
        v = CX.read_of(r)
        if not v or v.get("rule") != CX.RULE: bad.append((key, "not a call (banker, doubt, avoid or unread)")); continue
        old = earlier(desk, p)
        reads_n = int((old or {}).get("reads") or 0) + 1
        if old and old.get("call"):
            # on top of the earlier read: a flag stands unless named cleared; nothing found keeps the call
            v = dict(old) if v["verdict"] == CX.UNREAD else CX.merge(old, v)
        v.pop("cleared", None); v.pop("model", None)
        entry = {"pick": p["pick"], "sport": p["sport"], "home": p["home"], "away": p["away"], "start": p["start"],
                 "call": v.get("call") or CX.UNREAD, "flags": v.get("flags") or [], "reason": v.get("reason") or "",
                 "news": v.get("news") or "", "numbers": v.get("numbers") or "", "sources": v.get("sources") or [],
                 "at": at, "reads": reads_n, "by": "desk"}
        files.setdefault(p["day"], dict(have(desk, p["day"])))[key] = entry
        ok.append((p, entry))
    os.makedirs(os.path.join(desk, "desk"), exist_ok=True)
    for day, data in files.items():
        with open(desk_file(desk, day), "w", encoding="utf-8") as f:
            json.dump(data, f, indent=1, sort_keys=True, ensure_ascii=False)
    prune(desk, now)
    return ok, bad


def prune(desk, now):
    """Drop desk files more than KEEP_DAYS old: the build reads only the days it is building."""
    folder = os.path.join(desk, "desk")
    cut = (now - timedelta(days=KEEP_DAYS)).date().isoformat()
    for fn in os.listdir(folder) if os.path.isdir(folder) else []:
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}\.json", fn) and fn[:-5] < cut:
            os.remove(os.path.join(folder, fn))


def main(argv=None):
    ap = argparse.ArgumentParser(description="The context desk: which picks to read, the rubric, and the reads taken back.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("brief")
    d = sub.add_parser("due")
    d.add_argument("--desk", required=True); d.add_argument("--out")
    d.add_argument("--limit", type=int, default=LIMIT); d.add_argument("--hours", type=float, default=LEAD_H)
    d.add_argument("--min", type=float, default=None, dest="min_conf")
    r = sub.add_parser("record")
    r.add_argument("reads"); r.add_argument("--desk", required=True)
    a = ap.parse_args(argv)
    now = datetime.now(timezone.utc)
    if a.cmd == "brief":
        print(brief()); return 0
    if a.cmd == "due":
        todo, more = due(now, a.desk, limit=a.limit, hours=a.hours, min_conf=a.min_conf)
        text = json.dumps(todo, indent=1, ensure_ascii=False)
        if a.out:
            with open(a.out, "w", encoding="utf-8") as f: f.write(text)
        else:
            print(text)
        first = sum(1 for t in todo if t["need"] == "first")
        print(f"context desk: {len(todo)} to read now ({first} first reads, {len(todo) - first} refreshes), {more} more waiting for the next run",
              file=sys.stderr)
        return 0
    with open(a.reads, encoding="utf-8") as f: reads = json.load(f)
    ok, bad = record(reads, now, a.desk)
    tally = {}
    for _, e in ok: tally[e["call"]] = tally.get(e["call"], 0) + 1
    print(f"context desk: {len(ok)} reads written (" + ", ".join(f"{n} {c}" for c, n in sorted(tally.items())) + f"), {len(bad)} refused")
    for key, why in bad: print(f"  refused {key}: {why}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
