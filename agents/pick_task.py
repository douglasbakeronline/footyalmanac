"""Office agents: pick today's development task from the live scoreboard.

Reads the same numbers the Footyalmanac HQ office reports on, finds the most
important objective that is behind, and writes a prompt for the agent that owns
it. Writes GitHub Actions outputs: skip, key, owner, title, prompt.
"""
import argparse, json, os, re, subprocess, sys, urllib.request
from datetime import datetime, timedelta, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AGENTS = {
    "chief": ("Luke", "Chief of Staff"), "scout": ("Ava", "Fixture Scout"), "quality": ("Cory", "Data Quality"),
    "source": ("Raj", "Source Manager"), "ratings": ("Ben", "Ratings Modeller"), "experiment": ("Mia", "Experiment Lead"),
    "sports": ("Theo", "New Sports Researcher"), "auditor": ("Susie", "Results Auditor"),
    "calib": ("Andrew", "Calibration & Market Analyst"), "curator": ("Nina", "Picks Curator"), "engineer": ("Allan", "Engineer"),
    "champ": ("Priya", "England Championship Specialist"), "odds": ("Oscar", "Odds Analyst"), "accas": ("Jade", "Accumulator Strategist"),
    "value": ("Kofi", "Value Analyst"), "legs": ("Hannah", "Leg Selector"),
    "ceo": ("Elena", "CEO"),   # works on Douglas's briefs through ceo.yml, never in the sprint
}
# The Groups & Odds Desk (Douglas, 20 Oct 2026): picks the games for the Odds tab's groups and the prices they
# go at. One desk member works every sprint, whatever the rest of the backlog says.
DESK = ["accas", "legs", "value", "odds"]
# Sprint order: the people who keep the pipeline healthy first, then the modellers, then the write-ups.
SPRINT = ["engineer", "quality", "source", "scout", "ratings", "experiment", "champ", "calib", "sports",
          "curator", "odds", "accas", "value", "legs", "auditor", "chief"]
GATES = ("test it paired and bootstrapped (Rule 2), fit on the last completed season and confirm on the current one "
         "(Rule 3 gates). If it passes, ship it with evidence. If it fails, ship only a dated claude/ note recording "
         "the rejected test so nobody repeats it.")
