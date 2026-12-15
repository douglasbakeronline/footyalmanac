"""The Mailer tab's emails, with how each pick went (25 Nov 2026, Douglas). mail_page.py.

Douglas, 25 Nov 2026: "the mailers tab has the sign up form ... underneath
... the emails that we send out in a horizontal scroll format ... a tick or a
cross ... 1 week back ... a little summary ... and maybe a data visualization
on how those picks are doing ... for now just a week".

For each of the last DAYS UK days that had a morning email (from MAIL_FROM,
the first one, and today only from 07:00 UK, when it goes), this writes the
email's contents with every pick's result:

- **sent**: `mail-archive/<day>.json`, written by mailer.py the moment the
  Daily List email went out (`mailer.snapshot`): exactly what it held.
- **rebuilt**: days before that archive began (23 to 25 Nov 2026). The list
  from daylist.json's pinned days in the email's 07:00 to 07:00 window
  (college basketball kept only at a recorded price of 1.05+, as the email's
  William Hill rule cannot be read back), the Daily 2x and the Card from
  groupings-record.json, the Edge picks from record.json. Marked "rebuilt" on
  the page: close to what was sent, not the copy itself.

Results are read, never graded here: list picks from daylist.json (each pinned
row's status), groups and their legs from groupings-record.json, Edge picks
from record.json's edge days. The trend is the same window: the Daily List's
landed rate against the model's chance by day, and the running units of the
Daily 2x, the Card (at its stake) and the Edge picks (one unit at the best
price). TREND_DAYS widens it (a month once a month of emails exists).

Since 10 Dec 2026 (Douglas: "can we make sure its all fully tracked moving
forwards") every sent email is graded, not just the week's:

- a list pick daylist.json no longer holds (it keeps a week) is graded from
  results-ledger.json.gz, the same pick at its nearest meeting within
  `NEAR_DAYS` (`ledger_index`, `ledger_result`);
- the Scale section Scale subscribers got is kept with the email
  (`mailer.snapshot` `scale`, by archive key) and graded from scale-archive/
  with scale.py's own settle and grade_group (`scale_graded`);
- `mail_record` tallies every line from the first sent email (the Daily List as
  level singles at the email's price, Most nailed on, the Daily 2x, the Card at
  its stake, Edge picks at the best price, Scale's groups), logs every slip
  the emails carried and names the best by profit (an estimated price never
  counts as a best slip). Rebuilt days (23 to 25 Nov) are counted apart, not
  in the totals. Written to mailbox.json as `record`, drawn above the carousel.

Writes mailbox.json and mailbox.js (window.__MAILBOX__), gitignored and
rebuilt by every deploy after mailer.py. Standard library only.
"""
import glob, gzip, json, os, sys
from datetime import date, datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mailer as M   # noqa: E402

MAIL_FROM = "2026-11-23"   # the first Daily List email (mailer.py, 23 Nov 2026)
DAYS = 7                   # the carousel: today and the six days before (Douglas: "1 week back")
TREND_DAYS = 7             # the chart's span; a month (30) once there are a month of emails
ARCHIVE = "mail-archive"
COLLEGE_MIN = 1.05         # mailer.LIST_PRICE_MIN for a rebuilt day, read off the ledger's price
NEAR_DAYS = 3              # a ledger row this close to the email's start is the same game (rematches further apart)
BEST_N = 5                 # the best slips named in the record


def _json(path, default=None):
    try:
        if path.endswith(".gz"):
            with gzip.open(path, "rt", encoding="utf-8") as f: return json.load(f)
        with open(path, encoding="utf-8") as f: return json.load(f)
    except Exception:
        return default


def key(sport, home, away):
    return M.lb_key(sport, home, away)


def mail_days(today_uk, now_uk_hour, span=DAYS):
    """The UK days to show, newest first: up to `span` (every day when None),
    never before MAIL_FROM, today only once its email has gone (07:00 UK)."""
    end = date.fromisoformat(today_uk)
    if now_uk_hour < M.SEND_FROM_H: end -= timedelta(days=1)
    out = []
    n = span if span is not None else (end - date.fromisoformat(MAIL_FROM)).days + 1
    for i in range(max(n, 0)):
        d = (end - timedelta(days=i)).isoformat()
        if d < MAIL_FROM: break
        out.append(d)
    return out


