"""The nightly Card review issue (tools/card_review_post.py): the legs-by-sport
section from the record, with the sport-off tripwire (9 Nov 2026). gh is
stubbed; nothing is posted. Standard library only."""
import os, sys, unittest
from unittest import mock
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import card_review_post as P

# 28 Nov 2026: review_body runs the replay from 10 Nov in-process
# (clean_window_reports); these tests feed their own replay files and stay
# off the real archive. The section itself is tested in CleanWindow below.
_REAL_CLEAN_WINDOW = P.clean_window_reports
P.clean_window_reports = lambda *a, **k: ({}, {})
# 9 Dec 2026 (evening): and the held read of the gated variants (held_reports)
P.held_reports = lambda *a, **k: {}

# 17 Dec 2026: the sections that read the archived pool, the ledger's star
# picks and the ties index took 271 s of the suite's 314 s here (each
# P.main() rebuilt them from the repo's real archive, 13 to 27 s a test).
# These tests read the body's other sections; each heavy section has its own
# test file (test_edge_sports, test_card_funnel, test_card_ties,
# test_star_record). Stubbed for this module only, restored after it.
_HEAVY = ("edge_section", "funnel_section", "ties_section", "star_section")
_REAL_HEAVY = {}


def setUpModule():
    for name in _HEAVY:
        _REAL_HEAVY[name] = getattr(P, name)
        setattr(P, name, lambda *a, **k: [])


def tearDownModule():
    for name, fn in _REAL_HEAVY.items():
        setattr(P, name, fn)


def post_with(record):
    files = {"groupings-record.json": record}
    posted = []
    with mock.patch.object(P, "load", side_effect=lambda p: files.get(p, {})), \
         mock.patch.object(P, "gh", side_effect=lambda *a: posted.append(a) or {}), \
         mock.patch("builtins.print"):
        P.main()
    body = next(x for a in posted for x in a if isinstance(x, str) and x.startswith("body="))
    return body


class LegsBySport(unittest.TestCase):
    def test_table_and_the_rule_when_nothing_fired(self):
        body = post_with({"cardLegsBySport": {"tennis": {"legs": 40, "landed": 22, "rate": 0.55, "quoted": 0.7083, "z": -2.23, "tripwire": False}}})
        self.assertIn("| tennis | 40 | 22 (55%) | 71% | -2.23 | no |", body)
        self.assertIn("A sport comes off the Card at 50+ legs", body)
        self.assertNotIn("Tripwire fired", body)

    def test_fired_names_the_sport(self):
        body = post_with({"cardLegsBySport": {"tennis": {"legs": 52, "landed": 29, "rate": 0.5577, "quoted": 0.71, "z": -2.4, "tripwire": True}}})
        self.assertIn("**Tripwire fired for tennis", body)
        self.assertIn("`CARD_SPORTS_OFF`", body)

    def test_floor_line_for_a_sport_with_its_own_floor(self):
        t = {"legs": 41, "landed": 23, "rate": 0.561, "quoted": 0.71, "z": -2.13, "tripwire": False, "tripwireAll": False,
             "floor": 0.85, "atFloor": {"legs": 0, "landed": 0, "rate": None, "quoted": None, "z": None, "tripwire": False}}
        body = post_with({"cardLegsBySport": {"tennis": t}})
        self.assertIn("tennis at today's 85% floor (the legs the sport-off test counts): none yet", body)
        t["atFloor"] = {"legs": 4, "landed": 3, "rate": 0.75, "quoted": 0.88, "z": -0.8, "tripwire": False}
        self.assertIn("3 of 4 landed (75%) v 88% quoted, z -0.8", post_with({"cardLegsBySport": {"tennis": t}}))

    def test_no_section_without_the_tally(self):
        body = post_with({})
        self.assertNotIn("Legs by sport", body)


