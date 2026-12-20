"""The context check on the Card's picks (11 Nov 2026).

Douglas, 11 Nov 2026: "the groups pick fixtures on statistical insight. But
with added human contextual review it does much better. I need the groups to
have the same contextual reading" and "I want this contextual review now.
But also just a better understanding of the numbers... goals and points and
other things."

Before a Card group is built, every pick that passes the Card's rule (the
model's own pick, groupings.model_fault) is read by Claude with live web
search: team news (injuries, suspensions, rotation before a bigger game),
the manager, what the game means to each side, travel and the season's
numbers (table position, points, goals for and against, home or away form,
the last five). Each pick gets a verdict with a one-line reason and its
sources:

  clear    nothing found that argues against the pick
  caution  something worth knowing that does not clearly lower its chance
  against  a concrete, sourced reason the pick is less likely than the
           model's number (a key absence, a rested side, nothing to play for)

Since 6 Dec 2026 (RULE 2, Douglas after Lens 0-1 Le Havre: "There should
have been more research behind the rating") the read commits to a call from
named flags (FLAGS, settle): banker (stored as clear), doubt (caution),
avoid (against), or unread when no news is found; every Daily List and
reserve pick a bookmaker prices is read too, and each pick is read again on
the day (REFRESH_CARD, REFRESH_LIST). claude/context-calls-2026-12-06.md.

An "against" pick is kept off the Card (groupings.card_fault, CARD_CONTEXT)
and a substitute takes its place; since 6 Dec 2026 a RULE 2 doubt is too
(off_slips, groupings.CARD_CONTEXT_DOUBT). Every verdict is archived with the pool
(`ctx`) and on the Card's legs, so the record can show whether "against"
picks really landed less often than the model said. It cannot be replayed
on past seasons: the news of those days is not available.

Prices never feed the model; the review sees the price only to know which
side is the favourite. Silent without ANTHROPIC_API_KEY. One review a pick a
day, a second within REFRESH_H hours of the start (line-ups and late news),
at most MAX_REVIEWS calls a build. Verdicts are kept in
groupings-archive/context-<date>.json (committed with the archive).
"""
import json, os, re, sys, urllib.error, urllib.request
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
ARCHIVE = os.path.join(HERE, "groupings-archive")
API = "https://api.anthropic.com/v1/messages"
MODEL = os.environ.get("CONTEXT_MODEL", "claude-sonnet-5-5")
# 12 Nov 2026 (Douglas: Daily List picks at 75%+ too, football first, then the
# most useful sports, inside the Max plan's monthly API credit, about $100):
# Sonnet where the news is richest and the judgement matters most, Haiku
# (about a third of the cost) for the rest; at most DAILY_READS a UK day,
# read in PRIORITY order (Card picks first, then by sport, then the strongest).
CHEAP_MODEL = os.environ.get("CONTEXT_CHEAP_MODEL", "claude-haiku-5-5")
RICH_SPORTS = {"football", "nba"}     # kept for the record: to 6 Dec 2026 these sports' list reads took MODEL
PRIORITY = ("football", "nba", "tennis", "ncaab", "rugby", "nrl", "nfl", "mlb", "nhl", "wnba", "cfb")
# 15 Nov 2026: 25 -> 8 with the Daily List reads switched off (groupings.CX_LIST_MIN), Douglas: the API
# allowance ran out, roll back what makes the calls. The Card reads a handful of picks a day.
# 6 Dec 2026: the same 8 a day, now counted in units of one full Card read (COST), so the Daily List's
# cheaper reads fit inside the allowance the Card already had (LIST_SHARE of it is theirs).
DAILY_READS = float(os.environ.get("CONTEXT_DAILY_READS", "8"))
LEDGER = "context-ledger.json"
MAX_REVIEWS = 16        # calls a build
MAX_SEARCHES = 5        # web searches a pick
LEAD_H = 30             # only picks starting within this many hours are read
LIST_LEAD_H = 14        # 6 Dec 2026: a list or reserve pick is first read on its day (the 07:40 UTC build reads an
                        # evening kick-off, the noon build the night's US games), so the day's share goes on
                        # the day's picks and the read has that morning's team news
VERDICTS = ("clear", "caution", "against")
SPORTS = {"football": "football (soccer)", "nba": "NBA basketball", "tennis": "tennis", "rugby": "rugby union",
          "nrl": "rugby league", "mlb": "baseball", "nhl": "ice hockey", "wnba": "WNBA basketball",
          "ncaab": "US college basketball", "nfl": "NFL", "cfb": "US college football"}