# ---------------------------------------------------------------- results

def list_results(daylist):
    """sport|home|away -> pinned row (status, result) for every day daylist.json holds."""
    out = {}
    days = [{"list": (daylist or {}).get("list") or []}] + list((daylist or {}).get("past") or [])
    for p in days:
        for it in p.get("list") or []:
            out[key(it.get("sport"), it.get("home"), it.get("away"))] = it
    for it in (daylist or {}).get("early") or []:
        out.setdefault(key(it.get("sport"), it.get("home"), it.get("away")), it)
    return out


def ledger_index(L, since=None):
    """sport|home|away -> [ledger rows with a result], duplicates and moved copies left out."""
    lo = (date.fromisoformat(since or MAIL_FROM) - timedelta(days=7)).isoformat()
    out = {}
    for r in (L or {}).get("rows") or []:
        if r.get("duplicate") or r.get("movedTo"): continue
        if r.get("result") not in ("won", "lost", "void"): continue
        if str(r.get("start") or "")[:10] < lo: continue
        out.setdefault(key(r.get("sport"), r.get("home"), r.get("away")), []).append(r)
    return out


def ledger_result(LX, it):
    """(state, score) for an emailed pick from the results ledger: the same pick
    at the pair's meeting nearest the email's start, within NEAR_DAYS; (None, None)
    when there is none yet."""
    rows = [r for r in (LX or {}).get(key(it.get("sport"), it.get("home"), it.get("away"))) or [] if r.get("pick") == it.get("pick")]
    t = M.parse_utc(it.get("start"))
    if t is not None:
        near = []
        for r in rows:
            u = M.parse_utc(r.get("start"))
            if u is not None and abs((u - t).total_seconds()) <= NEAR_DAYS * 86400:
                near.append((abs((u - t).total_seconds()), r))
        rows = [r for _, r in sorted(near, key=lambda x: x[0])]
    elif len(rows) != 1:
        return None, None
    if not rows: return None, None
    return rows[0]["result"], rows[0].get("score")


def st_of(row):
    s = (row or {}).get("status")
    if s in ("won", "lost", "void"): return s
    if s == "started": return "live"
    return "open"


def group_results(grecord):
    """(date, name, seq) -> graded group from groupings-record.json days."""
    out = {}
    for d in (grecord or {}).get("days") or []:
        for g in d.get("groups") or []:
            out[(d.get("date"), g.get("name"), g.get("seq") or 1)] = g
    return out


def edge_results(record):
    """(date, pick) -> [graded Edge picks] from record.json's edge days, each
    with the opponent's name and price (p[6]) so a sent snapshot is matched on
    either (2 Dec 2026: emails sent before then kept the opposition's price
    under "opp", so every sent Edge pick had read open)."""
    out = {}
    for d in ((record or {}).get("edge") or {}).get("days") or []:
        for p in d.get("p") or []:
            out.setdefault((d.get("d"), p[0]), []).append(
                {"won": p[4], "odds": p[2], "best": p[3], "opp": p[1], "oppOdds": p[6] if len(p) > 6 else None})
    return out


def edge_upcoming(ER, data):
    """Add the board's unstarted Edge picks (data.json) to ER, ungraded
    ("won" None), after the graded ones: an open pick from a snapshot that
    kept only the price is still named."""
    for d in (data or {}).get("days") or []:
        for g in d.get("games") or []:
            e = g.get("edge")
            if not e: continue
            who, vs = (g.get("home"), g.get("away")) if e.get("side") == "h" else (g.get("away"), g.get("home"))
            k = M.parse_utc(g.get("kickoff"))
            ER.setdefault((k.date().isoformat() if k else d.get("date"), M.name_of(who)), []).append(
                {"won": None, "odds": e.get("odds"), "best": e.get("best"), "opp": M.name_of(vs), "oppOdds": e.get("opp")})
    return ER


def edge_match(ER, dates, e):
    """The graded Edge pick for a sent one: same pick on its date, the
    opponent by name, or by price for a snapshot that kept only the price."""
    opp = e.get("opp")
    num = opp if isinstance(opp, (int, float)) else e.get("oppOdds")
    for d in dates:
        for r in ER.get((d, e.get("pick"))) or []:
            if isinstance(opp, str) and opp == r["opp"]: return r
            if num is not None and r["oppOdds"] is not None and abs(float(num) - float(r["oppOdds"])) < 0.005: return r
    # the price moved since the email (an open pick on the board): one pick of
    # that name on the day is the same fixture
    for d in dates:
        rs = ER.get((d, e.get("pick"))) or []
        if len(rs) == 1: return rs[0]
    return None