# Each agent's standing job, used when the live scoreboard gives them nothing more urgent.
STANDING = {
    "engineer": ("tests-gap", "Add tests for the least-tested module",
        "Find the Python module in this repo with the most logic and the fewest tests (tests/ and nametest.py). Add focused "
        "stdlib unittest tests for its riskiest functions under tests/, fix any real bug the tests expose in the smallest "
        "safe way, and make sure python3 -m unittest discover -s tests passes."),
    "quality": ("fixture-integrity", "Check today's fixtures for duplicates, wrong dates and doubtful name matches",
        "Read the latest file in predictions/ and the matching code. Look for duplicate fixtures, fixtures on the wrong UK date, "
        "and doubtful team-name matches (Rule 6). Fix the matcher or LIVE_NAMES for anything real, extend nametest.py, and "
        "never force a doubtful match. If everything is clean, write up what you checked in claude/data-integrity.md."),
    "source": ("source-resilience", "Make one data source fail more gracefully",
        "Read sources.py and the build. Find the data source whose failure would cost the most (no retry, no fallback, or a "
        "silent empty result) and make it fail safely: a retry with backoff, a clear warning, or a fallback to the last good "
        "copy, keeping Rule 9 (a failing upstream keeps yesterday's site). Add a test with a fake failing source."),
    "scout": ("coverage", "Add a free data source for an uncovered league",
        "Read claude/coverage-expansion.md and claude/data-expansion-plan.md. Pick the most valuable league that is "
        "not yet covered and has a free, automatable source. Add it with a name-matching test, keeping the Daily List "
        "rules (new leagues stay off the list until replayed above the bar). If none is feasible today, update the plan "
        "with what you checked and why."),
    "ratings": ("ratings-idea", "Test one ratings improvement",
        "Read engine.py and claude/tuning-evidence.md. Pick ONE ratings idea not already tested there (for example a "
        "different rating decay between seasons or a promoted-team prior) and " + GATES),
    "experiment": ("draw-handling", "Test one draw-handling improvement across all leagues",
        "Draws cost the most picks. Read engine.py and claude/tuning-evidence.md, pick ONE draw-handling idea not already "
        "tested and " + GATES),
    "champ": ("championship-deep-dive", "Find why the Championship misses",
        "England Championship (en.2) is our weakest league and Mia has already rejected league-specific home advantage and "
        "rho (claude/championship-test-2026-10-04.md). Using history only, break the Championship misses down: promoted and "
        "relegated teams, early season, big rating gaps, draws. Pick ONE idea not yet tested and " + GATES),
    "calib": ("calibration-check", "Check calibration by sport and confidence band",
        "Using history (not record.json), measure calibration by confidence band for football, and by sport for the "
        "other sports where there is enough data. Bootstrap the gaps. calibration.json only changes through tune.py's gates "
        "(Rule 5); you may improve the method, but never hand-edit calibration.json. Write the finding up in claude/."),
    "sports": ("other-sports", "Lift the weakest of the other sports",
        "Read the tennis and multi-sport code and records (claude/multi-sport.md, claude/tennis-record.md). Find the sport or "
        "tour that is furthest below its expected hit rate with enough matches, test ONE improvement with the existing tuning "
        "evidence style, and ship it only if it passes. Football must never depend on other-sport code."),
    "curator": ("list-bar", "Test the Daily List bar",
        "Read claude/daily-list.md. Replay the Daily List selection rules on history: would a slightly higher or lower bar, "
        "or a per-league bar, raise the list's hit rate without losing too many picks? Bootstrap it. Change the rule only if "
        "it clearly passes; otherwise write up the replay in claude/daily-list.md."),
    "odds": ("odds-coverage", "Price more of the Odds tab legs",
        "Read groupings.py. Since 19 Oct 2026 a leg without a bookmaker price is never grouped, so every unpriced candidate "
        "is a leg the desk cannot use. Find a free, automatable price source (or a better API-Football match: date, team-name "
        "normalisation) that prices more legs, add it with a test in tests/test_groupings.py, and keep the rule that prices "
        "never feed any model. Measure before and after on today's pool."),
    "accas": ("group-rules", "Backtest the Odds tab group rules",
        "Read groupings.py and groupings-record.json. Using history, replay the group rules (the 65%/30 tested-rate bar, the "
        "spread rules, the bands) on past days and measure how often each band's groups would have won against their stated "
        "chance. If one rule change clearly improves the hit rate at the same odds, ship it with tests; otherwise write the "
        "backtest up in claude/odds-groupings.md."),
    "value": ("value-edge", "Test whether the model has any edge over bookmaker prices",
        "Groups lose to the bookmakers' margin on average, so better odds are only worth having where the model knows "
        "something the price does not. Using odds.py's value backtest on history (football-data.co.uk closing prices, "
        "never record.json), measure whether legs where the model's chance beats the bookmaker's fair chance by 2, 4 "
        "or 6 points land above that fair chance, by sport, band and price range. If an edge survives the last "
        "completed season and the current one (paired, bootstrapped), propose a group rule that prefers those legs, "
        "with prices still never feeding a model. If it does not, say so plainly in claude/odds-groupings.md: "
        "\"there is no edge\" is a result worth having. " + GATES),
    "legs": ("firm-legs", "Find which legs land at or above their quote",
        "Using predictability.py on history (not record.json), find which leg properties separate legs that land at "
        "their quoted chance from those that fall short: sport, competition tier, tested band, home or away, price "
        "range, rating gap, Celtic's Law. Replay ONE leg-selection rule through groupings.py's rules on past days. "
        "Ship it only if groups' landed rate rises against their honest chance without losing more than a fifth of "
        "the eligible legs; otherwise write the replay up in claude/odds-groupings.md. " + GATES),
    "auditor": ("grading-audit", "Audit the grading of recent results",
        "Take a sample of at least 50 recently graded games across football, tennis and other sports. Check each result in the "
        "graded files against an independent free source where possible, and check score.py's handling of postponed, "
        "abandoned, walkover and retired matches. Fix any grading bug in the code (never hand-edit record files) with a test, "
        "and write up the audit in claude/results-review-board.md."),
    "chief": ("office-review", "Write the office review and next week's priorities",
        "Read RELEASES.md for the last 14 days, the claude/ notes and the record summaries. Write claude/office-review-<today>.md: "
        "what the office shipped, what it learned (including rejected tests), where accuracy and data quality stand, and the "
        "three most valuable tasks for next week with an owner each from: " + ", ".join(f"{v[0]} ({k})" for k, v in AGENTS.items())
        + ". Keep it short and evidence-led."),
}
PROTECTED = ["record.json", "record-graded.json", "predictions/", "predictions-sports/", "predictions-tennis/", "current/", "history/",
             "history-sports/", "history-tennis/", "dashboard.html", "adjustments.json", "calibration.json", "home-advantage.json", "tuning-report.json", "tuning-pending.json",
             "sports-record.json", "sports-record.js", "tennis-record.json", "tennis-record.js",
             # 14 Nov 2026: the graded files and archives added that day (sports.py, ledger.py, markets.py)
             "sports-graded.json", "results-ledger.json.gz", "predictions-markets/", "markets-record.json", "scale-archive/", ".github/",
             "agents/", "CLAUDE.md", "AGENTS.md"]