class Gate(unittest.TestCase):
    def rep(self, **variants):
        base = {"groups": 40, "won": 18, "expected": 15.0, "return": 1.1, "emptyDays": 2}
        return {"from": "2026-11-10", "to": "2026-11-30", "days": 21,
                "variants": {"live": dict(base, legs=130), **{k: dict(base, **v) for k, v in variants.items()}}}

    def test_legs_gate_not_groups(self):
        r = self.rep(short={"legs": 99, "pWorse": 0.1, "vsLivePerDay": 0.5}, uncapped={"legs": 140, "pWorse": 0.2, "vsLivePerDay": 0.3},
                     opp7={"legs": 200, "pWorse": 0.4, "vsLivePerDay": 0.3}, rule5={"legs": 200, "pWorse": 0.1, "vsLivePerDay": -0.2})
        self.assertEqual([v for v, _ in P.candidates(r)], ["uncapped"])

    def test_review_lines(self):
        r = self.rep(short={"legs": 60, "pWorse": 0.05, "vsLivePerDay": 1.2}, uncapped={"legs": 140, "pWorse": 0.2, "vsLivePerDay": 0.3})
        files = {"card-replay.json": r}
        posted = []
        with mock.patch.object(P, "load", side_effect=lambda p: files.get(p, {})), \
             mock.patch.object(P, "gh", side_effect=lambda *a: posted.append(a) or {}), \
             mock.patch.object(P, "funnel_section", return_value=[]), mock.patch("builtins.print"):
            P.main()
        body = next(x for a in posted for x in a if isinstance(x, str) and x.startswith("body="))
        self.assertIn("p(worse) <= 0.30 on 100+ legs):** uncapped", body)
        self.assertIn("under the 100-leg gate (watch, do not act): short (60 legs)", body)
        self.assertIn("| short | 40 | 18 | 15.0 | 60 |", body)


class PriceTimingLines(unittest.TestCase):
    def test_settled_and_not_started(self):
        # 10 Nov 2026 (#156): the singles return first v last, the day-resampled p, unstarted legs counted
        pt = {"legs": 107, "lastAfterStart": 0, "notStarted": 5, "carried": 3, "carriedBySport": {"football": 3},
              "timing": {"n": 107, "drifted": 52, "shortened": 41, "unchanged": 14, "meanMovePct": 1.76, "pNoDrift": 0.003, "read": "take the price late"},
              "settled": {"n": 104, "won": 69, "returnFirstPct": -7.21, "returnLastPct": -5.26, "lateGainPct": 1.95, "pLateNoBetter": 0.011, "read": "take the price late"}}
        files = {"price-timing.json": pt}
        posted = []
        with mock.patch.object(P, "load", side_effect=lambda p: files.get(p, {})), \
             mock.patch.object(P, "gh", side_effect=lambda *a: posted.append(a) or {}), \
             mock.patch.object(P, "funnel_section", return_value=[]), mock.patch("builtins.print"):
            P.main()
        body = next(x for a in posted for x in a if isinstance(x, str) and x.startswith("body="))
        self.assertIn("(take the price late), day-resampled p(no drift) 0.003", body)
        self.assertIn("singles on 104 settled legs (69 won): -7.21% at the first price, -5.26% at the last pre-start price, late +1.95 points, p(late no better) 0.011", body)
        self.assertIn("not started yet, left out until their last price is in: 5 leg(s)", body)
        self.assertIn("left out: 3 leg(s) whose last price is the first copy carried forward, no later read (a feed lapse) (football 3)", body)   # 1 Dec 2026