def gst(g):
    s = (g or {}).get("status")
    return s if s in ("won", "lost", "void") else "open"


def leg_st(leg, graded):
    for l in (graded or {}).get("legs") or []:
        if l.get("pick") == leg.get("pick") and (l.get("event") or "") == (leg.get("event") or ""):
            return l.get("status") if l.get("status") in ("won", "lost", "void") else "open"
    return "open"


def _teams(event):
    """(home, away) from a leg's "Home v Away" event; (None, None) when it does not split once."""
    parts = str(event or "").split(" v ")
    return (parts[0], parts[1]) if len(parts) == 2 else (None, None)


def same_picks(g, graded):
    """True when the graded group holds the emailed group's picks: a group
    withdrawn after the email and replaced the same day takes its name and
    seq, so (day, name, seq) alone would grade the email against other legs."""
    pk = lambda x: sorted((l.get("pick"), l.get("event") or "") for l in (x or {}).get("legs") or [])
    return pk(g) == pk(graded)


def withdrawn_group(g, LX):
    """15 Dec 2026: a Card group the email carried that the record never
    graded: the page withdrew it after the 07:00 send, before its first start
    (12 Dec: Hertha Berlin, Saracens, Club Deportivo Olimpia, sent at 07:00,
    withdrawn 11:57 on a value-demand miss, lost), so it read "open" on the
    Mailer tab for good and stayed out of Since the first email. A reader who
    backed it from the email still holds it, so each leg is settled from the
    results ledger (ledger_result, the same pick at the pair's nearest meeting)
    and the group from its legs as a bookmaker would: a lost leg loses it, a
    void leg drops out of the price, every other leg won pays the product of
    the emailed prices (Hill's where the email gave it). Marked `withdrawn`;
    nothing here reaches the record (Rule 1)."""
    legs, paid = [], 1.0
    for l in g.get("legs") or []:
        home, away = _teams(l.get("event"))
        st, _ = ledger_result(LX, {"sport": l.get("sport"), "home": home, "away": away,
                                   "pick": l.get("pick"), "start": l.get("when")}) if home else (None, None)
        st = st if st in ("won", "lost", "void") else "open"
        if st == "won": paid *= float(l.get("hill") or l.get("odds") or 1)
        legs.append({**l, "st": st})
    states = [l["st"] for l in legs]
    if "lost" in states: st = "lost"
    elif not states or "open" in states: st = "open"
    elif all(s == "void" for s in states): st = "void"
    else: st = "won"
    return {"name": g.get("name"), "seq": g.get("seq") or 1, "odds": g.get("odds"), "hill": g.get("hill"),
            "stake": g.get("stake") or 1, "p": g.get("p"), "short": bool(g.get("short")),
            "st": st, "paid": round(paid, 2) if st == "won" else None, "withdrawn": True, "legs": legs}


# ---------------------------------------------------------------- one day

def slim_group(g, graded):
    return {"name": g.get("name"), "seq": g.get("seq") or 1, "odds": g.get("odds"), "hill": g.get("hill"),
            "stake": g.get("stake") or 1, "p": g.get("p"), "short": bool(g.get("short")),
            "st": gst(graded), "paid": (graded or {}).get("paid"),
            "legs": [{**l, "st": leg_st(l, graded)} for l in g.get("legs") or []]}


SCALE_ST = {"scale": "won", "won": "lost", "lost": "lost", "void": "void"}   # a Scale pick wins only with its second condition


