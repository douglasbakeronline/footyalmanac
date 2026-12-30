"""Today's Daily List, pinned for the whole UK day.

The live data files (data.json, tennis-data.js, sports-data.js) only carry
games that have not started, so a day that began with six picks used to read
"0 picks" by the evening, on the site and in the office (5 Oct 2026: six
tennis picks gone by 18:00). This writes the day's list as it stood before
each game started, with how each one went so far.

Membership uses the same rule the record grades by: for each game, the latest
archived price published before its start (predictions*/<build date>.json,
merged, never rewritten after the start). A game that has not started yet can
still change on a later build, exactly as on the live list. Once it starts it
is frozen.

Results come from the three record files written earlier in the same build
(record.json, tennis-record.json, sports-record.json). Nothing here is fitted,
priced or graded anew: it is a read of the archive and the record.

Writes daylist.json and daylist.js (window.__DAY_LIST__). Standard library.
"""
import glob, json, os, sys
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from sports import college_tier
import agree as AG

HERE = os.path.dirname(os.path.abspath(__file__))
UK = ZoneInfo("Europe/London")
LOOKBACK = 8          # build-date archive files to read: a game can be priced days ahead


def parse_utc(s):
    if not s: return None
    try:
        d = datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        return None
    return d if d.tzinfo else None


def uk_day(dt): return dt.astimezone(UK).date().isoformat()


def _load(path, default=None):
    try:
        with open(path) as f: return json.load(f)
    except Exception:
        return default


def _football_tier(conf, celtic, unrated, doubt=False):
    if unrated: return "No read"
    tiers = [(0.70, "Strong"), (0.62, "Firm"), (0.55, "Lean"), (0.0, "No read")]
    i = next(i for i, (m, _) in enumerate(tiers) if conf >= m)
    if celtic and i < len(tiers) - 1: i += 1
    if doubt and i == 0: i = 1      # agree.py `doubt`, as score.tier_of
    return tiers[i][1]


def _leagues():
    try:
        sys.path.insert(0, HERE)
        import engine as E
        return E.LEAGUES
    except Exception:
        return {}


def series_over(path=None):
    """Keys of football games the build dropped as a best-of-three game 3 the
    series did not need (build.decided_series, current/series-over.json,
    30 Nov 2026). Their copies archived before the series ended are not
    pinned to the list."""
    try:
        return set(json.load(open(path or os.path.join(HERE, "current", "series-over.json"))))
    except (OSError, ValueError, TypeError):
        return set()


def _accuracy(g, leagues):
    """The row's tested rate. Archives before 28 Oct 2026 carry none for
    football (build.py did not write it), so a started pick lost its place
    in the Strongest order; recompute it as the build does."""
    if g.get("accuracy") is not None or not g.get("league"):
        return g.get("accuracy")
    try:
        sys.path.insert(0, HERE)
        import build as B
        return B.accuracy_for(g.get("confidence") or 0, (leagues.get(g["league"]) or {}).get("international"),
                              False, g["league"])
    except Exception:
        return None


def football_item(g, leagues):
    ko = parse_utc(g.get("kickoff"))
    if ko:
        start = ko
    else:
        try: start = datetime.fromisoformat(g["date"] + "T00:00:00+00:00")
        except Exception: return None
    p = g.get("p") or {}
    side = max(p, key=p.get) if p else "h"
    lg = leagues.get(g.get("league")) or {}
    return {"sport": "football", "key": f"f|{g['league']}|{g['date']}|{g['home']}|{g['away']}",
            "start": start.strftime("%Y-%m-%dT%H:%M:%SZ"), "timed": bool(ko), "date": g["date"],
            "league": g.get("league"),
            "comp": f"{lg.get('country', '')} {lg.get('name', g.get('league') or '')}".strip(),
            "home": g["home"], "away": g["away"], "side": side,
            "pick": {"h": g["home"], "a": g["away"], "d": "Draw"}[side],
            "confidence": g.get("confidence"), "p": p,
            "tier": _football_tier(g.get("confidence") or 0, g.get("celtic"), g.get("unrated"), g.get("doubt")),
            "accuracy": _accuracy(g, leagues), "list": bool(g.get("list")), "reserve": bool(g.get("reserve")),
            "why": g.get("why"), **{k: g[k] for k in ("model", "rated", "doubt") if g.get(k)}, "published": g.get("published")}


NY = ZoneInfo("America/New_York")


def unconfirmed_day(m):
    """ESPN's stand-in time, midnight New York: the round's first day, not
    the match's. 26 Oct 2026, Douglas: nothing on the Daily List that is not
    being played that day, so such a row never pins, whatever its flags."""
    if m.get("timeTbc"): return True
    t = m.get("time")
    if not t or not m.get("date"): return False
    start = parse_utc(f"{m['date']}T{t}:00Z")
    if not start: return False
    ny = start.astimezone(NY)
    return ny.hour == 0 and ny.minute == 0


def tennis_item(m):
    if not m.get("date") or unconfirmed_day(m): return None
    t = m.get("time")
    start = parse_utc(f"{m['date']}T{t}:00Z") if t else parse_utc(f"{m['date']}T00:00:00Z")
    if not start: return None
    pa = (m.get("p") or {}).get("a")
    return {"sport": "tennis", "key": f"t|{m.get('id') or ''}|{m['date']}|{m['playerA']}|{m['playerB']}",
            "id": m.get("id"), "start": start.strftime("%Y-%m-%dT%H:%M:%SZ"), "timed": bool(t), "date": m["date"],
            "comp": f"{m.get('tour', '')} · {m.get('tournament') or ''}{' · ' + m['round'] if m.get('round') else ''}",
            "chip": m.get("tour"), "home": m["playerA"], "away": m["playerB"],
            "side": "h" if m.get("pick") == m["playerA"] else "a", "pick": m.get("pick"),
            "pHome": pa, "confidence": m.get("confidence"), "tier": m.get("tier"), "accuracy": m.get("accuracy"),
            "list": bool(m.get("list")), "reserve": bool(m.get("reserve")), **{k: m[k] for k in ("why", "doubt") if m.get(k)}, "published": m.get("published")}