class OncePerDay(unittest.TestCase):
    """10 Nov 2026: a missed 03:40 run is caught by a later schedule, so a
    day that already has its review posts nothing more."""
    def run_with(self, issues, force=None):
        posted = []
        def fake(*a):
            if a and isinstance(a[0], str) and a[0].startswith(f"repos/{P.REPO}/issues?"):
                return issues
            posted.append(a); return {}
        env = {"FORCE_POST": force} if force else {}
        with mock.patch.object(P, "load", side_effect=lambda p: {}), \
             mock.patch.object(P, "gh", side_effect=fake), \
             mock.patch.dict(os.environ, env), mock.patch("builtins.print"):
            P.main()
        return [a for a in posted if a and a[0] == "-X" and a[2].endswith("/issues")]

    def test_posts_when_today_is_missing(self):
        self.assertEqual(len(self.run_with([{"title": "Card review 2000-01-01"}])), 1)

    def test_skips_when_today_is_posted(self):
        self.assertEqual(self.run_with([{"title": f"Card review {P.today}"}]), [])

    def patches(self, issues):
        posted = []
        def fake(*a):
            if a and isinstance(a[0], str) and a[0].startswith(f"repos/{P.REPO}/issues?"):
                return issues
            posted.append(a); return {}
        with mock.patch.object(P, "load", side_effect=lambda p: {}), \
             mock.patch.object(P, "gh", side_effect=fake), \
             mock.patch.dict(os.environ, {}), mock.patch("builtins.print"):
            P.main()
        return [a for a in posted if a and a[0] == "-X" and a[1] == "PATCH"]

    def test_a_later_run_refreshes_a_stale_body(self):
        """16 Nov 2026: the review posted at 12:02, tune.yml committed the
        football-data paired read at 13:16, and the 19:41 run posted nothing,
        so the day's issue said "no paired season read on file yet"."""
        got = self.patches([{"title": f"Card review {P.today}", "number": 7, "body": "old body"}])
        self.assertEqual(len(got), 1)
        self.assertTrue(got[0][2].endswith("/issues/7"))
        self.assertIn("Refreshed", got[0][4])

    def test_an_unchanged_body_is_left_alone(self):
        posted = []
        def fake(*a):
            if a and isinstance(a[0], str) and a[0].startswith(f"repos/{P.REPO}/issues?"):
                return [{"title": f"Card review {P.today}", "number": 7, "body": P.refreshed(body, "2026-11-16 19:41")}]
            posted.append(a); return {}
        with mock.patch.object(P, "load", side_effect=lambda p: {}), \
             mock.patch.object(P, "gh", side_effect=lambda *a: {}), mock.patch("builtins.print"):
            body = P.review_body()
        with mock.patch.object(P, "load", side_effect=lambda p: {}), \
             mock.patch.object(P, "gh", side_effect=fake), mock.patch("builtins.print"):
            P.main()
        self.assertEqual([a for a in posted if a and a[0] == "-X"], [])

    def test_strip_refreshed_line(self):
        self.assertEqual(P.unrefreshed(P.refreshed("a\nb", "2026-11-16 19:41")), "a\nb")

    def test_force_posts_anyway(self):
        self.assertEqual(len(self.run_with([{"title": f"Card review {P.today}"}], force="1")), 1)

    def test_an_unreadable_listing_still_posts(self):
        self.assertEqual(len(self.run_with(None)), 1)


class CoverageAndKelly(unittest.TestCase):
    def test_coverage_names_the_gap(self):
        rep = {"from": "2026-10-30", "to": "2026-11-09", "variants": {"live": {"groups": 0}}}
        rec = {"days": [{"date": "2026-10-31", "groups": [{"name": "Card 2x"}, {"name": "Card 3x"}, {"name": "Card 2x", "wide": True}]},
                        {"date": "2026-10-20", "groups": [{"name": "Card 2x"}]}, {"date": "2026-11-01", "groups": [{"name": "Double"}]}]}
        out = P.coverage_lines(rep, rec)
        self.assertEqual(len(out), 1)
        self.assertIn("holds **2** live Card groups", out[0])
        self.assertIn("rebuilt 0", out[0])

    def test_coverage_quiet_without_record(self):
        self.assertEqual(P.coverage_lines({"from": "a", "to": "b", "variants": {"live": {"groups": 3}}}, {}), [])

    def test_kelly_under_quote_says_no_stake(self):
        line = P.kelly_line({"landedOverExpected": 0.942, "quarterKelly": {"median": 0, "p95Drawdown": 0}, "halfKelly": {"median": 0, "p95Drawdown": 0}})
        self.assertIn("stakes nothing", line)
        self.assertNotIn("0%", line)

    def test_kelly_above_quote_prints_numbers(self):
        line = P.kelly_line({"landedOverExpected": 1.2, "quarterKelly": {"median": 0.05, "p95Drawdown": 0.1}, "halfKelly": {"median": 0.08, "p95Drawdown": 0.2}})
        self.assertIn("quarter Kelly: median +5.0%", line)