def scale_section(sc, by):
    """The emailed Scale picks and groups with their results: `by` is the day's
    scale-archive picks by key, each with scale.settle's state."""
    import scale as S
    picks = [{**p, "st": SCALE_ST.get((by.get(p.get("key")) or {}).get("state"), "open")} for p in sc.get("picks") or []]
    groups = []
    for g in sc.get("groups") or []:
        gg = S.grade_group({**g, "legs": list(g.get("legs") or [])}, by) if by else {"state": "pending"}
        st = gg["state"] if gg["state"] in ("won", "lost", "void") else "open"
        paid = gg.get("ret") if gg.get("ret") is not None else gg.get("estRet")
        # 15 Dec 2026: the emailed estimate kept as estPrice; "est" is the flag, and
        # had overwritten the price, so every Scale slip in the record read 1.00
        groups.append({**g, "st": st, "paid": paid, "estPrice": g.get("est") if not isinstance(g.get("est"), bool) else None,
                       "est": gg.get("ret") is None and paid is not None,
                       "legs": list(g.get("legs") or []),
                       "legStates": [SCALE_ST.get((by.get(k) or {}).get("state"), "open") for k in g.get("legs") or []]})
    return {"picks": picks, "groups": groups}


def from_sent(snap, LR, GR, ER, LX=None, SC=None):
    day = snap["day"]
    lst = []
    for it in snap.get("list") or []:
        r = LR.get(key(it.get("sport"), it.get("home"), it.get("away")))
        st, score = st_of(r), ((r or {}).get("result") or {}).get("score")
        if st not in ("won", "lost", "void") and LX:      # 10 Dec 2026: daylist.json keeps a week; the ledger keeps everything
            lst_st, lst_score = ledger_result(LX, it)
            if lst_st: st, score = lst_st, lst_score or score
        lst.append({**it, "st": st, "score": score})
    daily = snap.get("daily")
    daily = slim_group(daily, GR.get((day, "Daily 2x", daily.get("seq") or 1))) if daily else None
    cards = []
    for g in snap.get("cards") or []:
        graded = GR.get((day, g.get("name"), g.get("seq") or 1))
        if graded and not same_picks(g, graded): graded = None   # a replacement under the same name and seq
        cards.append(slim_group(g, graded) if graded or not LX else withdrawn_group(g, LX))
    edge = []
    for e in snap.get("edge") or []:
        k = M.parse_utc(e.get("kickoff"))
        dates = [k.date().isoformat()] if k else []
        r = edge_match(ER, dates + [day], e)
        e = dict(e)
        if not isinstance(e.get("opp"), str):   # a snapshot from before 2 Dec 2026: the price under "opp"
            e["oppOdds"], e["opp"] = e.get("opp"), (r or {}).get("opp") or ""
        edge.append({**e, "st": ("won" if r["won"] else "lost") if r and r["won"] is not None else "open"})
    out = {"day": day, "source": "sent", "sentAt": snap.get("sentAt"), "subject": snap.get("subject"),
           "list": lst, "daily": daily, "cards": cards, "cardShort": snap.get("cardShort"), "edge": edge}
    if snap.get("scale") and ((snap["scale"].get("picks")) or (snap["scale"].get("groups"))):
        out["scale"] = scale_section(snap["scale"], (SC or {}).get(day) or {})
    return out


def scale_graded(root, days):
    """{day: {key: archived Scale pick with its state}} for the given days, from
    scale-archive/ with scale.py's own settle. {} for a day with no archive;
    {} for every day if the results cannot be read (the page shows them open)."""
    if not days: return {}
    try:
        import scale as S
        res = S.results(root)
    except Exception as e:
        print(f"mailbox: Scale results not read ({type(e).__name__}: {e})", file=sys.stderr)
        return {}
    out = {}
    for d in days:
        a = _json(os.path.join(root, S.ARCHIVE, f"{d}.json")) or {}
        by = {}
        for p in a.get("picks") or []:
            try: p["state"], p["detail"] = S.settle(p, res)
            except Exception: p["state"] = None
            if p.get("key"): by[p["key"]] = p
        out[d] = by
    return out


def ledger_price(ledger_rows, sport, home, away):
    for r in ledger_rows.get(key(sport, home, away)) or []:
        for k in ("last", "first"):
            o = (r.get(k) or {}).get("o")
            if o: return float(o)
    return None