# 6 Dec 2026 (Douglas, after Lens 0-1 Le Havre lost him an eight-fold: "There
# should have been more research behind the rating that would suggest lens might
# not win", then "Yes build all"). The check had read Lens the night before and
# found the first-choice striker out, a Champions League game four days on, a
# side ninth in the table and a new manager on each bench, then answered
# "caution" and changed nothing; nine of that day's eleven reads were "caution".
# RULE 2 makes the read commit:
#   - the reply names which of FLAGS apply, each a concrete, sourced fact, and
#     the call follows from them (settle): none is a banker, one a doubt, two
#     or more (or one the reader calls decisive) an avoid. A doubt with no flag
#     is a banker and a banker with a flag is a doubt, so "caution" can no
#     longer be a hedge;
#   - a fixture with no news found is "unread", never a doubt;
#   - every Daily List and reserve pick a bookmaker prices is read as well as
#     the Card's (groupings.cx_wanted), on CHEAP_MODEL with fewer searches;
#   - a second read on the day, REFRESH hours before the start, for team news
#     (Baidoo's illness and Hazard left out were reported at 10:18 on the day).
# The stored verdict keeps its three old values (clear / caution / against) so
# the archive, the pool and the record read as before; `call` is the word the
# page shows and `rule` says which rubric made it. A verdict made under RULE 1
# is read again (due). claude/context-calls-2026-12-06.md.
RULE = 2
CALLS = {"banker": "clear", "doubt": "caution", "avoid": "against"}
CALL_OF = {v: k for k, v in CALLS.items()}
UNREAD = "unread"
FLAGS = {
    "absence": "the pick is missing its first-choice striker or top scorer, its goalkeeper, its captain or playmaker, "
               "or three or more regular starters (tennis: the player carries an injury or retired from their last match; "
               "basketball: a star or two starters are out). Count only an absence the side has not yet shown it can win "
               "without: not a player it has already won most of its last three or more games without, and not one "
               "listed only as doubtful or questionable",
    "rotation": "the pick has a bigger game within four days either side of this one (a European or cup tie, a derby, a "
                "final), or it is the second night of a back-to-back, so changes or tired legs are likely",
    "form": "the pick has won two or fewer of its last six games in all competitions, or has failed to win its last "
            "three at this venue",
    "standing": "this season's table does not back the pick: it sits in the bottom half, or no more than three places "
                "above the opponent",
    "manager": "either side has changed its manager or head coach within its last five games",
    "motive": "the pick has little to play for while the opponent has a lot (a relegation fight, a must-win, a cup "
              "priority), or the game is a dead rubber for the pick",
    "travel": "the pick has had a long journey, two days' rest or fewer, or faces altitude or severe weather",
    "other": "any other concrete, reported fact that makes the pick clearly less likely to win (name it in the reason)",
}
# Hours before the start a pick is read again. The Card keeps its line-up read
# at 3 hours; every pick gets one at 8, which the 05:15, 07:40, 12:00 and
# 17:00 UTC builds turn into "before Douglas bets" for a lunchtime, afternoon
# or evening start.
REFRESH_CARD = (8, 3)
REFRESH_LIST = (8,)
REFRESH_H = 3           # kept: the Card's line-up read (REFRESH_CARD's last)
# What a read costs, in units of one full Card read (MODEL, MAX_SEARCHES): a
# Card refresh takes three searches, a list read CHEAP_MODEL and three, a list
# refresh CHEAP_MODEL and two. Estimates from the models' list prices and the
# per-search fee, not measured: the Console's monthly limit is the hard stop.
COST = {("card", False): 1.0, ("card", True): 0.5, ("list", False): 0.3, ("list", True): 0.2}
SEARCHES = {("card", False): MAX_SEARCHES, ("card", True): 3, ("list", False): 3, ("list", True): 2}
LIST_SHARE = float(os.environ.get("CONTEXT_LIST_SHARE", "3"))   # of DAILY_READS, kept for list and reserve reads
LIST_KEY = "list"

# 6 Dec 2026 (Douglas, the same afternoon: "Can I have it for all list picks
# above 70%?"). Not on this key: a Saturday shows thirty to eighty such picks,
# each read twice, several times the monthly limit. So the reading moves to
# where it costs nothing: **the desk**, a scheduled Claude session on his plan
# (as the Card build sessions are) that runs tools/context_desk.py, reads each
# pick with web search under the same flags, and pushes its reads to the
# `context-desk` branch as desk/<UK day>.json. That branch is data only: no
# pull request, no merge, nothing on main touched, each commit [skip ci].
# The build fetches the day's file (desk_load), cleans and settles every read
# exactly as it does an API reply (read_of), and a desk read newer than the
# stored one takes its place (desk_read), so the API's reads become the
# backup: a pick the desk has read is not due. Keyed as the page keys a pick
# (page_key) and refused when the pick it names is not the leg's.
# claude/context-desk-2026-12-06.md.
DESK_URL = os.environ.get("CONTEXT_DESK_URL",
                          "https://raw.githubusercontent.com/douglasbakeronline/footyalmanac/context-desk/desk/{day}.json")