class ContextCheck(unittest.TestCase):
    """11 Nov 2026: the context check by verdict, and its pre-registered review
    at 30 settled "against" picks (claude/context-check-2026-11-11.md)."""
    def t(self, legs, landed, model, fair=0.7):
        return {"legs": legs, "landed": landed, "rate": round(landed / legs, 4), "model": model, "fair": fair, "zModel": 0.1}

    def test_table_and_waiting(self):
        body = post_with({"cardContext": {"clear": self.t(10, 8, 0.72), "against": self.t(4, 2, 0.70, None)}})
        self.assertIn("## The context check", body)
        self.assertIn("| clear | 10 | 8 (80%) | 72% | 70% | 0.1 |", body)
        self.assertIn("| against | 4 | 2 (50%) | 70% | n/a | 0.1 |", body)
        self.assertIn("(4 so far)", body)
        self.assertNotIn("tripwire fired", body)

    def test_fires_when_against_lands_at_or_above_model(self):
        body = post_with({"cardContext": {"against": self.t(30, 22, 0.70)}})
        self.assertIn("**Context tripwire fired: 30", body)
        self.assertIn("`CARD_CONTEXT = False`", body)

    def test_stays_when_against_lands_under(self):
        body = post_with({"cardContext": {"against": self.t(31, 15, 0.70)}})
        self.assertIn("so the veto stays", body)
        self.assertNotIn("tripwire fired", body)

    def test_no_section_without_reads(self):
        self.assertNotIn("context check", post_with({}))


class BothSidesOfTheGate(unittest.TestCase):
    """12 Nov 2026: the pool read beside the football-data seasons, so a pool
    lead the seasons refused is not read as a candidate."""
    REP = {"variants": {"live": {"legs": 24},
                        "m7under5": {"legs": 45, "vsLivePerDay": 2.1, "pWorse": 0.01},
                        "m7core": {"legs": 12, "vsLivePerDay": 0.9, "pWorse": 0.2},
                        "good": {"legs": 120, "vsLivePerDay": 0.5, "pWorse": 0.1},
                        "short": {"legs": 0, "vsLivePerDay": 0.44, "pWorse": 0.2}}}
    HIST = {"seasons": {"fit": {"season": "2025-26", "cardM7Paired": {
                "m7under5": {"perDay": -0.41, "pWorse": 0.96, "identical": False},
                "m7core": {"perDay": 0.0, "pWorse": None, "identical": True},
                "good": {"perDay": 0.2, "pWorse": 0.2, "identical": False}}},
            "check": {"season": "2026-27", "cardM7Paired": {
                "m7under5": {"perDay": -0.34, "pWorse": 0.62, "identical": False},
                "m7core": {"perDay": 0.0, "pWorse": None, "identical": True},
                "good": {"perDay": 0.1, "pWorse": 0.25, "identical": False}}}}}

    def test_refused_on_seasons(self):
        out = "\n".join(P.fd_gate_lines(self.REP, self.HIST))
        self.assertIn("| m7under5 | +2.10 | 0.01 | 45 | -0.41, 0.96 | -0.34, 0.62 | fails: pool 45 legs of 100, football-data 2025-26, 2026-27 |", out)
        self.assertIn("not a candidate however the pool reads: m7under5.", out)

    def test_identical_has_no_read(self):
        self.assertIn("| m7core | +0.90 | 0.2 | 12 | identical | identical | no football-data read", "\n".join(P.fd_gate_lines(self.REP, self.HIST)))

    CLOSE = {"variants": {"live": {"legs": 20}, "good": {"legs": 110, "vsLivePerDay": 0.3, "pWorse": 0.2}}}

    def test_full_pass_says_act(self):
        out = "\n".join(P.fd_gate_lines(self.REP, self.HIST, rep_close=self.CLOSE))
        self.assertIn("| good | +0.50 | 0.1 | 120 | +0.20, 0.2 | +0.10, 0.25 | **passes** |", out)
        self.assertIn("**Full gate passed: good (ahead at both", out)

    def test_behind_at_the_last_price_is_not_a_pass(self):
        # 15 Dec 2026: `ladder` passed at the first price, -1.04 a day at the last
        close = {"variants": {"good": {"legs": 112, "vsLivePerDay": -1.04, "pWorse": 0.977}}}
        out = "\n".join(P.fd_gate_lines(self.REP, self.HIST, rep_close=close))
        self.assertIn("| good | +0.50 | 0.1 | 120 | +0.20, 0.2 | +0.10, 0.25 | fails: at the last pre-start price v live -1.04 a day, p(worse) 0.977, 112 legs |", out)
        self.assertNotIn("Full gate passed", out)

    def test_no_last_price_read_is_not_yet_a_pass(self):
        out = "\n".join(P.fd_gate_lines(self.REP, self.HIST))
        self.assertIn("Gate passed at the first price: good. No last-price replay tonight", out)
        self.assertNotIn("Full gate passed", out)

    def test_one_season_missing_fails(self):
        h = {"seasons": {"fit": self.HIST["seasons"]["fit"]}}
        self.assertIn("fit and check not both on file", "\n".join(P.fd_gate_lines(self.REP, h)))

    def test_identical_on_the_pool_is_not_behind(self):
        rep = {"variants": {"live": {"legs": 36}, "comp3": {"legs": 36, "vsLivePerDay": 0.0, "pWorse": None}}}
        h = {"seasons": {"fit": {"season": "2025-26", "cardM7Paired": {"comp3": {"perDay": 0.11, "pWorse": 0.0, "identical": False}}},
                         "check": {"season": "2026-27", "cardM7Paired": {"comp3": {"perDay": 0.0, "pWorse": None, "identical": True}}}}}
        out = "\n".join(P.fd_gate_lines(rep, h))
        self.assertIn("identical to live on the pool", out)
        self.assertNotIn("behind on the pool", out)
        self.assertIn("football-data 2026-27 identical", out)

    def test_nothing_on_file(self):
        self.assertIn("no paired season read on file yet", P.fd_gate_lines(self.REP, {})[0])

    def test_empty_variant_named_apart(self):
        v = {k: {"groups": 0, "won": 0, "expected": 0, "return": None, "emptyDays": 1, **r} for k, r in self.REP["variants"].items()}
        files = {"card-replay.json": {"from": "2026-11-01", "to": "2026-11-02", "days": 2, "variants": v}}
        posted = []
        with mock.patch.object(P, "load", side_effect=lambda p: files.get(p, {})), \
             mock.patch.object(P, "gh", side_effect=lambda *a: posted.append(a) or {}), \
             mock.patch.object(P, "funnel_section", return_value=[]), mock.patch.object(P, "edge_section", return_value=[]), \
             mock.patch("builtins.print"):
            P.main()
        body = next(x for a in posted for x in a if isinstance(x, str) and x.startswith("body="))
        self.assertIn("Built nothing on these days, so ahead of live only by live's losses (not a read): short.", body)
        watch = next(l for l in body.splitlines() if l.startswith("Ahead of live but under"))
        self.assertNotIn("short", watch)