def sport_item(g):
    start = parse_utc(g.get("when"))
    if not start: return None
    return {"sport": g.get("sport"), "key": f"s|{g.get('id') or ''}|{g.get('home')}|{g.get('away')}",
            "id": g.get("id"), "start": start.strftime("%Y-%m-%dT%H:%M:%SZ"), "timed": True,
            "date": start.date().isoformat(), "comp": g.get("label") or g.get("sport"), "chip": g.get("label"),
            "home": g.get("home"), "away": g.get("away"),
            "side": "h" if g.get("pick") == g.get("home") else "a", "pick": g.get("pick"),
            "pHome": g.get("pHome"), "confidence": g.get("confidence"), "tier": g.get("tier"),
            "accuracy": g.get("accuracy"), "list": bool(g.get("list")), "reserve": bool(g.get("reserve")), **({"why": g["why"]} if g.get("why") else {}),
            # 9 Dec 2026: a row the learning loop re-rated keeps the model's own call and what moved it
            **{k: g[k] for k in ("model", "rated", "doubt") if g.get(k)},
            # 10 Nov 2026: the ESPN feed, so the page can read a started pick's live score
            "feed": g.get("feed"),
            # 30 Dec 2026: read from the full row, as the slim copy a past day keeps has no line or venue
            **({"ctier": college_tier(g)} if college_tier(g) else {}),
            "published": g.get("published")}


ROUND_DAYS = 3   # a pair's copies this close are one fixture moved off its round date (22 Nov 2026)


def pinned(day, archives, now, every=False, dropped=None):
    """The day's list and reserve: per game, the latest price published before its start.
    `every` (scale.py, 15 Nov 2026) keeps the games on neither as well.

    archives: iterable of (kind, entry). Prices with no `published` are legacy
    and cannot be shown to predate the start, so they are skipped, as score.py
    and score_tennis.py skip them.
    """
    leagues = _leagues() if any(k == "football" for k, _ in archives) else {}
    best, latest = {}, {}
    for kind, g in archives:
        try:
            it = {"football": lambda: football_item(g, leagues), "tennis": lambda: tennis_item(g),
                  "sport": lambda: sport_item(g)}[kind]()
        except Exception:
            it = None
        if not it: continue
        start, pub = parse_utc(it["start"]), parse_utc(it.get("published"))
        if not pub or pub >= start: continue
        # 10 Nov 2026: the newest pre-start copy of each game, whatever its day.
        # ESPN first lists some US games at a stand-in midnight Eastern and
        # moves them later (Texas Southern v College of Biblical Studies:
        # 10 Nov 05:00 UK in the 4-5 Nov builds, 11 Nov 00:00 from 6 Nov), and
        # the old copy kept a ghost pin on the old day reading "Result due".
        lp = latest.get(it["key"])
        if lp is None or pub > parse_utc(lp["published"]):
            latest[it["key"]] = it
        if uk_day(start) != day: continue
        prev = best.get(it["key"])
        if prev is None or pub > parse_utc(prev["published"]):
            best[it["key"]] = it
    # a game whose newest start is on another day is that day's, not this one's
    best = {k: v for k, v in best.items() if uk_day(parse_utc(latest[k]["start"])) == day}
    # 22 Nov 2026, Douglas: "Some games listed on Sunday were actually Saturday
    # games". A football key carries the archive's date, so a copy written
    # under a round's nominal date (La Liga and the Süper Lig before 19 Nov:
    # the Sunday, no time) and the later copy on the real day were two games,
    # and the old one showed on Sunday. A football copy is that fixture's only
    # when no newer pre-start copy of the same pair within ROUND_DAYS sits on
    # another day (a rematch weeks later is another fixture).
    fx = {}
    for it in latest.values():
        if it["sport"] == "football":
            fx.setdefault((it.get("league"), it["home"], it["away"]), []).append(it)
    def ghost(it):
        if it["sport"] != "football": return False
        d = datetime.fromisoformat(it["date"]).date()
        for o in fx.get((it.get("league"), it["home"], it["away"]), []):
            if o is it or o["key"] == it["key"]: continue
            if abs((datetime.fromisoformat(o["date"]).date() - d).days) > ROUND_DAYS: continue
            if parse_utc(o["published"]) > parse_utc(it["published"]) and uk_day(parse_utc(o["start"])) != day:
                return True
        return False
    best = {k: v for k, v in best.items() if not ghost(v)}
    # 30 Nov 2026: a best-of-three game 3 the build dropped once the series
    # ended 2-0 (build.decided_series); its earlier copies stay unpinned
    gone = series_over() if dropped is None else set(dropped)
    best = {k: v for k, v in best.items() if k not in gone}
    out = [it for it in best.values() if every or it["list"] or it["reserve"]]
    for it in out:
        it["started"] = parse_utc(it["start"]) <= now
    return out