DESK_BRANCH = "context-desk"
DESK_MIN = 0.70          # the picks the desk reads: Daily List and reserve at this or better (groupings.cx_desk)
DESK_MAX_BYTES = 2_000_000
_DESK = {}


def key_of(l):
    return f"{l.get('event')}|{l.get('pick')}"


def path_of(date):
    return os.path.join(ARCHIVE, f"context-{date}.json")


def load(date):
    try:
        with open(path_of(date)) as f: return json.load(f)
    except Exception:
        return {}


def save(date, data):
    os.makedirs(ARCHIVE, exist_ok=True)
    with open(path_of(date), "w") as f: json.dump(data, f, indent=1, sort_keys=True)


def parse_when(s):
    try: return datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    except Exception: return None


def kind_of(l):
    """"card" for a pick the Card's rule admits, "list" for any other pick read."""
    return "card" if l.get("cxCard") else "list"


def cost_of(l, refresh):
    """What this read spends of DAILY_READS (COST)."""
    return COST[(kind_of(l), bool(refresh))]


def prompt(l, prev=None):
    """The question for one pick. `prev` is the earlier read of the same pick
    (a refresh): its findings are given, and only newer news is searched for."""
    sport = SPORTS.get(l.get("sport"), l.get("sport"))
    other = l.get("away") if l.get("pick") == l.get("home") else l.get("home")
    when = l.get("when") or l.get("date")
    price = f"{l['odds']:.2f}" if l.get("odds") and not l.get("est") else "not priced"
    flags = "\n".join(f'- "{k}": {v}.' for k, v in FLAGS.items())
    if prev:
        task = f"""An earlier check of this pick, made at {prev.get('at')} UTC, said "{prev.get('call') or prev.get('verdict')}": {prev.get('reason') or 'no reason kept'}
Team news it found: {prev.get('news') or 'none'}
Flags it raised: {", ".join(prev.get("flags") or []) or "none"}
Search the web now only for what is newer than that: confirmed line-ups, squad lists, late injuries, illness or suspensions, anything reported in the last 24 hours. Then answer again in full. An earlier flag stands unless a page you found now shows it no longer applies (the player is named in the line-up, the bigger game was moved): list such a flag under "cleared" and say why in the reason. List under "flags" every flag that applies now, earlier ones included."""
    else:
        task = """Search the web now for current information and read it as an experienced, sceptical bettor would:
1. Team news for both sides: injuries, suspensions, illness, players rested or likely rotated, confirmed line-ups if published. For tennis: fitness, retirements, schedule, surface.
2. Context: manager or coach changes, the next and last fixtures of each side, what the result means to each, travel, weather, off-field turmoil.
3. This season's numbers: league position and points, goals (or points) scored and conceded, home or away record as relevant, the last six results of each side."""
    return f"""You are checking one pick for a sports prediction site. A reader will decide whether to put it on an accumulator from what you say, so commit to a call: do not hedge.

Fixture: {l.get('event')} ({sport}, {l.get('comp') or ''}), starting {when} UTC.
The pick: {l.get('pick')} to win. Opponent: {other or 'see fixture'}.
The site's statistical model rates the pick at {round((l.get('pModel') or 0) * 100)} in 100. Bookmaker price for the pick: {price}.

{task}

Then check each of these flags, silently: do not write out your working. A flag applies only when a page you found states the fact; a feeling, a general risk or "anything can happen" is not a flag.
{flags}

The call follows from the flags:
- "banker": no flag applies. Say what you checked.
- "doubt": one flag applies. The pick may well win, but it does not belong on an accumulator.
- "avoid": two or more flags apply, or one is decisive on its own (a heavily changed side, several key players out).
- "unread": you could not find reliable current information about this fixture. Never guess.
Never invent facts: every claim must come from a page you found.

Answer with ONLY this JSON: no text before it, none after it, no notes on your searches:
{{"call": "banker" | "doubt" | "avoid" | "unread", "flags": ["absence", ...], {'"cleared": [], ' if prev else ''}"reason": "one plain sentence of 25 words or fewer that a reader takes in on a phone: the facts that decided it, with names, no percentages, no brackets, no source names", "numbers": "one or two sentences: position, points, goals for and against, last six, for both sides", "news": "one sentence: the team news that matters, or 'nothing significant'", "sources": [{{"title": "...", "url": "https://..."}}]}}"""


# The web search server tool's version string; CONTEXT_TOOL overrides it. A
# refused version is tried with the next, and the API's own words are logged.
TOOLS = tuple(t for t in (os.environ.get("CONTEXT_TOOL"), "web_search_20250305") if t)


def model_for(l):
    """MODEL for the Card's picks, CHEAP_MODEL for every other read (6 Dec
    2026: the flags make the call, so the cheaper model reads the list)."""
    return MODEL if l.get("cxCard") else CHEAP_MODEL