class ContextPause(unittest.TestCase):
    """14 Nov 2026: a paused context check is said in bold."""
    def test_pause_line(self):
        from datetime import datetime, timezone
        now = datetime(2026, 11, 14, 3, 40, tzinfo=timezone.utc)
        out = P.context_pause_line({"2026-11-14": 6, "pausedUntil": "2026-12-01T00:00Z"}, now)
        self.assertTrue(out and out[0].startswith("**The context check is paused until 2026-12-01T00:00Z"))
        self.assertEqual(P.context_pause_line({"pausedUntil": "2026-11-01T00:00Z"}, now), [])
        self.assertEqual(P.context_pause_line({"2026-11-14": 6}, now), [])
        self.assertEqual(P.context_pause_line({}, now), [])


def _cw(v, d=None):
    return {"from": "2026-11-10", "to": "2026-11-28", "days": 19, "variants": v}


class CleanWindow(unittest.TestCase):
    """28 Nov 2026: the real-price window (from 10 Nov) at both prices."""
    LIVE = {"groups": 10, "won": 4, "expected": 4.2, "legs": 30, "return": 0.988}

    def test_rules_rows_and_ahead_at_both(self):
        first = _cw({"live": self.LIVE,
                     "rule13": {"groups": 35, "won": 14, "expected": 13.95, "legs": 105, "return": 0.938, "vsLivePerDay": -0.23, "pWorse": 0.677, "daysDiffer": 18, "legsDiffer": 105},
                     "pay15": {"groups": 12, "won": 10, "expected": 7.18, "legs": 24, "return": 1.41, "vsLivePerDay": 1.01, "pWorse": 0.074, "daysDiffer": 10, "legsDiffer": 24},
                     "ladder": {"groups": 15, "won": 8, "expected": 6.2, "legs": 41, "return": 1.26, "vsLivePerDay": 0.81, "pWorse": 0.107, "daysDiffer": 10, "legsDiffer": 41}})
        last = _cw({"live": self.LIVE,
                    "rule13": {"groups": 34, "won": 13, "expected": 13.67, "legs": 102, "return": 0.874, "vsLivePerDay": -0.32, "pWorse": 0.708, "daysDiffer": 19, "legsDiffer": 102},
                    "pay15": {"groups": 15, "won": 10, "expected": 8.94, "legs": 30, "return": 1.178, "vsLivePerDay": 0.71, "pWorse": 0.135, "daysDiffer": 11, "legsDiffer": 30},
                    "ladder": {"groups": 15, "won": 3, "expected": 6.8, "legs": 41, "return": 0.46, "vsLivePerDay": -1.05, "pWorse": 0.9, "daysDiffer": 13, "legsDiffer": 41}})
        body = "\n".join(P.clean_window_section(first, last))
        self.assertIn("## The Card from 2026-11-10", body)
        self.assertIn("| rule13 | 35 | 14 / 13.95 | -6.2% | -0.23 | 0.677 | 34 | 13 / 13.67 | -12.6% | -0.32 | 0.708 | 18 / 105 · 19 / 102 |", body)
        self.assertIn("| ladder |", body)   # ahead at the first price: shown
        self.assertIn("Ahead of live at both prices: pay15", body)
        self.assertNotIn("ladder (differs", body)   # behind at the last: not named ahead
        self.assertIn("under the 100-leg gate", body)
        self.assertIn("Behind live at both prices: rule13.", body)

    def test_rule6_family_and_empty_variants_are_not_candidates(self):
        ahead = {"groups": 5, "won": 3, "expected": 2, "legs": 15, "return": 1.3, "vsLivePerDay": 0.7, "pWorse": 0.1, "daysDiffer": 4, "legsDiffer": 15}
        v = {"live": self.LIVE, "under8": dict(ahead, base="rule6"),
             "short": dict(ahead, groups=0, legs=0, legsDiffer=0)}
        body = "\n".join(P.clean_window_section(_cw(v), _cw(v)))
        self.assertNotIn("| under8 |", body)
        self.assertNotIn("| short |", body)
        self.assertIn("No variant is ahead of live at both prices", body)

    def test_no_differing_legs_is_not_ahead_and_a_total_loss_shows(self):
        v1 = {"live": self.LIVE, "m7opp5": {"groups": 8, "won": 4, "expected": 3.4, "legs": 24, "return": 1.2, "vsLivePerDay": 0.44, "pWorse": 0.0, "daysDiffer": 3, "legsDiffer": 3},
              "lost": {"groups": 3, "won": 0, "expected": 1.2, "legs": 9, "return": 0.0, "vsLivePerDay": -0.5, "pWorse": 0.9, "daysDiffer": 3, "legsDiffer": 9}}
        v2 = {"live": self.LIVE, "m7opp5": {"groups": 5, "won": 2, "expected": 2.3, "legs": 15, "return": 0.95, "vsLivePerDay": 0.40, "pWorse": 0.0, "daysDiffer": 1, "legsDiffer": 0}}
        body = "\n".join(P.clean_window_section(_cw(v1), _cw(v2), rules=("lost",)))
        self.assertIn("No variant is ahead of live at both prices", body)
        self.assertIn("| lost | 3 | 0 / 1.2 | -100.0% |", body)

    def test_footer_after_the_review_day(self):
        v = _cw({"live": self.LIVE})
        self.assertIn("no Card rule changes before the 30 Nov read", "\n".join(P.clean_window_section(v, v, today_="2026-11-30")))
        body = "\n".join(P.clean_window_section(v, v, today_="2026-12-01"))
        self.assertNotIn("before the 30 Nov read", body)
        self.assertIn("the 30 Nov read is held; a change goes to Douglas with the numbers", body)

    def test_nothing_when_the_replay_could_not_run(self):
        self.assertEqual(P.clean_window_section({}, {}), [])