def attach_results(items, record, trec, srec):
    fb = {}
    for d in (record or {}).get("days") or []:
        for g in d.get("games") or []:
            fb[(d["date"], g.get("league"), g.get("home"), g.get("away"))] = g
    tn, tn2 = {}, {}
    for g in (trec or {}).get("graded") or []:
        if g.get("key"): tn[str(g["key"])] = g
        tn2[(g.get("date"), g.get("playerA"), g.get("playerB"))] = g
    sp, sp2 = {}, {}
    for d in (srec or {}).get("days") or []:
        for g in d.get("games") or []:
            if g.get("id"): sp[str(g["id"])] = g
            sp2[(g.get("home"), g.get("away"), (g.get("when") or "")[:10])] = g
    for it in items:
        res = None
        if it["sport"] == "football":
            g = fb.get((it["date"], it.get("league"), it["home"], it["away"]))
            if g and g.get("result"):
                # strict: the pick landed ("won", 25 Oct 2026); an older record
                # row has only "ok", which also counted a draw scoreline read
                won = g["won"] if g.get("won") is not None else bool(g.get("ok")) and not g.get("drawRead")
                res = {"ok": bool(won), "void": False, "score": f"{g['result'][0]}-{g['result'][1]}"}
        elif it["sport"] == "tennis":
            g = tn.get(str(it.get("id"))) or tn2.get((it["date"], it["home"], it["away"]))
            if g:
                res = {"ok": None if g.get("void") else bool(g.get("ok")), "void": bool(g.get("void")),
                       "winner": g.get("winner"), "note": g.get("note")}
        else:
            g = sp.get(str(it.get("id"))) or sp2.get((it["home"], it["away"], it["start"][:10]))
            if g and (g.get("ok") is not None or g.get("void")):
                # a void row (not played, or a tie) is only in sports-graded.json, which
                # back_days reads (3 Dec 2026); sports-record.json's day rows carry none
                sc = g.get("score")
                res = {"ok": None if g.get("void") else bool(g.get("ok")), "void": bool(g.get("void")),
                       "score": f"{sc[0]}-{sc[1]}" if isinstance(sc, list) and len(sc) == 2 else None,
                       "winner": g.get("winner")}
        it["result"] = res
        it["status"] = ("void" if res["void"] else "won" if res["ok"] else "lost") if res else \
                       ("started" if it["started"] else "upcoming")
    return items


PLAYED_KEEP = ("sport", "id", "league", "start", "timed", "date", "comp", "chip", "home", "away", "side", "pick", "p",
               "pHome", "confidence", "tier", "accuracy", "list", "reserve", "feed", "status", "result",
               "model", "rated", "doubt", "od")
PLAYED_DAYS = 2     # today and the UK day before (21 Nov 2026: at midnight "today" empties)


def played_today(day, archives, now, records, here=HERE, days=PLAYED_DAYS, prices=None):
    """Every game of the UK day, and of the day before, that has started, every
    sport, list or not, at its last pre-start price and with its result once
    graded (20 Nov 2026, Douglas: "earlier games from this afternoon show
    nothing"; 21 Nov: "develop this across the whole website"). data.json
    drops a game at its start, so without this a sport's tab lost the day's
    games entirely; the tabs and Starred draw these. Each row carries its UK
    day as "day"."""
    out = []
    d0 = datetime.fromisoformat(day).date()
    for k in range(days):
        dk = (d0 - timedelta(days=k)).isoformat()
        try:
            arch = archives if k == 0 else read_archives(dk, here)
            items = [i for i in pinned(dk, arch, now, every=True) if i["started"]]
            attach_results(items, *records)
            attach_prices(items, prices or {})
        except Exception as e:      # an odd old archive never stops today's page
            print(f"day list: played {dk} skipped ({e})", file=sys.stderr); continue
        items.sort(key=lambda i: i["start"])
        out += [dict({f: i[f] for f in PLAYED_KEEP if i.get(f) is not None}, day=dk) for i in items]
    return out


# 3 Dec 2026 (Douglas, on the Football tab: "I want to be able to search
# previous days of all sports ... Why can't I view past today? ... I want to be
# able to do that with every sport tab"). The sport tabs reached back one day
# (`played`, above) because every started game of a day is a few hundred rows:
# a Saturday is 380 KB, too much to send with the first paint for every day
# behind. So each day behind is its own file, days/<UK day>.js, fetched by the
# page only when that day is opened (index.html `loadDay`), with a small index
# in daylist.js (`back`) so the day ribbon knows which days each tab has and
# how they went. The same rows as `played` (every started game, every sport,
# at its last pre-start price, with its result), plus the ledger price `px`.
# Results come from the full graded files, as the page's record files keep
# only their last 14 days of rows. A read of the archive and the record:
# nothing is priced or graded here.
BACK_DAYS = 28
BACK_KEEP = PLAYED_KEEP + ("px", "ctier", "why")     # `od` is in PLAYED_KEEP


def full_records(here=HERE):
    """(football, tennis, sports) records in attach_results' shape, reaching
    back as far as anything was graded: record-graded.json by date (record.json
    when it is missing), tennis-record.json (its `graded` is already whole) and
    sports-graded.json (void picks included; sports-record.json when missing)."""
    fb = (_load(os.path.join(here, "record-graded.json"), {}) or {}).get("graded")
    if fb:
        days = {}
        for g in fb:
            days.setdefault(g.get("date"), []).append(g)
        rec = {"days": [{"date": d, "games": gs} for d, gs in days.items()]}
    else:
        rec = _load(os.path.join(here, "record.json"), {})
    sg = (_load(os.path.join(here, "sports-graded.json"), {}) or {}).get("graded")
    srec = {"days": [{"games": sg}]} if sg else _load(os.path.join(here, "sports-record.json"), {})
    return rec, _load(os.path.join(here, "tennis-record.json"), {}), srec