def priority(l):
    """Card picks first, then (6 Dec 2026) the nearest UK day's picks, Daily
    List picks before the reserve, then football, NBA, tennis, college
    basketball, the rest, the strongest first within each, then the earliest
    start."""
    sp = l.get("sport")
    return (0 if l.get("cxCard") else 1, "" if l.get("cxCard") else str(l.get("ukDate") or l.get("date") or ""),
            1 if l.get("reserve") and not l.get("list") else 0,
            PRIORITY.index(sp) if sp in PRIORITY else len(PRIORITY),
            -(l.get("pModel") or 0), l.get("when") or "9")


def ledger_load():
    try:
        with open(os.path.join(ARCHIVE, LEDGER)) as f: return json.load(f)
    except Exception:
        return {}


def ledger_save(led):
    os.makedirs(ARCHIVE, exist_ok=True)
    days = {k: v for k, v in led.items() if k[:1].isdigit()}
    keep = dict(sorted(days.items())[-14:])
    if led.get(PAUSE_KEY): keep[PAUSE_KEY] = led[PAUSE_KEY]
    if isinstance(led.get(LIST_KEY), dict):     # 6 Dec 2026: the list reads' share of each day
        keep[LIST_KEY] = {k: v for k, v in led[LIST_KEY].items() if k in keep}
    with open(os.path.join(ARCHIVE, LEDGER), "w") as f: json.dump(keep, f, indent=1, sort_keys=True)