def rebuilt(day, daylist, grecord, record, ledger_rows, ER):
    """A day before mail-archive/ began, rebuilt from the committed records."""
    lo, hi = M.window(day)
    nxt = (date.fromisoformat(day) + timedelta(days=1)).isoformat()
    pool = []
    for p in [{"date": (daylist or {}).get("date"), "list": (daylist or {}).get("list") or []}] + list((daylist or {}).get("past") or []):
        if p.get("date") in (day, nxt):
            for it in p.get("list") or []:
                if it.get("list") is False: continue
                t = M.parse_utc(it.get("start"))
                if t is None:
                    if p.get("date") == day: pool.append(it)
                elif lo <= t < hi: pool.append(it)
    lst = []
    for it in pool:
        if it.get("sport") == "ncaab":
            px = ledger_price(ledger_rows, it.get("sport"), it.get("home"), it.get("away"))
            if not (px and px >= COLLEGE_MIN): continue
        lst.append(it)
    lst.sort(key=lambda it: it.get("confidence") or 0, reverse=True)
    nA = min(5, sum(1 for it in lst if (it.get("confidence") or 0) >= M.GROUP_A_MIN))
    out = [{"sport": it.get("sport"), "home": it.get("home"), "away": it.get("away"), "pick": it.get("pick"),
            "comp": it.get("comp"), "start": it.get("start"), "timed": it.get("timed", True),
            "conf": it.get("confidence"), "A": i < nA, "st": st_of(it), "score": (it.get("result") or {}).get("score")}
           for i, it in enumerate(lst)]
    gday = next((d for d in (grecord or {}).get("days") or [] if d.get("date") == day), {}) or {}

    def g_of(g):
        return {"name": g.get("name"), "seq": g.get("seq") or 1, "odds": g.get("odds"), "hill": None,
                "stake": g.get("stake") or 1, "p": g.get("p"), "short": False, "st": gst(g), "paid": g.get("paid"),
                "legs": [{"pick": l.get("pick"), "event": l.get("event"), "sport": l.get("sport"), "comp": l.get("comp"),
                          "when": l.get("when"), "odds": l.get("odds"), "p": l.get("p"),
                          "st": l.get("status") if l.get("status") in ("won", "lost", "void") else "open"}
                         for l in g.get("legs") or []]}
    groups = gday.get("groups") or []
    daily = next((g_of(g) for g in groups if g.get("name") == "Daily 2x"), None)
    cards = [g_of(g) for g in groups if str(g.get("name") or "").startswith("Card") and not g.get("wide")]
    edge = []
    for d in ((record or {}).get("edge") or {}).get("days") or []:
        if d.get("d") == day:
            edge += [{"pick": p[0], "opp": p[1], "odds": p[2], "best": p[3], "st": "won" if p[4] else "lost"} for p in d.get("p") or []]
    return {"day": day, "source": "rebuilt", "subject": None, "list": out, "daily": daily, "cards": cards,
            "cardShort": None if cards else "No Card group that day.", "edge": edge}


def summary(d):
    t = lambda xs: {"won": sum(x["st"] == "won" for x in xs), "lost": sum(x["st"] == "lost" for x in xs),
                    "open": sum(x["st"] not in ("won", "lost", "void") for x in xs), "n": len(xs)}
    return {"list": t(d["list"]), "edge": t(d["edge"]),
            "daily": d["daily"]["st"] if d.get("daily") else None,
            "cards": [g["st"] for g in d.get("cards") or []]}


# ---------------------------------------------------------------- every email from the first (10 Dec 2026)

def _line():
    return {"n": 0, "won": 0, "staked": 0.0, "returned": 0.0, "est": 0}


def _slip(day, kind, g, est=False):
    stake = float(g.get("stake") or 1)
    paid = float(g.get("paid") or 0) if g.get("st") == "won" else 0.0
    legs = g.get("legs") or []
    lstates = g.get("legStates") or [l.get("st") for l in legs if isinstance(l, dict)]
    return {"day": day, "kind": kind, "name": g.get("name"), "seq": g.get("seq") or 1, "st": g.get("st") or "open",
            "odds": g.get("hill") or g.get("odds") or g.get("price") or g.get("estPrice")
                    or (g.get("est") if not isinstance(g.get("est"), bool) else None), "paid": round(paid, 2) if paid else None,
            "stake": stake, "legs": len(legs), "lostLegs": sum(1 for x in lstates if x == "lost"), "est": bool(est),
            "withdrawn": bool(g.get("withdrawn")),
            "net": round(stake * (paid - 1), 2) if g.get("st") == "won" else (-stake if g.get("st") == "lost" else 0.0),
            "picks": [l.get("pick") for l in legs if isinstance(l, dict)]}