def back_days(day, now, here=HERE, n=BACK_DAYS, records=None, prices=None):
    """{UK day: rows} for the n days before `day`: every game that started that
    day, every sport, oldest start first. A day with nothing is left out, and a
    day whose archive cannot be read never stops the rest."""
    records = records or full_records(here)
    prices = ledger_prices(here) if prices is None else prices
    d0, out = datetime.fromisoformat(day).date(), {}
    for k in range(1, n + 1):
        dk = (d0 - timedelta(days=k)).isoformat()
        try:
            items = [i for i in pinned(dk, read_archives(dk, here), now, every=True) if i["started"]]
            attach_results(items, *records)
            attach_prices(items, prices)
        except Exception as e:
            print(f"day list: back {dk} skipped ({e})", file=sys.stderr); continue
        if not items: continue
        items.sort(key=lambda i: i["start"])
        out[dk] = [dict({f: i[f] for f in BACK_KEEP if i.get(f) is not None}, day=dk) for i in items]
    return out


# 30 Dec 2026 (Douglas, on At a glance: "I need the graph to mirror exactly what
# was shown on the day"): on its day the Daily List leaves off a college
# basketball pick priced under 1.05 or with no price, and one tiered Leave out,
# list or reserve (index.html listCollect, resAny). A past day carried the flags
# alone, so 29 Dec drew 21 list picks where the page had shown 2. These are the
# picks left off, by the same rule at the last price before the start. The
# flags, the grades and every record are unchanged.
LIST_PRICE_MIN = {"ncaab": 1.05}      # index.html listPriceMin, mailer.LIST_PRICE_MIN


def left_off(it):
    if it.get("ctier") == "leave": return True
    floor = LIST_PRICE_MIN.get(it.get("sport"))
    if floor and it.get("why") == "unpriced": return True     # 30 Dec 2026: 80%+ with the model, no price (agree.py)
    return bool(it.get("list") and floor and (it.get("px") or 0) < floor)


# 30 Dec 2026 (Douglas, shown that the headline counted 527 list picks the page
# had left off, 518 of them won: "Yes always be true"): every list and reserve
# record the page quotes counts only what it showed, by the rule of the day.
OFF_FROM = "2026-11-11"         # the price floor's first day on the page
LEAVE_FROM = "2026-11-23"       # Leave out's


def was_left_off(g, prices):
    """True when a graded sports row was left off the page on its own day."""
    floor, start = LIST_PRICE_MIN.get(g.get("sport")), parse_utc(g.get("when") or g.get("start"))
    if not floor or not start: return False
    day = uk_day(start)
    if g.get("why") == "unpriced" and not g.get("list"): return True
    if day >= LEAVE_FROM and college_tier(g) == "leave": return True
    if day < OFF_FROM or not g.get("list"): return False
    px = price_of({"sport": g["sport"], "home": g.get("home"), "away": g.get("away"), "pick": g.get("pick"),
                   "start": start.strftime("%Y-%m-%dT%H:%M:%SZ")}, prices)
    return (px or 0) < floor


def off_list(days):
    """{UK day: ["sport|home|away"]}: list and reserve picks the day's page left off."""
    out = {}
    for day, rows in days.items():
        ks = sorted(f"{i['sport']}|{i['home']}|{i['away']}".lower() for i in rows
                    if (i.get("list") or i.get("reserve")) and left_off(i))
        if ks: out[day] = ks
    return out


def back_index(back):
    """{UK day: {sport: [games, won, lost]}}: what the ribbon shows for a day
    it has not fetched."""
    out = {}
    for dk, rows in back.items():
        day = out.setdefault(dk, {})
        for r in rows:
            t = day.setdefault(r["sport"], [0, 0, 0])
            t[0] += 1
            if r.get("status") == "won": t[1] += 1
            elif r.get("status") == "lost": t[2] += 1
    return out


# How it went lists every graded game of its last 14 days from the record files,
# which carry no price: this is theirs, fetched with them (days/ because the
# deploy publishes that folder whole).
ODDS_DAYS = 18


def write_odds(day, here=HERE, prices=None, n=ODDS_DAYS):
    """days/odds.js: {sport|home|away: [[start, pick, odds]]} for the games of
    the last n days."""
    prices = ledger_prices(here) if prices is None else prices
    lo = (datetime.fromisoformat(day).date() - timedelta(days=n)).isoformat()
    out = {}
    for (sport, home, away), xs in prices.items():
        keep = [[s, p, od] for s, p, _, od in xs if lo <= s[:10] <= day]
        if keep: out[f"{sport}|{home}|{away}"] = keep
    os.makedirs(os.path.join(here, "days"), exist_ok=True)
    with open(os.path.join(here, "days", "odds.js"), "w") as f:
        f.write("window.__PAST_ODDS__=" + json.dumps(out, separators=(",", ":")) + ";")
    return len(out)


def write_back(back, here=HERE):
    """days/<day>.js for each day, and nothing else left in days/."""
    folder = os.path.join(here, "days")
    os.makedirs(folder, exist_ok=True)
    for path in glob.glob(os.path.join(folder, "*.js")):
        if os.path.basename(path)[:-3] not in back: os.remove(path)
    for dk, rows in back.items():
        with open(os.path.join(folder, dk + ".js"), "w") as f:
            f.write(f'(window.__DAYS__=window.__DAYS__||{{}})["{dk}"]=' + json.dumps(rows, separators=(",", ":")) + ";")


SITE = "https://sportsalmanac.bet/"
PREV_TRIES = 3
PREV_PAUSE = 1.5