def call(l, key, post=None, prev=None):
    last, model, i = None, model_for(l), 0
    effort = EFFORT.get(kind_of(l)) if model not in _NO_EFFORT else None
    while i < len(TOOLS):
        tool = TOOLS[i]
        body = {"model": model, "max_tokens": MAX_TOKENS,
                "tools": [{"type": tool, "name": "web_search", "max_uses": SEARCHES[(kind_of(l), bool(prev))]}],
                "messages": [{"role": "user", "content": prompt(l, prev)}]}
        if effort: body["output_config"] = {"effort": effort}
        if post: return post(body)
        req = urllib.request.Request(API, data=json.dumps(body).encode(), method="POST",
                                     headers={"x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                return json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            msg = e.read().decode(errors="replace")[:300]
            if e.code in (400, 402, 403, 429) and _LIMIT.search(msg):
                raise UsageLimit(msg)
            if e.code == 400 and effort and _EFFORT_ERR.search(msg):
                _NO_EFFORT.add(model); effort = None       # this model takes no such level: the same request without it
                continue
            last = RuntimeError(f"HTTP {e.code} with {tool}: {msg}")
            if e.code != 400: break
            i += 1
    raise last


# 14 Nov 2026: the API key reached its monthly usage limit at 00:2x UTC ("You
# have reached your specified API usage limits. You will regain access on
# 2026-12-01 at 00:00 UTC."), and every build after kept asking for every due
# pick, failing each one, with nothing on the page or in the nightly review
# to say the check had stopped. A usage-limit reply now pauses the check:
# the time it names (else PAUSE_DEFAULT_H from now) goes in the ledger as
# PAUSE_KEY, one probe call a build until it passes (failed calls cost
# nothing, so a raised limit resumes the check on the next build), and the
# build, the page
# (groupings-data.js contextPaused) and the Card review say so. Card picks
# with no verdict are admitted as before (only "against" vetoes).
PAUSE_KEY = "pausedUntil"
PAUSE_DEFAULT_H = 24
_LIMIT = re.compile(r"usage limit|credit balance|billing|quota", re.I)
_REGAIN = re.compile(r"regain access on (\d{4}-\d{2}-\d{2})(?: at (\d{2}:\d{2}))?", re.I)


class UsageLimit(RuntimeError):
    """The API refused for the account's limit, not for this pick."""


def limit_until(msg, now):
    """The ISO time a usage-limit message says access returns, or None when
    the message is not a usage limit."""
    if not _LIMIT.search(msg or ""): return None
    m = _REGAIN.search(msg)
    if m:
        try:
            t = datetime.strptime(m.group(1) + " " + (m.group(2) or "00:00"), "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc)
            return t.strftime("%Y-%m-%dT%H:%MZ")
        except ValueError:
            pass
    return (now + timedelta(hours=PAUSE_DEFAULT_H)).strftime("%Y-%m-%dT%H:%MZ")


def paused(led, now):
    """The ledger's pause time if it is still in the future, else None."""
    t = parse_when(led.get(PAUSE_KEY))
    return led[PAUSE_KEY] if t and t > now else None


def settle(call, flags, sourced):
    """The call the flags allow (RULE 2). None is a banker; one is a doubt; two
    or more, or one the reader called decisive, an avoid. An avoid always
    needs a source (an unsourced one never vetoed under RULE 1 either)."""
    n = len(flags)
    if n == 0: return "banker"
    if (n >= 2 or call == "avoid") and sourced: return "avoid"
    return "doubt"


# 6 Dec 2026 (claude/context-unreadable-replies-2026-12-06.md): the first live
# build under RULE 2 made five reads and could not read three of them (the
# Nuggets' refresh and two college basketball first reads, all on the cheaper
# model), and each would have been asked again, and paid for again, on every
# build. Three causes were possible and the log named none, so all are met: a
# reply cut off at 1,500 tokens (the cheaper model writes its working out
# before the JSON; the prompt now asks for none and the room is MAX_TOKENS),
# prose with a brace in it before the JSON (parse now reads the last object
# in the text that is a verdict, not the first brace to the last), and a
# reply that is simply not a verdict. The log line now says which
# (why_unread), and a pick whose reply could not be read is not asked again
# every build: review() stores the miss (`err`) and `due` brings it back only
# at its next read window.
# The same night, the first build with why_unread in its log named the cause:
# "no text; stop max_tokens; 0 chars" and a JSON cut off after 154 characters,
# both at 2,500 tokens. The models think before they answer whether asked to
# or not, and the thinking is counted against max_tokens with the reply
# (platform.claude.com/docs, "Thinking": on by default, billed as output), so
# the reader had spent its room before it wrote a word. Two changes, as that
# page advises: room for both (MAX_TOKENS 6,000; only what is written is
# billed), and less thinking on the list's reads (EFFORT "low", sent as
# output_config.effort; the Card's reads keep their model's default, as they
# have been landing). A model that refuses the field is asked again without
# it and remembered for the run (_NO_EFFORT): a refused request costs nothing.
MAX_TOKENS = 6000
EFFORT = {"list": os.environ.get("CONTEXT_LIST_EFFORT", "low")}
_NO_EFFORT = set()
_EFFORT_ERR = re.compile(r"effort|output_config", re.I)


def reply_text(reply):
    return "".join(b.get("text", "") for b in (reply or {}).get("content") or [] if b.get("type") == "text")


def parse(reply):
    """The verdict from a Messages API reply, or None if it cannot be read.
    A RULE 2 reply carries `call` and `flags`; a reply with only the old
    `verdict` is read as before and carries no `rule`. The verdict is the
    last JSON object in the text that reads as one, so working written out
    before it, a code fence round it or a brace in the prose does not lose it."""
    text, dec, best = reply_text(reply), json.JSONDecoder(), None
    i = text.find("{")
    while i != -1:
        try:
            v, end = dec.raw_decode(text, i)
        except ValueError:
            i = text.find("{", i + 1); continue
        if isinstance(v, dict) and ("call" in v or "verdict" in v):
            r = read_of(v)
            if r: best = r
        i = text.find("{", end)
    return best


def why_unread(reply):
    """A short reason a reply could not be read, for the build log: how the
    reply stopped, how long its text was and how it ended."""
    text = reply_text(reply)
    stop = (reply or {}).get("stop_reason") or "no stop reason"
    tail = re.sub(r"\s+", " ", text[-90:]).strip()
    what = "no text" if not text.strip() else "no JSON object" if "{" not in text else "JSON cut off or not a verdict"
    return f"{what}; stop {stop}; {len(text)} chars" + (f"; ends: {tail}" if tail else "")


def read_of(v):
    """A verdict from the reader's own JSON object (parse's second half; the
    desk's reads take this path too, so both are cleaned and settled alike):
    every field capped and typed, sources http(s) only, the call settled from
    the flags. None when it is not a verdict."""
    if not isinstance(v, dict): return None
    src = [{"title": str(s.get("title", ""))[:120], "url": str(s.get("url", ""))[:400]} for s in (v.get("sources") or [])
           if isinstance(s, dict) and str(s.get("url", "")).startswith("http")][:4]
    out = {"reason": str(v.get("reason") or "")[:300], "numbers": str(v.get("numbers") or "")[:400],
           "news": str(v.get("news") or "")[:300], "sources": src}
    if "call" in v:
        call = str(v.get("call", "")).strip().lower()
        if call == UNREAD:
            return dict(out, verdict=UNREAD, call=None, flags=[], rule=RULE)
        if call not in CALLS: return None
        flags = []
        for f in v.get("flags") or []:
            f = str(f).strip().lower()
            if f in FLAGS and f not in flags: flags.append(f)
        cleared = [f for f in (str(x).strip().lower() for x in v.get("cleared") or []) if f in FLAGS]
        call = settle(call, flags, bool(src))
        return dict(out, verdict=CALLS[call], call=call, flags=flags, rule=RULE, **({"cleared": cleared} if cleared else {}))
    verdict = str(v.get("verdict", "")).strip().lower()
    if verdict not in VERDICTS: return None
    if verdict == "against" and not src: verdict = "caution"     # an unsourced "against" never vetoes
    return dict(out, verdict=verdict)


def merge(prev, v):
    """A refresh read on top of the earlier one. A second, narrower search
    must not wash a flag out by simply not mentioning it: an earlier flag
    stands unless the refresh names it under `cleared`; new flags are added;
    the call is settled again on the lot. When the refresh adds and clears
    nothing, the earlier reason stands with it."""
    cleared = v.get("cleared") or []
    keep = [f for f in prev.get("flags") or [] if f in FLAGS and f not in cleared]
    flags = keep + [f for f in v.get("flags") or [] if f not in keep]
    src = v.get("sources") or prev.get("sources") or []
    call = settle(v.get("call"), flags, bool(src))
    same = not cleared and set(flags) == set(prev.get("flags") or [])
    out = dict(v, flags=flags, call=call, verdict=CALLS[call], sources=src)
    if same and prev.get("reason"):
        out["reason"] = prev["reason"]
        for k in ("news", "numbers"):
            if not out.get(k) or out[k] == "nothing significant": out[k] = prev.get(k) or out.get(k)
    return out


def rule_of(c):
    """The rubric a stored verdict was made under (1 before 6 Dec 2026)."""
    try: return int((c or {}).get("rule") or 1)
    except (TypeError, ValueError): return 1


def call_of(c):
    """banker / doubt / avoid for a RULE 2 verdict, else None (an older
    verdict, an unread fixture, no verdict)."""
    if not c or rule_of(c) < 2: return None
    return CALL_OF.get(c.get("verdict"))


def doubt_off():
    """Whether a doubt is Not for slips (groupings.CARD_CONTEXT_DOUBT, False
    since 15 Dec 2026 when the calls tripwire fired); True if groupings cannot
    be read, the rule as first built."""
    try:
        import groupings as G
        return bool(G.CARD_CONTEXT_DOUBT)
    except Exception:
        return True


def off_slips(c):
    """True when the check says a pick does not belong on an accumulator: a
    RULE 2 avoid, or a doubt while groupings.CARD_CONTEXT_DOUBT. An older
    "caution" hedged and is not one."""
    k = call_of(c)
    return k == "avoid" or (k == "doubt" and doubt_off())


def sides_of(l):
    """(home, away) of a leg, as groupings._lb_sides reads them."""
    if l.get("players"): return l["players"][0], l["players"][1]
    if l.get("home") and l.get("away"): return l["home"], l["away"]
    parts = str(l.get("event") or "").split(" v ")
    return (parts[0], parts[1]) if len(parts) == 2 else (None, None)


def desk_load(day, fetch=None):
    """{page key: read} the desk has pushed for a UK day, {} when there is
    none or it cannot be fetched. Once a process a day; never raises: the
    desk is an extra, and a build must not wait on it or fail for it."""
    if day in _DESK: return _DESK[day]
    out = {}
    try:
        if fetch:
            raw = fetch(day)
        else:
            req = urllib.request.Request(DESK_URL.format(day=day), headers={"User-Agent": "sportsalmanac-build"})
            with urllib.request.urlopen(req, timeout=10) as r:
                raw = r.read(DESK_MAX_BYTES + 1)
        if raw and len(raw) <= DESK_MAX_BYTES:
            data = json.loads(raw.decode() if isinstance(raw, bytes) else raw)
            if isinstance(data, dict): out = {str(k): v for k, v in data.items() if isinstance(v, dict)}
    except Exception:
        out = {}
    _DESK[day] = out
    return out


# 20 Dec 2026: the desk's scheduled task can stop without a sound (from 19 Dec
# 06:57 UTC every run failed on the plan's usage limit, and every build read
# "0 from the desk"). The desk runs at 06:40, 12:40 and 20:40 London, so its
# longest planned gap is ten hours; past DESK_STALE_H the build says so.
DESK_STALE_H = 14


def desk_freshness(now, load=None):
    """How fresh the desk's reads are: the newest read's time across the UK
    day's file and the day before's, the reads on file, and whether the
    newest is DESK_STALE_H or more old (or there is none). Never raises."""
    load = load or desk_load
    uk = now.astimezone(ZoneInfo("Europe/London")).date()
    days = [(uk - timedelta(days=1)).isoformat(), uk.isoformat()]
    reads, newest = 0, None
    for d in days:
        try: f = load(d) or {}
        except Exception: f = {}
        for v in f.values():
            at = parse_when((v or {}).get("at")) if isinstance(v, dict) else None
            if not at: continue
            if at.tzinfo is None: at = at.replace(tzinfo=timezone.utc)
            if at > now: continue     # nothing stamped ahead of now counts (desk_read's rule)
            reads += 1
            if newest is None or at > newest: newest = at
    hours = round((now - newest).total_seconds() / 3600, 1) if newest else None
    return {"days": days, "reads": reads,
            "newest": newest.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") if newest else None,
            "hoursOld": hours, "stale": hours is None or hours >= DESK_STALE_H}


def desk_fresh_line(f):
    """The build log's line for desk_freshness, with a GitHub warning when stale."""
    if not f: return None
    span = " and ".join(d[5:] for d in f.get("days") or [])
    if f.get("newest"):
        head = (f"  context desk: newest read {f['newest'][5:16].replace('T', ' ')} UTC ({f['hoursOld']}h old), "
                f"{f['reads']} read(s) on file for {span}")
    else:
        head = f"  context desk: no read on file for {span}"
    if not f.get("stale"): return head
    return (head + f"\n::warning::the context desk has pushed no read for {DESK_STALE_H}h or more: its scheduled task "
            "(Almanac context desk) may be failing, so list and reserve picks at 70%+ go unread unless the API reads them")


def desk_read(l, day, desk):
    """The desk's read of a leg, cleaned and settled as an API reply is, or
    None: no read, a read naming another pick (the model's pick changed
    since), a read with no time, or one that is not a verdict. The file is
    fetched from a public branch, so nothing in it is trusted as written."""
    home, away = sides_of(l)
    raw = (desk or {}).get(page_key(l.get("sport"), home, away))
    if not raw or str(raw.get("pick") or "") != str(l.get("pick") or ""): return None
    at = parse_when(raw.get("at"))
    if not at: return None
    # the same game, not another meeting of the pair: the read names its start
    a, b = parse_when(raw.get("start")), parse_when(l.get("when"))
    if a and b and abs((a - b).total_seconds()) > 36 * 3600: return None
    v = read_of(raw)
    if not v or v.get("rule") != RULE: return None
    v.pop("cleared", None)
    v["at"] = at.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    v["model"] = "desk"; v["by"] = "desk"
    try: v["reads"] = max(1, int(raw.get("reads") or 1))
    except (TypeError, ValueError): v["reads"] = 1
    return v


def desk_for(l, day, desk):
    """The desk's read of a leg from the files a game can sit in. The desk
    files a game under the UK day it starts (daylist's day); the build's day
    for a leg runs 07:00 to 07:00 (groupings.uk_slot), so a game after
    midnight is the day before's here and the day after's there."""
    try: d0 = datetime.fromisoformat(str(day)).date()
    except ValueError: return desk_read(l, day, desk(day))
    for k in (0, 1, -1):
        v = desk_read(l, day, desk((d0 + timedelta(days=k)).isoformat()))
        if v: return v
    return None


def off_keys(here=HERE):
    """{sport|home|away, lower case} of every pick this build's context check
    marks Not for slips, read from groupings.json's `contexts` (the page's
    own map), for the scripts that run after groupings.py and build a slip of
    their own (slip.py, scale.py). Empty when the file is missing."""
    try:
        with open(os.path.join(here, "groupings.json")) as f: cx = json.load(f).get("contexts") or {}
    except Exception:
        return set()
    return {k for k, c in cx.items() if off_slips(c)}


def page_key(sport, home, away):
    """groupings._lb_key: the key `contexts` is written under."""
    return f"{sport}|{str(home or '').lower()}|{str(away or '').lower()}"


def due(old, l, now):
    """Whether a pick needs a (fresh) read this build: a first read once it
    starts within LEAD_H, again when the stored verdict is from an older
    rubric, and once inside each refresh window (REFRESH_CARD for a Card
    pick, REFRESH_LIST otherwise) the last read was made before. An avoid is
    not read again: nothing a second read finds would put it on a slip in time."""
    start = parse_when(l.get("when"))
    if start and start <= now: return False
    if start and start - now > timedelta(hours=LEAD_H if l.get("cxCard") else LIST_LEAD_H): return False
    if not old: return True
    if rule_of(old) < RULE: return True
    if old.get("verdict") == "against": return False
    at = parse_when(old.get("at"))
    if not (start and at): return False
    for h in (REFRESH_CARD if l.get("cxCard") else REFRESH_LIST):
        w = timedelta(hours=h)
        if start - now <= w and start - at > w: return True
    return False


def review(legs, now, report=None, post=None, key=None, desk=None):
    """Read every pick in legs that is due, attach l['context'] to each leg
    that has a verdict, and keep the verdicts by UK date. Returns the count
    of calls made. The day's allowance (DAILY_READS, in units of a full Card
    read) is split: LIST_SHARE of it for list and reserve reads, the rest for
    the Card's, so neither starves the other. `desk` (desk_load, the live
    build only) gives the desk's reads for a UK day: a newer one replaces the
    stored verdict before anything is asked of the API, and a leg marked
    `cxNoApi` (read by the desk alone) never spends a call."""
    report = report if report is not None else {}
    key = key or os.environ.get("ANTHROPIC_API_KEY")
    by_date, calls, desk_n = {}, 0, 0
    led = ledger_load(); today = now.astimezone(timezone.utc).date().isoformat()
    lst = led.get(LIST_KEY) if isinstance(led.get(LIST_KEY), dict) else {}
    spent = {"list": float(lst.get(today, 0))}
    spent["card"] = max(0.0, float(led.get(today, 0)) - spent["list"])
    cap = {"list": min(LIST_SHARE, DAILY_READS), "card": max(0.0, DAILY_READS - LIST_SHARE)}
    stop = paused(led, now)
    if not stop and led.get(PAUSE_KEY): led.pop(PAUSE_KEY, None); ledger_save(led)
    probe = bool(stop)      # while paused, one call a build tests whether the limit was raised
    for l in sorted(legs, key=priority):
        d = l.get("ukDate") or l.get("date")
        store = by_date.setdefault(d, load(d))
        old = store.get(key_of(l))
        if desk:
            dk = desk_for(l, d, desk)
            # never a read stamped in the future: the file comes from a public branch
            if dk and parse_when(dk["at"]) <= now + timedelta(minutes=10) \
                    and (not old or rule_of(old) < RULE or parse_when(dk["at"]) > (parse_when(old.get("at")) or now)):
                store[key_of(l)] = old = dk; desk_n += 1
        if (key or post) and not l.get("cxNoApi") and (not stop or probe) and calls < MAX_REVIEWS and due(old, l, now):
            # a refresh, not a first read, when this rubric already read it and found something
            prev = old if old and rule_of(old) >= RULE and old.get("verdict") != UNREAD else None
            kind, c = kind_of(l), cost_of(l, prev)
            if spent[kind] + c <= cap[kind] + 1e-9:
                try:
                    probe = False
                    reply = call(l, key, post, prev); v = parse(reply); calls += 1; spent[kind] += c
                    if stop:                     # the probe got through: the limit was raised
                        stop = None; led.pop(PAUSE_KEY, None)
                    if v:
                        v["at"] = now.strftime("%Y-%m-%dT%H:%M:%SZ"); v["model"] = model_for(l)
                        v["reads"] = (old or {}).get("reads", 0) + 1
                        if prev and v.get("verdict") == UNREAD:
                            # a refresh that found nothing new leaves the earlier read standing
                            v = dict(prev, reads=v["reads"], at=v["at"])
                        elif prev and v.get("call"):
                            v = merge(prev, v)
                        store[key_of(l)] = old = v
                    else:
                        report.setdefault("errors", []).append(f"context: unreadable reply for {l.get('pick')} ({why_unread(reply)})")
                        # the read was paid for: not asked again on every build. An earlier
                        # read stands; a first read is kept as unread, marked, and `due`
                        # brings either back only at the pick's next read window
                        stamp = now.strftime("%Y-%m-%dT%H:%M:%SZ")
                        if prev: v = dict(prev, at=stamp)
                        else: v = {"verdict": UNREAD, "call": None, "flags": [], "rule": RULE, "sources": [], "news": "", "numbers": "",
                                   "reason": "The check's reply could not be read. It is tried again nearer the start.",
                                   "err": "unreadable", "at": stamp, "model": model_for(l), "reads": (old or {}).get("reads", 0)}
                        store[key_of(l)] = old = v
                except UsageLimit as e:
                    stop = led[PAUSE_KEY] = limit_until(str(e), now)
                    ledger_save(led)
                    report.setdefault("errors", []).append(f"context: paused until {stop}, API usage limit: {str(e)[:200]}")
                except Exception as e:
                    report.setdefault("errors", []).append(f"context: {type(e).__name__}: {str(e)[:300]}")
        if old: l["context"] = old
    for d, store in by_date.items():
        if store: save(d, store)
    if calls:
        led[today] = round(spent["card"] + spent["list"], 2)
        led[LIST_KEY] = dict(lst, **{today: round(spent["list"], 2)})
        ledger_save(led)
    read = [l for l in legs if l.get("context")]
    report["context"] = {"calls": calls, "read": len(read),
                         "against": sum(1 for l in read if l["context"].get("verdict") == "against"),
                         "doubt": sum(1 for l in read if call_of(l["context"]) == "doubt"),
                         "banker": sum(1 for l in read if call_of(l["context"]) == "banker"),
                         "listRead": sum(1 for l in read if not l.get("cxCard")),
                         "desk": sum(1 for l in read if l["context"].get("by") == "desk"), "deskNew": desk_n,
                         "today": led.get(today, 0), "listToday": (led.get(LIST_KEY) or {}).get(today, 0),
                         "dailyCap": DAILY_READS, "listShare": LIST_SHARE, "rule": RULE, "on": bool(key or post),
                         "paused": stop or None}
    return calls


if __name__ == "__main__":
    # by hand: python3 context_review.py "<event>" "<pick>" [when]
    l = {"event": sys.argv[1], "pick": sys.argv[2], "when": sys.argv[3] if len(sys.argv) > 3 else None,
         "sport": "football", "pModel": 0.65}
    print(json.dumps(parse(call(l, os.environ["ANTHROPIC_API_KEY"])), indent=1))