MAX_OPEN = 12   # 9 Nov 2026 (Douglas: double output): four sprints a day, the merge window rebases and retries stale ones
COOLDOWN_DAYS = 7
# The HQ planner (footyalmanac-hq scripts/planner.py) ranks the live gaps between quoted and landed each morning
# and publishes them here. A backlog older than two days is ignored and the sprint falls back to its own picks.
HQ_BACKLOG = os.environ.get("HQ_BACKLOG", "https://douglasbakeronline.github.io/footyalmanac-hq/data/backlog.json")
HQ_MAX_AGE = timedelta(hours=48)
# Agents that run each sprint, most urgent task first (Douglas, 20 Oct 2026). Before this all fourteen ran their
# standing tasks on one day, every objective then rested for 7 days, and the office sat idle from 13 to 19 October.
# A few targeted tasks a day keeps it working every day on what the numbers say matters.
SPRINT_SIZE = int(os.environ.get("SPRINT_SIZE", "5"))   # plus one Groups & Odds Desk place
HEALTH = ("build-failure", "unrated-fixtures")

def load(path, default=None):
    try:
        with open(os.path.join(ROOT, path)) as f: return json.load(f)
    except Exception: return default

def gh(args):
    try:
        out = subprocess.run(["gh"] + args, capture_output=True, text=True, timeout=60)
        return json.loads(out.stdout) if out.stdout.strip() else []
    except Exception: return []

def pct(x): return f"{x*100:.0f}%" if x is not None else "n/a"

def latest(d):
    p = os.path.join(ROOT, d)
    if not os.path.isdir(p): return None, []
    names = sorted(n for n in os.listdir(p) if n.endswith(".json"))
    return (names[-1][:-5], load(f"{d}/{names[-1]}", [])) if names else (None, [])

def backlog():
    """Issues labelled office-backlog (from Douglas, Julius or Perplexity) come before the agents' own picks."""
    out = []
    for i in gh(["issue", "list", "--label", "office-backlog", "--state", "open", "-L", "20", "--json", "number,title,body,labels"]):
        names = [l["name"] for l in i.get("labels", [])]
        if any(n.startswith("platform:") and n != "platform:office" for n in names):
            continue                      # claimed by another AI platform (AGENTS.md, "Other AI platforms")
        owner = next((l["name"][6:] for l in i.get("labels", []) if l["name"].startswith("agent:") and l["name"][6:] in AGENTS), "experiment")
        brief = (i.get("body") or "").strip()[:4000]
        out.append((f"issue-{i['number']}", owner, i["title"][:80],
                    f"Backlog issue #{i['number']}: {i['title']}\n\n{brief}\n\nWork on exactly this. If the evidence says it is not worth doing, explain why in the report."))
    return sorted(out, key=lambda c: int(c[0][6:]))