def previous_full(day, fetch=True):
    """{key: full} from the daylist the site last published for this day.

    A football row's detail (team sheets, form, links) comes from data.json,
    and data.json drops a game once it has started. Every build before the
    start carries the full object forward here, so a started pick keeps the
    same click-through as an upcoming one (6 Oct 2026)."""
    if not fetch: return {}
    import time
    import urllib.error
    import urllib.request
    d = None
    err = None
    # A blip used to return {} silently, so every started pick lost its detail
    # for the build (data.json has dropped it). Retry transient failures with
    # backoff; a 4xx other than 429 is an answer and is not retried. A failure
    # is named in the build log, never swallowed (Rule 9).
    for attempt in range(PREV_TRIES):
        try:
            with urllib.request.urlopen(SITE + "daylist.json", timeout=30) as r: d = json.load(r)
            err = None
            break
        except urllib.error.HTTPError as e:
            err = e
            if 400 <= e.code < 500 and e.code != 429: break
        except Exception as e:
            err = e
        if attempt + 1 < PREV_TRIES: time.sleep(PREV_PAUSE * (2 ** attempt))
    if err is not None or not isinstance(d, dict):
        print(f"WARNING: previous daylist unreadable ({type(err).__name__ if err else 'not an object'}: {err}); "
              "started picks carry no detail forward this build", file=sys.stderr)
        return {}
    if d.get("date") != day: return {}
    return {it["key"]: it["full"] for it in (d.get("list") or []) + (d.get("reserve") or []) if it.get("full")}


def attach_full(items, archives, data, prev):
    """Each item's full object, in the shape the page's own rows take:
    football the data.json game, tennis the tennis-data.js match, other sports
    the sports-data.js game. Archived entries already are that shape for tennis
    and the other sports; football needs data.json or the carried copy."""
    fb = {}
    for day in (data or {}).get("days") or []:
        for g in day.get("games") or []:
            try: fb[f"f|{g['league']}|{g['date']}|{g['home']['name']}|{g['away']['name']}"] = g
            except Exception: pass
    raw = {}
    for kind, g in archives:
        if kind == "tennis": raw[f"t|{g.get('id') or ''}|{g.get('date')}|{g.get('playerA')}|{g.get('playerB')}"] = g
        elif kind == "sport": raw[f"s|{g.get('id') or ''}|{g.get('home')}|{g.get('away')}"] = g
    for it in items:
        full = fb.get(it["key"]) if it["sport"] == "football" else raw.get(it["key"])
        if full is not None and it["sport"] != "football":
            full = {k: v for k, v in full.items() if k != "published"}
        it["full"] = full or prev.get(it["key"])


def read_archives(day, here=HERE):
    d0 = datetime.fromisoformat(day).date()
    names = {(d0 - timedelta(days=i)).isoformat() for i in range(LOOKBACK)}
    out = []
    for kind, folder in (("football", "predictions"), ("tennis", "predictions-tennis"), ("sport", "predictions-sports")):
        for path in sorted(glob.glob(os.path.join(here, folder, "*.json"))):
            if os.path.basename(path)[:-5] not in names: continue
            for g in _load(path, []) or []:
                out.append((kind, g))
    return out


def _load_js(path):
    try:
        t = open(path).read()
        return json.loads(t[t.index("{"):t.rindex("}") + 1])
    except Exception:
        return None


STALE_H = 12      # a feed not rebuilt for this long is a gap, not a quiet day


def coverage(day, archives, here=HERE, now=None):
    """What the day's list was chosen from (7 Oct 2026, Douglas: every day the
    list must be drawn from the whole day's data, all leagues, cups and
    friendlies, every sport). Every game priced for the UK day, per sport:
    how many, in how many competitions, how many on the list and reserve, and,
    for football, why each of the rest is off it (build.list_reason). Gaps are
    data the board did not get: a feed not rebuilt, API-Football days not
    fetched or its allowance gone."""
    now = now or datetime.now(timezone.utc)
    leagues = _leagues()
    sp_doc = _load_js(os.path.join(here, "sports-data.js")) or {}
    sp_cfg = sp_doc.get("sports") or {}
    t_off = ((_load_js(os.path.join(here, "tennis-data.js")) or {}).get("list") or {}).get("off")
    seen = {}
    for kind, g in archives:
        try:
            it = {"football": lambda: football_item(g, leagues), "tennis": lambda: tennis_item(g),
                  "sport": lambda: sport_item(g)}[kind]()
        except Exception:
            it = None
        if not it or uk_day(parse_utc(it["start"])) != day: continue
        prev = seen.get(it["key"])
        pub, ppub = parse_utc(it.get("published")), parse_utc((prev or {}).get("published"))
        if prev is None or (pub and (not ppub or pub > ppub)):
            seen[it["key"]] = it
    out = {}
    for it in seen.values():
        k = it["sport"]
        c = out.setdefault(k, {"games": 0, "comps": set(), "list": 0, "reserve": 0, "why": {}})
        c["games"] += 1
        c["comps"].add(it.get("league") or (it.get("comp") or "").split(" · ")[1 if k == "tennis" else 0])
        c["list"] += it["list"]; c["reserve"] += it["reserve"] and not it["list"]
        if not it["list"]:
            if k == "football":
                why = it.get("why") or "older"
            elif k == "tennis":
                why = it.get("why") or ("boardOnly" if t_off else "below" if (it.get("confidence") or 0) < (AG.MODEL_MIN if AG.ON else 0.85) else "rule")
            else:
                bar = (sp_cfg.get(k) or {}).get("listMin")
                why = it.get("why") or ("boardOnly" if bar is None else "below" if (it.get("confidence") or 0) < (AG.MODEL_MIN if AG.ON else bar) else "rule")
            c["why"][why] = c["why"].get(why, 0) + 1
    for c in out.values():
        c["comps"] = len(c["comps"])
    gaps = []
    data = _load(os.path.join(here, "data.json"), {}) or {}
    for label, doc in (("football", data), ("tennis", _load_js(os.path.join(here, "tennis-data.js"))),
                       ("other sports", sp_doc)):
        gen = parse_utc(((doc or {}).get("generated") or "") + ("" if (doc or {}).get("generated", "").endswith("Z") else "Z")) \
            if doc and doc.get("generated") else None
        if not gen:
            gaps.append(f"{label}: no board file")
        elif (now - gen).total_seconds() > STALE_H * 3600:
            gaps.append(f"{label}: board last rebuilt {gen.strftime('%d %b %H:%M')} UTC")
    af = (data.get("health") or {}).get("apiFootball") or {}
    miss = [d for d in af.get("daysMissing") or [] if d >= (datetime.fromisoformat(day).date() - timedelta(days=1)).isoformat()]
    # 1 Dec 2026: a lapsed or inactive plan is named, not left to read as a
    # busy day (build.py writes planWarnings from sources.af_plan_warnings).
    for w in af.get("planWarnings") or []:
        gaps.append(f"football: {w}")
    if miss:
        gaps.append(f"football: API-Football fixtures not fetched for {', '.join(miss[:4])}"
                    + (f" and {len(miss) - 4} more days" if len(miss) > 4 else ""))
    elif af.get("spent") and not af.get("calls") and not af.get("planWarnings"):
        gaps.append("football: API-Football allowance used up; the board used the last copy it had")
    return {"sports": out, "gaps": gaps}