def mail_record(days):
    """Every line and every slip from the first sent email. Rebuilt days are
    counted apart: they are close to what was sent, not the copy itself."""
    days = sorted(days, key=lambda d: d["day"])
    sent = [d for d in days if d.get("source") == "sent"]
    lines = {"list": {"n": 0, "won": 0, "lost": 0, "void": 0, "open": 0, "quoted": 0.0, "priced": 0, "returned": 0.0},
             "nailed": {"n": 0, "won": 0, "open": 0, "priced": 0, "returned": 0.0},
             "daily": _line(), "card": _line(), "scale": _line(),
             "edge": {"n": 0, "won": 0, "staked": 0.0, "returned": 0.0},
             "scalePicks": {"n": 0, "won": 0, "open": 0}}
    slips = []
    for d in sent:
        L = lines["list"]
        for it in d.get("list") or []:
            st = it.get("st")
            if st in ("won", "lost"):
                L["n"] += 1; L[st] += 1; L["quoted"] += float(it.get("conf") or 0)
                px = (it.get("px") or {}).get("price") if isinstance(it.get("px"), dict) else None
                if px:
                    L["priced"] += 1
                    if st == "won": L["returned"] += float(px)
            elif st == "void": L["void"] += 1
            else: L["open"] += 1
        star = next((it for it in d.get("list") or [] if it.get("star")), None)
        if star:
            N = lines["nailed"]
            if star.get("st") in ("won", "lost"):
                N["n"] += 1; N["won"] += star["st"] == "won"
                px = (star.get("px") or {}).get("price") if isinstance(star.get("px"), dict) else None
                if px:
                    N["priced"] += 1
                    if star["st"] == "won": N["returned"] += float(px)
            elif star.get("st") != "void": N["open"] += 1
        groups = ([("daily", d["daily"], False)] if d.get("daily") else []) + [("card", g, False) for g in d.get("cards") or []] \
            + [("scale", g, g.get("est")) for g in (d.get("scale") or {}).get("groups") or []]
        for kind, g, est in groups:
            s = _slip(d["day"], kind, g, est)
            slips.append(s)
            if s["st"] in ("won", "lost"):
                t = lines[kind]
                t["n"] += 1; t["won"] += s["st"] == "won"; t["staked"] += s["stake"]
                t["returned"] += s["stake"] * (s["paid"] or 0); t["est"] += bool(est)
        for e in d.get("edge") or []:
            if e.get("st") in ("won", "lost"):
                E = lines["edge"]
                E["n"] += 1; E["staked"] += 1
                if e["st"] == "won": E["won"] += 1; E["returned"] += float(e.get("best") or e.get("odds") or 0)
        for p in (d.get("scale") or {}).get("picks") or []:
            P = lines["scalePicks"]
            if p.get("st") in ("won", "lost"): P["n"] += 1; P["won"] += p["st"] == "won"
            elif p.get("st") != "void": P["open"] += 1
    for t in lines.values():
        for k in ("staked", "returned", "quoted"):
            if k in t: t[k] = round(t[k], 2)
    order = {"daily": 0, "card": 1, "scale": 2}
    slips.sort(key=lambda s: (s["day"], -order[s["kind"]], -s["seq"]), reverse=True)
    best = sorted((s for s in slips if s["st"] == "won" and not s["est"]), key=lambda s: (-s["net"], s["day"]))[:BEST_N]
    return {"from": sent[0]["day"] if sent else None, "to": sent[-1]["day"] if sent else None, "sent": len(sent),
            "rebuilt": sum(1 for d in days if d.get("source") == "rebuilt"), "lines": lines, "best": best, "slips": slips}


# ---------------------------------------------------------------- the trend

def units(g):
    """(staked, returned) for a settled group at the page's stakes; None while open."""
    if not g or g["st"] not in ("won", "lost", "void"): return None
    stake = g.get("stake") or 1
    if g["st"] == "void": return (0.0, 0.0)
    return (float(stake), float(stake) * float(g.get("paid") or 0) if g["st"] == "won" else 0.0)