def candidates():
    rec = load("record.json", {}) or {}
    trec = load("tennis-record.json", {}) or {}
    day, preds = latest("predictions")
    out = []
    runs = gh(["run", "list", "--workflow", "deploy.yml", "-L", "5", "--json", "conclusion,createdAt,url"])
    if runs and runs[0].get("conclusion") == "failure":
        out.append(("build-failure", "engineer", "Fix the failing daily build",
            f"The latest 'Rebuild and publish' run failed ({runs[0]['url']}). Find the cause from the code and the "
            "workflow, fix it in the smallest safe way, and explain the root cause. Remember a failing upstream keeps "
            "yesterday's site (Rule 9): do not weaken that safety."))
    unrated = [p for p in preds if p.get("unrated")]
    if unrated:
        sample = "; ".join(f"{p['home']} v {p['away']} ({p['league']})" for p in unrated[:8])
        out.append(("unrated-fixtures", "quality", f"Rate {len(unrated)} unrated fixtures",
            f"{len(unrated)} fixtures on {day} are unrated. Examples: {sample}. Follow Rule 6: find which are spellings, "
            "fix the matcher or add LIVE_NAMES entries, extend nametest.py, and never force a doubtful match."))
    weak = sorted([(v["accuracy"], k, v) for k, v in (rec.get("byLeague") or {}).items() if v.get("n", 0) >= 30])
    for acc, lk, v in [w for w in weak if w[0] < 0.45][:3]:
        out.append((f"weak-league-{lk}", "experiment", f"Lift accuracy in {v['name']}",
            f"{v['name']} ({lk}) is the weakest league with 30+ graded games: {pct(acc)} over {v['n']} games "
            f"(home rate {pct(v.get('homeRate'))}, drawn out {v.get('drawnOut')}). Investigate why using history only "
            "(never record.json, Rule 1). Propose ONE change (e.g. league-specific home advantage or draw handling), "
            + GATES))
    bands = rec.get("bands") or []
    if bands:
        g = max(bands, key=lambda b: abs(b["hit"] - b["expected"]))
        if abs(g["hit"] - g["expected"]) > 0.05:
            out.append(("calibration-gap", "calib", f"Close the {pct(g['from'])}-{pct(g['to'])} calibration gap",
                f"Picks predicted at {pct(g['from'])}-{pct(g['to'])} won {pct(g['hit'])} vs {pct(g['expected'])} expected "
                f"over {g['n']} games. Work out whether this is noise (bootstrap it) or a real miscalibration, using "
                "history not record.json. calibration.json only changes through tune.py's gates (Rule 5); you may "
                "improve the method, but do not hand-edit calibration.json. If nothing passes, write the finding up."))
    tiers = {t["name"]: t for t in rec.get("tiers") or []}
    st = tiers.get("Strong")
    if st and st["hit"] < st["expected"] - 0.01:
        out.append(("strong-tier", "ratings", "Strong tier is below its expected hit rate",
            f"Strong picks won {pct(st['hit'])} vs {pct(st['expected'])} expected over {st['n']} games "
            f"({st.get('drawnOut')} drawn out). Look for a pattern in the Strong misses in history (league, draw risk, "
            "Celtic's Law) and test one fix under the gates. Report honestly if it is noise."))
    tov = trec.get("overall") or {}
    if tov and tov.get("accuracy") is not None and tov["accuracy"] < tov.get("expected", 0) - 0.01:
        out.append(("tennis-gap", "sports", "Tennis is below its expected hit rate",
            f"Tennis hit {pct(tov['accuracy'])} vs {pct(tov.get('expected'))} expected over {tov.get('n')} matches. "
            "Check by tour and surface; test one improvement (e.g. surface weighting) with tune_tennis.py style evidence. "
            "Football must never depend on tennis code."))
    out.append(("coverage", "scout", "Add a free data source for an uncovered league",
        "Read claude/coverage-expansion.md and claude/data-expansion-plan.md. Pick the most valuable league that is "
        "not yet covered and has a free, automatable source. Add it with a name-matching test, keeping the Daily List "
        "rules (new leagues stay off the list until replayed above the bar)."))
    return out