def tested(it):
    a = it.get("accuracy") or {}
    return a.get("cumHit") or a.get("hit") or 0


def strength(it):
    """Strongest first: confidence, then the tested rate. The same key as
    index.html's byStrength. Until 28 Oct 2026 the tested rate came first,
    which ranked band tables from different families (core leagues, wider
    leagues, each sport) against each other and was not monotone on the live
    record (claude/daily-list-order-review-2026-10-28.md); confidence was."""
    return (-(it.get("confidence") or 0), -tested(it))


GROUP_A_MIN = 0.85   # Group A: the strongest five at this level or better, no padding (index.html GROUP_A_MIN)


def groups(lst):
    """Group A and Group B of a day's list in strongest order: A is up to five
    picks at GROUP_A_MIN or better, B the next five."""
    n_a = min(5, sum(1 for i in lst if (i.get("confidence") or 0) >= GROUP_A_MIN))
    return lst[:n_a], lst[n_a:n_a + 5]


PAST_DAYS = 7         # 12 Nov 2026 (Douglas): At a glance scrolls back a week
PX_NEAR_DAYS = 2      # a ledger price joins a pick whose start is within this many days


# 28 Nov 2026 (Douglas, on the Prime filter: "on all previous days too"): the
# page holds prices for today and yesterday only (groupings-data.js), so a
# filter that reads a pick's price had nothing to read on the days behind.
# Each pinned and past pick now carries `px`, its pre-start price on the
# results ledger, read as the page reads a price: William Hill, else the
# bookmakers' average, from the last read before the start, else the first.
# Display only; nothing is graded or ranked from it.
def ledger_prices(here=HERE):
    """{(sport, home, away): [(start, pick, price)]} from results-ledger.json.gz;
    {} when the file is missing or unreadable."""
    import gzip
    try:
        with gzip.open(os.path.join(here, "results-ledger.json.gz"), "rt", encoding="utf-8") as f:
            rows = json.load(f).get("rows") or []
    except (OSError, ValueError):
        return {}
    out = {}
    for r in rows:
        if r.get("duplicate") or r.get("movedTo"): continue
        px = read = None
        for k in ("last", "first"):
            p = r.get(k)
            if isinstance(p, dict) and (p.get("h") or p.get("o")):
                px, read = p.get("h") or p["o"], p; break
        try: px = float(px)
        except (TypeError, ValueError): continue
        if px < 1: continue
        key = (r.get("sport"), str(r.get("home") or "").lower(), str(r.get("away") or "").lower())
        out.setdefault(key, []).append((r.get("start") or "", r.get("pick"), px, odds_of(r, read)))
    return out


def odds_of(r, read):
    """What a finished game's row shows of its price (26 Dec 2026, Douglas: "I
    need to see the odds that were recorded for all fixtures that have
    completed"): William Hill's and the average at the last read before the
    start, the best and its book, when it was read, and the first average."""
    out = {k: read[k] for k in ("h", "o", "b", "bb", "t") if read.get(k)}
    first = r.get("first")
    if isinstance(first, dict) and first is not read and first.get("o"): out["f"] = first["o"]
    return out


def _nearest(item, prices):
    """The ledger's price for this pick: the same sport, pair and picked side,
    the copy starting nearest the item's start and within PX_NEAR_DAYS (a
    rematch days later is another game). None when there is none."""
    xs = prices.get((item.get("sport"), str(item.get("home") or "").lower(), str(item.get("away") or "").lower()))
    if not xs: return None
    t, best = parse_utc(item.get("start")), None
    for start, pick, px, *od in xs:
        if pick != item.get("pick"): continue
        s = parse_utc(start)
        if not (s and t): continue
        gap = abs((s - t).total_seconds())
        if gap <= PX_NEAR_DAYS * 86400 and (best is None or gap < best[0]): best = (gap, px, od[0] if od else None)
    return best


def price_of(item, prices):
    """_nearest's price alone."""
    best = _nearest(item, prices)
    return best[1] if best else None


def attach_prices(items, prices):
    for i in items:
        near = _nearest(i, prices) if prices else None
        if near:
            i["px"] = near[1]
            if near[2]: i["od"] = near[2]
    return items