if __name__ == "__main__":
    unittest.main()


class CloseOlder(unittest.TestCase):
    def run_main(self, open_issues, created={"number": 600}):
        calls = []
        def gh(*a):
            calls.append(a)
            if a and "state=open" in a[0]: return open_issues
            if a and a[0] == "-X" and a[1] == "POST" and a[2].endswith("/issues"): return created
            return None
        with mock.patch.object(P, "load", return_value={}), mock.patch.object(P, "gh", side_effect=gh), \
             mock.patch("builtins.print"):
            try:
                P.main()
            except SystemExit:
                # 16 Dec 2026: a refused review post ends the step red
                self.exited = True
        return [a[2].rsplit("/", 1)[1] for a in calls if a[:2] == ("-X", "PATCH") and "state=closed" in a]

    def test_older_reviews_closed_once_tonights_is_posted(self):
        title = f"Card review {P.today}"
        got = self.run_main([{"number": 600, "title": title}, {"number": 492, "title": "Card review 2026-11-21"},
                             {"number": 476, "title": "Card review 2026-11-22"},
                             {"number": 500, "title": "Card integrity: 2 finding(s) on 2026-11-23"}])
        self.assertEqual(got, ["492", "476"])

    def test_nothing_closed_when_the_post_failed(self):
        self.assertEqual(self.run_main([{"number": 476, "title": "Card review 2026-11-22"}], created=None), [])
        self.assertTrue(getattr(self, "exited", False))