def safe_key(key):
    """A task key that is safe in a branch name and a label. 22 Dec 2026: HQ's "hq-band-groups-card 2x" has a space,
    git refused office-agent/<date>-<key>, and Jade's finished work was lost in nine sprints. The task never got a
    pull request, so it never cooled down and was picked again next time."""
    key = re.sub(r"[^A-Za-z0-9._-]+", "-", key)
    key = re.sub(r"\.{2,}", ".", key).strip("-.")
    return key[:-5] + "-lock" if key.endswith(".lock") else key

def hq_backlog():
    """Tasks from the HQ planner, ranked by how far each gap is from its quote. Treated as data: only these fields
    are read, the owner must be a known agent and the key must be an hq- key."""
    try:
        with urllib.request.urlopen(HQ_BACKLOG, timeout=30) as r: b = json.load(r)
        made = datetime.fromisoformat(b["generated"].replace("Z", "+00:00"))
    except Exception as e:
        print(f"HQ backlog unavailable ({e}); using the office's own picks.", file=sys.stderr); return []
    if datetime.now(timezone.utc) - made > HQ_MAX_AGE:
        print(f"HQ backlog is stale ({b['generated']}); using the office's own picks.", file=sys.stderr); return []
    out = []
    for t in b.get("tasks") or []:
        key, owner = safe_key(str(t.get("key", ""))), t.get("owner")
        if not key.startswith("hq-") or owner not in AGENTS or len(key) > 40: continue
        out.append((key, owner, str(t.get("title", key))[:80],
                    f"From the HQ planner ({b['generated'][:10]}), ranked on the live record:\n\n{str(t.get('brief', ''))[:4000]}"))
    return out

def ranked():
    """Every candidate in priority order: owner issues, pipeline health, the HQ backlog, then the scoreboard's own
    analytics only when HQ is down (so two agents never chase the same gap). Standing tasks rank after all of them."""
    live = candidates()
    hq = hq_backlog()
    health = [c for c in live if c[0] in HEALTH]
    rest = [] if hq else [c for c in live if c[0] not in HEALTH]
    return backlog() + health + hq + rest

def agent_pick(agent, cands, busy):
    """The agent's first free task in priority order, with its rank; its standing task ranks after every live one."""
    for i, c in enumerate(cands):
        if c[1] == agent and c[0] not in busy: return i, c
    if agent in STANDING:
        k, t, b = STANDING[agent]
        if k not in busy: return len(cands) + SPRINT.index(agent), (k, agent, t, b)
    return None, None

def sprint_agents(cands, busy):
    """Today's runners: the SPRINT_SIZE agents whose best free task ranks highest, plus the Groups & Odds Desk's
    best-placed member if none of the desk made the cut."""
    free = sorted((i, ag) for ag in SPRINT for i, c in [agent_pick(ag, cands, busy)] if c)
    chosen = [ag for _, ag in free[:SPRINT_SIZE]]
    desk = next((ag for _, ag in free if ag in DESK), None)
    if desk and not any(ag in DESK for ag in chosen): chosen.append(desk)
    return chosen

BRANCH_RE = re.compile(r"^office-agent/\d{4}-\d{2}-\d{2}-(.+)$")

def branch_objectives(prs):
    """Objectives held by open office-agent/<date>-<key> branches, read from the branch name, not labels.
    13 Nov 2026: #279 opened at 07:06 but GitHub failed its label step, so it carried no objective
    label; the planner saw hq-sport-ncaab as free and the 19:55 sprint failed pushing the same branch."""
    keys = set()
    for p in prs:
        m = BRANCH_RE.match(p.get("headRefName") or "")
        if m: keys.add(m.group(1))
    return keys

def claimed_objectives():
    """Objectives held by open issues another AI platform has claimed: office agents leave them alone."""
    held = set()
    for i in gh(["issue", "list", "--label", "office-backlog", "--state", "open", "-L", "50", "--json", "labels"]):
        names = [l["name"] for l in i.get("labels", [])]
        if any(n.startswith("platform:") and n != "platform:office" for n in names):
            held |= {n[10:] for n in names if n.startswith("objective:")}
    return held