def past_days(now, here=HERE, records=None, n=PAST_DAYS, prices=None):
    """The last n UK days' Daily Lists, oldest first, as they stood before each
    game started, with each pick's result: what At a glance draws for the days
    behind today. The same membership and results as today's pin; list picks
    and, apart, the reserve (since 27 Nov 2026), the fields the glance reads."""
    records = records or tuple(_load(os.path.join(here, f), {}) for f in ("record.json", "tennis-record.json", "sports-record.json"))
    today = datetime.fromisoformat(uk_day(now)).date()
    keep = ("sport", "start", "date", "comp", "chip", "home", "away", "pick", "confidence", "tier", "status")
    slim = lambda i: {**{f: i.get(f) for f in keep}, **{f: i[f] for f in ("px", "od", "league") if i.get(f)}}
    prices = ledger_prices(here) if prices is None else prices
    out = []
    for k in range(n, 0, -1):
        day = (today - timedelta(days=k)).isoformat()
        try:
            items = [i for i in pinned(day, read_archives(day, here), now) if i["list"] or i["reserve"]]
            attach_results(items, *records)
            attach_prices(items, prices)
        except Exception as e:      # a bad old archive never stops today's list
            print(f"day list: {day} skipped ({e})", file=sys.stderr); continue
        items.sort(key=strength)
        # 27 Nov 2026 (Douglas: the Daily List "all together ... from 70% upwards", "retro implement
        # that as well"): the reserve too, kept apart so "list" stays the list (the emails read it)
        out.append({"date": day, "list": [slim(i) for i in items if i["list"]],
                    "reserve": [slim(i) for i in items if i["reserve"] and not i["list"]]})
    return out


# 27 Nov 2026 (Douglas: the Daily List "staggered by percentage banding"):
# each confidence band's record on the results ledger, so the page can show it
# on the band's header. "pick" is list and reserve together (the Daily List's
# rows), "every" adds the rest of the board (the sport tabs). A tally of
# published picks against their results, never a fit.
PAGE_BANDS = (("90", ("90-95", "95+")), ("85", ("85-90",)), ("80", ("80-85",)),
              ("75", ("75-80",)), ("70", ("70-75",)), ("60", ("62-70",)), ("0", ("0-62",)))


def band_records(here=HERE):
    import gzip
    try:
        with gzip.open(os.path.join(here, "results-ledger.json.gz"), "rt", encoding="utf-8") as f:
            summ = json.load(f).get("summary") or {}
    except (OSError, ValueError):
        return {}
    cells = {}
    for key, v in summ.items():
        sport, tier, band = (key.split("|") + ["", "", ""])[:3]
        cells.setdefault(sport, {}).setdefault(tier, {})[band] = v

    def merge(vs):
        vs = [v for v in vs if v and v.get("n")]
        n = sum(v["n"] for v in vs)
        if not n: return None
        priced = sum(v.get("priced") or 0 for v in vs)
        out = {"n": n, "won": sum(v["won"] for v in vs),
               "quoted": round(sum(v["quoted"] * v["n"] for v in vs) / n, 4), "priced": priced}
        if priced:
            out["ret"] = round(sum((v.get("ret") or 0) * (v.get("priced") or 0) for v in vs) / priced, 4)
        return out

    out = {"pick": {}, "every": {}}
    for sport, tiers in cells.items():
        for kind, tier_names in (("pick", ("list", "reserve")), ("every", ("list", "reserve", "board"))):
            row = {}
            for page_band, ledger_bands in PAGE_BANDS:
                m = merge([tiers.get(t, {}).get(b) for t in tier_names for b in ledger_bands])
                if m: row[page_band] = m
            if row: out[kind][sport] = row
    return out


# 26 Dec 2026 (Douglas: "With the recent change, can you update all historic data
# visualisation graphs"): the list's bars as the board files carry them today, so
# the page and the Analysis page can draw past days under today's bar. A pick is
# never regraded or given a new number: of the picks published on the list, these
# are the ones whose published number would still clear it.
def bar_now(here=HERE):
    fb = (_load(os.path.join(here, "data.json"), {}) or {}).get("list") or {}
    tn = (_load_js(os.path.join(here, "tennis-data.js")) or {}).get("list") or {}
    sp = (_load_js(os.path.join(here, "sports-data.js")) or {}).get("sports") or {}
    # 30 Dec 2026: today's rule is the model's 80%+ and the bookmakers' (agree.py);
    # `maxOdds` is their half as a price. The bars after it are the rule's if it is off.
    return {**({"from": AG.FROM, "model": AG.MODEL_MIN, "maxOdds": round(AG.MAX_ODDS, 4)} if AG.ON else {"from": "2026-12-26"}), "football": fb.get("min"), "footballShots": fb.get("minShots"), "shots": fb.get("shots") or [],
            "tennis": tn.get("min") or {}, "sports": {k: None if v.get("listOff") else v.get("listMin") for k, v in sp.items()}}


def bar_of(bars, sport, league=None, tour=None):
    """Today's bar for one pick; None when it is not known or the sport is off the list."""
    if sport == "football":
        return bars.get("footballShots") if league in (bars.get("shots") or ()) and bars.get("footballShots") else bars.get("football")
    if sport == "tennis": return (bars.get("tennis") or {}).get(str(tour or "").upper())
    return (bars.get("sports") or {}).get(sport)


def average_of(sport, g, prices):
    """The bookmakers' average price for a graded row's pick on the ledger, else
    its William Hill price; None when it was never priced."""
    home, away = g.get("home") or g.get("playerA"), g.get("away") or g.get("playerB")
    pick = {"h": home, "a": away}.get(g.get("pick"), g.get("pick"))
    start = g.get("kickoff") or g.get("when") or g.get("start") or (f"{g['date']}T12:00:00Z" if g.get("date") else None)
    near = _nearest({"sport": sport, "home": home, "away": away, "pick": pick, "start": start}, prices)
    return ((near[2] or {}).get("o") or near[1]) if near else None