class HeldSection(unittest.TestCase):
    """9 Dec 2026 (evening): the gated variants as the page holds the Card."""
    def _x(self, held, day):
        t = {"groups": 4, "won": 2, "expected": 1.7, "return": 0.1}
        return {"held": t, "heldVsLive": dict(held, daysDiffer=3, legsDiffer=9),
                "day": t, "dayVsLive": dict(day, daysDiffer=3, legsDiffer=9)}

    def test_names_leads_that_only_the_day_read_shows(self):
        res = {"from": "2026-10-30", "to": "2026-12-08", "variants": {
            "pay15": self._x({"perDay": 0.3, "pWorse": 0.32}, {"perDay": 0.77, "pWorse": 0.02}),
            "comp3": self._x({"perDay": 0.37, "pWorse": 0.09}, {"perDay": 0.56, "pWorse": 0.05}),
            "rule13": {"skipped": "two-day groups"}}}
        body = "\n".join(P.held_section(res))
        self.assertIn("| pay15 | 4 | 2 / 1.7 | +10.0% | +0.30 | 0.32 | 3 / 9 | +0.77 | 0.02 |", body)
        self.assertIn("Ahead of live both ways (p(worse) 0.30 or under): comp3.", body)
        self.assertIn("Ahead on the day read only, not as the page holds the Card: pay15.", body)
        self.assertIn("Read on the day replay only: rule13 (two-day groups).", body)

    def test_nothing_without_a_read(self):
        self.assertEqual(P.held_section({}), [])


class FitBody(unittest.TestCase):
    """16 Dec 2026: GitHub refuses an issue body over 65,536 characters; the
    day's review ran to 65,568 and none of six runs posted it."""
    def body(self):
        return "# Card review\n\n## Integrity: 0\n\n" + "\n\n".join(
            f"## Section {i}\n\n" + ("x" * 900) for i in range(10))

    def test_short_body_unchanged(self):
        b = self.body()
        self.assertEqual(P.fit_body(b, limit=len(b)), b)

    def test_long_body_drops_whole_sections_from_the_end(self):
        b = self.body()
        out = P.fit_body(b, limit=5000, url="https://x/runs/1")
        self.assertLessEqual(len(out), 5000)
        self.assertIn("## Integrity: 0", out)
        self.assertIn("## Section 0", out)
        self.assertNotIn("## Section 9\n", out)
        self.assertIn("Sections left out here:", out)
        self.assertIn("Section 9", out.split("Sections left out here:")[1])
        self.assertIn("https://x/runs/1", out)
        self.assertNotIn("x" * 901, out)

    def test_one_huge_section_is_cut_hard(self):
        out = P.fit_body("# T\n\n## A\n\n" + "y" * 10000, limit=3000)
        self.assertLessEqual(len(out), 3000)
        self.assertIn("Cut to fit the issue", out)

    def test_real_limit_leaves_room_for_the_refreshed_line(self):
        b = "# T\n\n" + "\n\n".join(f"## S{i}\n\n" + "z" * 5000 for i in range(14))
        out = P.refreshed(P.fit_body(b), "2026-12-16 12:00")
        self.assertLess(len(out), 65536)

    def test_a_refused_post_fails_the_run(self):
        files = {"groupings-record.json": {}}
        def gh(*a):
            return [] if a and "issues?" in a[0] else None
        with mock.patch.object(P, "load", side_effect=lambda p: files.get(p, {})), \
             mock.patch.object(P, "gh", side_effect=gh), mock.patch("builtins.print"):
            with self.assertRaises(SystemExit):
                P.main()