# Work kept for the other AI platforms, so they add a second pair of eyes
# rather than racing the office agents for the same objective.
PLATFORM_POOL = [
    ("results-crosscheck", "Cross-check yesterday's graded results against a second source",
     "Take every graded game from yesterday in record.json, tennis-record.json and sports-record.json, check the "
     "final score against an independent free source, and fix any grading or parsing bug you find with a test. "
     "Known example: Saracens v Sale Sharks on 4 Oct 2026 is stored as 0-0; the real score was 17-21."),
    ("draw-handling", "Test better draw handling in football",
     "Draws are the hardest outcome. Measure how the model prices draws by league and confidence band on held-out "
     "data, and test one change. Ship it only with an evaluation pass; otherwise ship the write-up."),
    ("second-opinion", "Second opinion on the latest merged model or data change",
     "Pick the most recent merged office-agent pull request that changed code. Re-check its evidence independently, "
     "look for bugs or overfitting, and either fix what you find (with a test) or write a short note in claude/ "
     "confirming it holds."),
    ("list-misses", "Explain the Daily List misses of the last 14 days",
     "Read the list games that lost in the record files. Group the misses by cause (upsets, data errors, stale "
     "ratings, line-up news) and fix any data error you find; propose one tested improvement."),
]

def platform_tasks(platforms, recent):
    """Give each other AI platform one open task of its own (Douglas 5 Oct 2026: every AI makes changes).
    A platform with an open claimed issue already has work; otherwise it gets the next free candidate."""
    issues = gh(["issue", "list", "--label", "office-backlog", "--state", "open", "-L", "50", "--json", "number,labels"])
    taken = set(recent) | claimed_objectives()
    for plat in platforms:
        label = f"platform:{plat}"
        if any(label in [l["name"] for l in i.get("labels", [])] for i in issues):
            print(f"{plat}: already has an open task"); continue
        pool = [(k, "experiment", t, b) for k, t, b in PLATFORM_POOL] + candidates()
        pick = next((c for c in pool if c[0] not in taken), None)
        if not pick:
            print(f"{plat}: nothing free today"); continue
        key, owner, title, brief = pick
        taken.add(key)
        subprocess.run(["gh", "label", "create", f"objective:{key}", "--color", "d4c5f9", "--force"], capture_output=True)
        body = (f"{brief}\n\nAssigned to **{plat}** by the office sprint. Follow AGENTS.md, \"Other AI platforms\": "
                f"branch `{plat}/<date>-{key}`, pull request labelled `office-agent`, `{label}`, `objective:{key}`, "
                f"`auto-merge-ok`, with \"Closes #<this issue>\". The merge gate decides.")
        r = subprocess.run(["gh", "issue", "create", "--title", f"[{plat}] {title}", "--body", body,
                            "--label", "office-backlog", "--label", label, "--label", f"objective:{key}"],
                           capture_output=True, text=True)
        print(f"{plat}: {key} -> {r.stdout.strip() or r.stderr.strip()}")

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--task", default=""); ap.add_argument("--agent", default="")
    ap.add_argument("--list-agents", action="store_true")
    ap.add_argument("--active-agents", action="store_true",
                    help="only the sprint agents with something to pick now (no runner for an idle agent)")
    ap.add_argument("--platform-tasks", default="", help="comma-separated platforms to give one task each, e.g. myclaw,perplexity")
    a = ap.parse_args()
    if a.list_agents:
        print(json.dumps(SPRINT[:SPRINT_SIZE] + DESK[:1])); return   # the workflow's fallback when --active-agents fails
    prs = gh(["pr", "list", "--label", "office-agent", "--state", "all", "-L", "60", "--json", "number,state,labels,createdAt"])
    open_prs = [p for p in prs if p["state"] == "OPEN"]
    recent = set()
    cutoff = datetime.now(timezone.utc) - timedelta(days=COOLDOWN_DAYS)
    for p in prs:
        made = datetime.fromisoformat(p["createdAt"].replace("Z", "+00:00"))
        for l in p.get("labels", []):
            if l["name"].startswith("objective:") and (p["state"] == "OPEN" or made > cutoff):
                recent.add(l["name"][10:])
    recent |= claimed_objectives()
    recent |= branch_objectives(gh(["pr", "list", "--state", "open", "-L", "100", "--json", "headRefName"]))
    if a.platform_tasks:
        platform_tasks([x.strip() for x in a.platform_tasks.split(",") if x.strip()], recent); return
    out = os.environ.get("GITHUB_OUTPUT", "/dev/stdout")
    def emit(**kw):
        with open(out, "a") as f:
            for k, v in kw.items():
                if "\n" in str(v): f.write(f"{k}<<__EOF__\n{v}\n__EOF__\n")
                else: f.write(f"{k}={v}\n")
    if len(open_prs) >= MAX_OPEN and not a.task and not a.agent:
        # 5 Nov 2026: in --active-agents mode stdout is the workflow's JSON matrix, so the
        # message goes to stderr and the list is empty (an idle sprint, not a failed run).
        # From 1 to 5 Nov the sentence below landed in the matrix and every sprint failed.
        print(f"{len(open_prs)} agent pull requests already open; waiting for them to merge.", file=sys.stderr)
        if a.active_agents: print("[]"); return
        emit(skip="1"); return
    cands = ranked()
    busy = recent | {l["name"][10:] for p in open_prs for l in p.get("labels", []) if l["name"].startswith("objective:")}
    if a.active_agents:
        # The SPRINT_SIZE agents whose best free task ranks highest, most urgent first. An agent with nothing now
        # cannot gain a task later in the sprint (earlier agents only add to "busy"), so it gets no runner.
        print(json.dumps(sprint_agents(cands, busy))); return
    if a.task:
        pick = next((c for c in cands if c[0] == a.task), None)
    elif a.agent:
        pick = agent_pick(a.agent, cands, busy)[1]
    else:
        pick = next((c for c in cands if c[0] not in recent), None)
    if not pick:
        print("Nothing new to work on today."); emit(skip="1"); return
    key, owner, title, brief = pick
    name, role = AGENTS[owner]
    prompt = f"""You are {name}, the {role} at Footyalmanac HQ, an AI engineering team improving this sports prediction project. You are working unattended in GitHub Actions; nobody will answer questions, so make careful decisions and explain them.

Before anything else, read CLAUDE.md and AGENTS.md in full and follow every rule in them, especially Rules 1 to 10 and the owner's standing decisions. Honesty over confidence: a well-documented rejected test is a good outcome.

TODAY'S TASK: {title}
{brief}

How to work:
- Do not run git commit, git push, git tag or open pull requests: leave your changes in the working tree. The workflow verifies and opens the pull request for you.
- Never edit these paths (the workflow discards changes to them): {", ".join(PROTECTED)}
- Keep the change small and focused on this one task. No visual or layout changes unless the task needs them.
- The deliverable is a change that passes the gates (Douglas, 5 Nov 2026: 57 of the first 78 merged agent pull requests were findings only). Investigate as far as you must, then ship the change the evidence supports; a dated note instead of a change is right only when the evidence fails the gates or the task is a report by nature. Say in the report which of the two it is.
- Verify: python3 nametest.py, and python3 build.py --days 2 --no-topup --no-odds if you touched the football pipeline. Restore bot-written files the build overwrote.
- Add an entry at the top of RELEASES.md in the existing style, marked "(tag pending)", with What changed / Evidence / Files / Not changed / Roll back. For a significant finding add a dated note in claude/ in the style of the existing ones.

When finished, write two files:
1. /tmp/office-agent/report.md: the pull request description (what and why, evidence with the actual numbers, files, what was not changed, how to roll back).
2. /tmp/office-agent/meta.json: {{"type": "model|data|code|docs|ui", "gates": "passed|failed|n/a", "automerge": true or false, "summary": "one sentence for the office stand-up"}}
Nobody reviews your pull request: if the checks pass (python3 nametest.py, python3 -m unittest discover -s tests, the build when you touch the pipeline, and the independent Evaluation, which needs a pass for any model change) it merges straight away. So only change code you are confident is right, never change model numbers unless every gate passed (a model change with gates other than passed is closed, not merged), and when in doubt ship the write-up instead of the change. Set automerge to false only if you believe the change should not ship; it will then be closed with your report kept."""
    print(f"Task: {key} -> {name} ({role}): {title}")
    emit(skip="0", key=key, owner=owner, title=title, prompt=prompt)

if __name__ == "__main__":
    main()