def bar_record(bars, here=HERE, prices=None):
    """Every graded Daily List pick the page showed: {"was": all of them, "now":
    the picks shown, list or reserve, that meet today's rule (agree.py)}, each {n, won, quoted}, whole and by sport;
    "reserve" the reserve's own {"all": ...}. With no ledger read there is no
    price to judge by, so nothing is left out for its price (`shown` False)."""
    prices = ledger_prices(here) if prices is None else prices
    rows = [("football", g, g.get("won")) for g in (_load(os.path.join(here, "record-graded.json"), {}) or {}).get("graded") or []]
    rows += [("tennis", g, g.get("ok")) for g in (_load(os.path.join(here, "tennis-record.json"), {}) or {}).get("graded") or []]
    rows += [(g.get("sport"), g, g.get("ok")) for g in (_load(os.path.join(here, "sports-graded.json"), {}) or {}).get("graded") or []]
    out = {"was": {}, "now": {}, "reserve": {}}
    def add(k, key, won, c):
        t = out[k].setdefault(key, {"n": 0, "won": 0, "quoted": 0.0})
        t["n"] += 1; t["won"] += bool(won); t["quoted"] += c
    for sport, g, won in rows:
        c = g.get("confidence")
        if not (g.get("list") or g.get("reserve")) or g.get("void") or not c: continue
        if prices and was_left_off(g, prices): continue
        if AG.ON:       # the picks shown, list or reserve, that meet today's rule
            own = (AG.model_conf(g) or c) if sport == "football" else c      # the list rule's own half, as each pipeline sets it
            on = own >= AG.MODEL_MIN and AG.now_list(sport, c, average_of(sport, g, prices))
        else:
            bar = bar_of(bars, sport, g.get("league"), g.get("tour"))
            on = bool(g.get("list")) and bar is not None and c >= bar
        if on:
            for key in ("all", sport): add("now", key, won, c)
        if g.get("list"):
            for key in ("all", sport): add("was", key, won, c)
        else: add("reserve", "all", won, c)
    for d in out.values():
        for t in d.values(): t["quoted"] = round(t["quoted"] / t["n"], 4)
    out["shown"] = bool(prices)
    return out


def build(now=None, here=HERE, fetch=True):
    now = now or datetime.now(timezone.utc)
    day = uk_day(now)
    archives = read_archives(day, here)
    items = pinned(day, archives, now)
    attach_full(items, archives, _load(os.path.join(here, "data.json"), {}), previous_full(day, fetch))
    records = tuple(_load(os.path.join(here, f), {}) for f in ("record.json", "tennis-record.json", "sports-record.json"))
    attach_results(items, *records)
    prices, bars = ledger_prices(here), bar_now(here)
    attach_prices(items, prices)     # 28 Nov 2026: each pick's pre-start price (`px`), for the Prime filter
    items.sort(key=strength)
    for it in items: it.pop("published", None)
    lst, res = [i for i in items if i["list"]], [i for i in items if i["reserve"]]
    count = lambda xs, s: sum(1 for i in xs if i["status"] == s)
    summary = {k: {"n": len(xs), "won": count(xs, "won"), "lost": count(xs, "lost"), "void": count(xs, "void"),
                   "started": count(xs, "started"), "upcoming": count(xs, "upcoming")}
               for k, xs in (("list", lst), ("reserve", res), *zip(("groupA", "groupB"), groups(lst)))}
    # 24 Nov 2026: the next UK day's list picks starting before 07:00 UK, for
    # the morning email's 07:00-to-07:00 window (mailer.window); the page ignores it.
    nxt = (datetime.fromisoformat(day).date() + timedelta(days=1)).isoformat()
    cut = datetime.fromisoformat(nxt + "T07:00:00").replace(tzinfo=UK)
    early = [i for i in pinned(nxt, archives, now) if i["list"] and parse_utc(i["start"]) < cut]
    attach_full(early, archives, _load(os.path.join(here, "data.json"), {}), {})
    for it in early: it.pop("published", None)
    return {"date": day, "generated": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "summary": summary, "early": early,
            "coverage": coverage(day, archives, here, now), "list": lst, "reserve": res,
            "past": past_days(now, here, records, prices=prices), "bands": band_records(here),
            "played": played_today(day, archives, now, records, here, prices=prices),
            "barNow": bars, "barRecord": bar_record(bars, here, prices)}


def main():
    d = build()
    # 3 Dec 2026: the days behind, one file each, and their index in the day list.
    # Allowed to fail: the tabs then reach back to yesterday, as before.
    try:
        back = back_days(d["date"], datetime.now(timezone.utc))
        write_back(back)
        d["back"] = back_index(back)
        if ledger_prices(): d["offList"] = off_list({**back, d["date"]: d["list"] + d["reserve"]})   # no ledger read: no price to judge by
        print(f"day list: recorded odds for {write_odds(d['date'])} finished games in days/odds.js")
        print(f"day list: {len(back)} days behind written to days/ ({sum(len(v) for v in back.values())} games)")
    except Exception as e:
        print(f"::warning::day list: days behind not written ({e})", file=sys.stderr)
    with open(os.path.join(HERE, "daylist.json"), "w") as f:
        json.dump(d, f, separators=(",", ":"))
    with open(os.path.join(HERE, "daylist.js"), "w") as f:
        f.write("window.__DAY_LIST__=" + json.dumps(d, separators=(",", ":")) + ";")
    s = d["summary"]
    print(f"day list {d['date']}: {s['list']['n']} list ({s['list']['won']} won, {s['list']['lost']} lost), "
          f"{s['reserve']['n']} reserve ({s['reserve']['won']} won, {s['reserve']['lost']} lost)")
    cv = d["coverage"]
    print("coverage: " + "; ".join(f"{k} {c['games']} games in {c['comps']} competitions, {c['list']} on the list"
                                   for k, c in sorted(cv["sports"].items())))
    for gap in cv["gaps"]:
        # a warning on the run page, so a thin day is seen, not just quiet
        print(f"::warning::coverage gap: {gap}")


if __name__ == "__main__":
    main()