def trend(days):
    """Oldest first, over the last TREND_DAYS of `days`."""
    xs = sorted(days, key=lambda d: d["day"])[-TREND_DAYS:]
    out = {"days": [d["day"] for d in xs], "list": [], "daily": [], "card": [], "edge": []}
    for d in xs:
        s = [x for x in d["list"] if x["st"] in ("won", "lost")]
        out["list"].append({"day": d["day"], "won": sum(x["st"] == "won" for x in s), "n": len(s),
                            "quoted": round(sum(x.get("conf") or 0 for x in s) / len(s), 4) if s else None,
                            "open": sum(x["st"] not in ("won", "lost", "void") for x in d["list"])})
        u = units(d.get("daily"))
        out["daily"].append({"day": d["day"], "staked": u[0] if u else 0, "net": round(u[1] - u[0], 2) if u else 0,
                             "st": d["daily"]["st"] if d.get("daily") else None})
        cs = [units(g) for g in d.get("cards") or []]
        cs = [c for c in cs if c]
        out["card"].append({"day": d["day"], "staked": sum(c[0] for c in cs), "net": round(sum(c[1] - c[0] for c in cs), 2),
                            "st": ",".join(g["st"] for g in d.get("cards") or []) or None})
        es = [e for e in d["edge"] if e["st"] in ("won", "lost")]
        out["edge"].append({"day": d["day"], "staked": len(es),
                            "net": round(sum((float(e.get("best") or e.get("odds") or 0) - 1) if e["st"] == "won" else -1 for e in es), 2),
                            "st": f"{sum(e['st'] == 'won' for e in es)}/{len(es)}" if es else None})
    return out


# ---------------------------------------------------------------- build

def build(root=HERE, now=None):
    now = now or datetime.now(timezone.utc)
    now_uk = now.astimezone(M.UK)
    p = lambda n: os.path.join(root, n)
    daylist = _json(p("daylist.json")) or M._js(p("daylist.js")) or {}
    grecord, record = _json(p("groupings-record.json")) or {}, _json(p("record.json")) or {}
    L = _json(p("results-ledger.json.gz")) or {}
    ledger_rows = {}
    for r in L.get("rows") or []:
        if r.get("start", "") >= MAIL_FROM: ledger_rows.setdefault(key(r.get("sport"), r.get("home"), r.get("away")), []).append(r)
    LR, GR, ER = list_results(daylist), group_results(grecord), edge_upcoming(edge_results(record), _json(p("data.json")))
    LX = ledger_index(L)
    every = mail_days(now_uk.date().isoformat(), now_uk.hour, span=None)
    snaps = {d: _json(p(os.path.join(ARCHIVE, f"{d}.json"))) for d in every}
    SC = scale_graded(root, [d for d, sn in snaps.items() if sn and (sn.get("scale") or {}).get("picks")])
    days = []
    for d in every:
        snap = snaps[d]
        x = from_sent(snap, LR, GR, ER, LX=LX, SC=SC) if snap and snap.get("day") == d else rebuilt(d, daylist, grecord, record, ledger_rows, ER)
        x["summary"] = summary(x)
        days.append(x)
    shown = days[:DAYS]
    return {"generated": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "from": MAIL_FROM, "span": DAYS, "trendDays": TREND_DAYS,
            "days": shown, "trend": trend(shown), "record": mail_record(days)}


def write(out, root=HERE):
    with open(os.path.join(root, "mailbox.json"), "w", encoding="utf-8") as f: json.dump(out, f, separators=(",", ":"))
    with open(os.path.join(root, "mailbox.js"), "w", encoding="utf-8") as f:
        f.write("window.__MAILBOX__ = " + json.dumps(out, separators=(",", ":")) + ";\n")


def main():
    out = build()
    write(out)
    for d in out["days"]:
        s = d["summary"]
        print(f"mailbox {d['day']} ({d['source']}): list {s['list']['won']} won, {s['list']['lost']} lost, {s['list']['open']} open; "
              f"Daily 2x {s['daily'] or 'none'}; Card {', '.join(s['cards']) or 'none'}; Edge {s['edge']['won']}/{s['edge']['n']}")
    r = out["record"]; t = r["lines"]
    unit = lambda x: f"{x['won']} of {x['n']}, {x['returned'] - x['staked']:+.2f} units"
    print(f"mailbox record {r['from']} to {r['to']} ({r['sent']} sent, {r['rebuilt']} rebuilt apart): list {t['list']['won']} of {t['list']['n']}; "
          f"Daily 2x {unit(t['daily'])}; Card {unit(t['card'])}; Edge {unit(t['edge'])}; Scale groups {unit(t['scale'])}"
          + (f"; best {r['best'][0]['day']} {r['best'][0]['name']} +{r['best'][0]['net']:.2f}" if r["best"] else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
