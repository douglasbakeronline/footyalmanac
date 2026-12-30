"""6 Dec 2026 (Douglas, after Lens 0-1 Le Havre: "There should have been more
research behind the rating", then "Yes build all"): the context check commits
to a call from named flags (banker / doubt / avoid, or unread), reads every
bettable Daily List and reserve pick inside the Card's old allowance, reads
each pick again on the day, and a doubt is kept off every slip the site
builds. No network."""
import json, os, sys, tempfile, unittest
from datetime import datetime, timedelta, timezone
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import context_review as CX
import groupings as G

NOW = datetime(2026, 12, 5, 0, 53, tzinfo=timezone.utc)
KO = datetime(2026, 12, 5, 19, 45, tzinfo=timezone.utc)
MORNING = datetime(2026, 12, 5, 7, 40, tzinfo=timezone.utc)
SRC = [{"title": "WhoScored preview", "url": "https://www.whoscored.com/matches/1984212/preview"}]



# 15 Dec 2026: these tests pin the doubt as Not for slips, the switch's True
# state; CARD_CONTEXT_DOUBT is False live since the calls tripwire fired
# (tests/test_context_doubt_off.py pins that).
_DOUBT = None
def setUpModule():
    global _DOUBT
    import groupings as _G
    _DOUBT = mock.patch.object(_G, "CARD_CONTEXT_DOUBT", True); _DOUBT.start()
def tearDownModule():
    _DOUBT.stop()

def reply(obj):
    return {"content": [{"type": "server_tool_use", "name": "web_search"},
                        {"type": "text", "text": "Here you go:\n" + json.dumps(obj)}]}


def leg(pick="Racing Club de Lens", when=KO, pm=0.74, **kw):
    return dict({"sport": "football", "event": f"{pick} v Le Havre", "pick": pick, "home": pick, "away": "Le Havre",
                 "comp": "France Ligue 1", "when": when.strftime("%Y-%m-%dT%H:%M:%SZ"), "date": when.date().isoformat(),
                 "odds": 1.33, "pModel": pm}, **kw)


def said(call, flags=(), src=SRC, **kw):
    return CX.parse(reply(dict({"call": call, "flags": list(flags), "reason": "r", "sources": src}, **kw)))


class Calls(unittest.TestCase):
    def test_each_call_keeps_its_old_stored_verdict(self):
        self.assertEqual((said("banker")["verdict"], said("banker")["call"]), ("clear", "banker"))
        self.assertEqual((said("doubt", ["absence"])["verdict"], said("doubt", ["absence"])["call"]), ("caution", "doubt"))
        v = said("avoid", ["rotation"])
        self.assertEqual((v["verdict"], v["call"], v["rule"], v["flags"]), ("against", "avoid", CX.RULE, ["rotation"]))

    def test_a_doubt_with_no_flag_is_a_banker(self):
        # the hedge the old rubric allowed: nine of 5 Dec's eleven reads were "caution"
        self.assertEqual(said("doubt")["call"], "banker")
        self.assertEqual(said("avoid")["call"], "banker")
        self.assertEqual(said("doubt", ["vibes", "gut feeling"])["call"], "banker")      # not flags

    def test_a_banker_with_a_flag_is_a_doubt(self):
        self.assertEqual(said("banker", ["manager"])["call"], "doubt")

    def test_two_flags_are_an_avoid(self):
        # Lens on 5 Dec: striker out, Champions League in four days, a new manager on each bench
        v = said("doubt", ["absence", "rotation", "manager", "absence"])
        self.assertEqual((v["call"], v["flags"]), ("avoid", ["absence", "rotation", "manager"]))

    def test_an_avoid_needs_a_source(self):
        self.assertEqual(said("avoid", ["absence", "form"], src=[])["call"], "doubt")
        self.assertEqual(said("avoid", ["absence"], src=[{"title": "x", "url": "ftp://nope"}])["call"], "doubt")

    def test_no_news_is_unread_not_a_doubt(self):
        v = said("unread")
        self.assertEqual((v["verdict"], v["call"]), (CX.UNREAD, None))
        self.assertFalse(CX.off_slips(v)); self.assertIsNone(CX.call_of(v))

    def test_an_unknown_call_is_refused(self):
        self.assertIsNone(said("probably"))

    def test_an_old_reply_reads_as_before(self):
        v = CX.parse(reply({"verdict": "caution", "reason": "x", "sources": SRC}))
        self.assertEqual(v["verdict"], "caution"); self.assertNotIn("rule", v)
        self.assertIsNone(CX.call_of(v)); self.assertFalse(CX.off_slips(v))       # the old caution hedged

    def test_off_slips_is_a_doubt_or_an_avoid_under_this_rubric(self):
        self.assertTrue(CX.off_slips({"verdict": "caution", "rule": 2}))
        self.assertTrue(CX.off_slips({"verdict": "against", "rule": 2}))
        self.assertFalse(CX.off_slips({"verdict": "clear", "rule": 2}))
        self.assertFalse(CX.off_slips({"verdict": "caution"}))
        self.assertFalse(CX.off_slips(None))

    def test_the_prompt_names_every_flag_and_asks_for_a_plain_reason(self):
        p = CX.prompt(leg())
        for f in CX.FLAGS: self.assertIn(f'"{f}"', p)
        self.assertIn("do not hedge", p); self.assertIn("no percentages", p)
        self.assertNotIn("%", p)
        self.assertIn("74 in 100", p)

    def test_a_refresh_prompt_carries_the_earlier_read(self):
        p = CX.prompt(leg(), {"at": "2026-12-05T00:53:32Z", "call": "doubt", "reason": "Edouard is out", "news": "Edouard groin"})
        self.assertIn("Edouard is out", p); self.assertIn("newer than that", p); self.assertIn("2026-12-05T00:53:32Z", p)


class Due(unittest.TestCase):
    def test_a_list_pick_is_read_again_eight_hours_out(self):
        l = leg(); old = {"at": "2026-12-05T00:53:00Z", "rule": 2, "verdict": "caution"}
        self.assertFalse(CX.due(old, l, datetime(2026, 12, 5, 7, 40, tzinfo=timezone.utc)))     # twelve hours out
        self.assertTrue(CX.due(old, l, datetime(2026, 12, 5, 12, 0, tzinfo=timezone.utc)))      # the noon build: Baidoo's illness was out at 10:18
        again = {"at": "2026-12-05T12:00:00Z", "rule": 2, "verdict": "caution"}
        self.assertFalse(CX.due(again, l, datetime(2026, 12, 5, 17, 0, tzinfo=timezone.utc)))   # once: a list pick has no line-up read

    def test_a_list_pick_is_first_read_on_its_day(self):
        l = leg()                                                               # 19:45 on 5 Dec
        self.assertFalse(CX.due(None, l, datetime(2026, 12, 4, 22, 15, tzinfo=timezone.utc)))   # the night before: not yet
        self.assertTrue(CX.due(None, l, datetime(2026, 12, 5, 7, 40, tzinfo=timezone.utc)))     # the morning build
        self.assertTrue(CX.due(None, leg(cxCard=True), datetime(2026, 12, 4, 22, 15, tzinfo=timezone.utc)))   # the Card reads ahead, as before

    def test_today_before_tomorrow_and_the_list_before_the_reserve(self):
        a = leg("A", pm=0.95, list=True, ukDate="2026-12-06")
        b = leg("B", pm=0.72, reserve=True, ukDate="2026-12-05")
        c = leg("C", pm=0.81, list=True, ukDate="2026-12-05")
        d = leg("D", pm=0.60, cxCard=True, ukDate="2026-12-06")
        self.assertEqual([x["pick"] for x in sorted([a, b, c, d], key=CX.priority)], ["D", "C", "B", "A"])

    def test_a_card_pick_keeps_its_line_up_read_too(self):
        l = leg(cxCard=True); again = {"at": "2026-12-05T12:00:00Z", "rule": 2, "verdict": "clear"}
        self.assertTrue(CX.due(again, l, datetime(2026, 12, 5, 17, 0, tzinfo=timezone.utc)))

    def test_a_verdict_from_the_old_rubric_is_read_again(self):
        self.assertTrue(CX.due({"at": "2026-12-05T00:53:00Z", "verdict": "caution"}, leg(), MORNING))
        self.assertTrue(CX.due({"at": "2026-12-05T00:53:00Z", "verdict": "caution"}, leg(cxCard=True), NOW + timedelta(hours=1)))

    def test_an_avoid_is_not_read_again(self):
        old = {"at": "2026-12-05T00:53:00Z", "rule": 2, "verdict": "against"}
        self.assertFalse(CX.due(old, leg(cxCard=True), datetime(2026, 12, 5, 17, 0, tzinfo=timezone.utc)))


class Reads(unittest.TestCase):
    def run_review(self, legs, now, post, **patch):
        rep = {}
        n = CX.review(legs, now, rep, post=post)
        return n, rep

    def test_list_reads_cost_less_and_have_their_own_share(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(CX, "ARCHIVE", d), \
                mock.patch.object(CX, "DAILY_READS", 8.0), mock.patch.object(CX, "LIST_SHARE", 3.0):
            bodies = []
            def post(body): bodies.append(body); return reply({"call": "banker", "flags": [], "reason": "ok", "sources": SRC})
            cards = [leg(f"C{i}", cxCard=True) for i in range(7)]
            lists = [leg(f"L{i}", list=True) for i in range(12)]
            n, rep = self.run_review(cards + lists, MORNING, post)
            self.assertEqual(sum(1 for l in cards if l.get("context")), 5)        # 8 - 3 units at 1.0 each
            self.assertEqual(sum(1 for l in lists if l.get("context")), 10)       # 3 units at 0.3 each
            self.assertEqual(n, 15)
            self.assertEqual(rep["context"]["listRead"], 10)
            self.assertEqual({b["model"] for b in bodies[:5]}, {CX.MODEL})
            self.assertEqual({b["model"] for b in bodies[5:]}, {CX.CHEAP_MODEL})
            self.assertEqual(bodies[0]["tools"][0]["max_uses"], CX.MAX_SEARCHES)
            self.assertEqual(bodies[-1]["tools"][0]["max_uses"], 3)
            led = CX.ledger_load(); day = MORNING.date().isoformat()
            self.assertAlmostEqual(led[day], 8.0); self.assertAlmostEqual(led[CX.LIST_KEY][day], 3.0)
            # nothing left for either kind later the same day
            more = [leg("C9", cxCard=True), leg("L99", list=True)]
            self.assertEqual(self.run_review(more, MORNING + timedelta(hours=1), post)[0], 0)

    def test_list_picks_before_the_reserve(self):
        a = leg("A", pm=0.90, reserve=True); b = leg("B", pm=0.81, list=True)
        self.assertEqual([x["pick"] for x in sorted([a, b], key=CX.priority)], ["B", "A"])

    def test_the_second_read_is_a_refresh_and_stamps_the_rule(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(CX, "ARCHIVE", d):
            bodies = []
            answers = [{"call": "banker", "flags": [], "reason": "nothing found against Lens", "news": "Edouard out", "sources": SRC},
                       {"call": "doubt", "flags": ["absence"], "reason": "Baidoo is ill and Hazard is left out", "sources": SRC}]
            def post(body): bodies.append(body); return reply(answers[len(bodies) - 1])
            l = leg(list=True)
            self.run_review([l], MORNING, post)
            self.assertEqual((l["context"]["call"], l["context"]["rule"], l["context"]["reads"]), ("banker", 2, 1))
            l2 = leg(list=True)
            self.run_review([l2], datetime(2026, 12, 5, 12, 0, tzinfo=timezone.utc), post)
            self.assertEqual((l2["context"]["call"], l2["context"]["reads"]), ("doubt", 2))
            self.assertIn("nothing found against Lens", bodies[1]["messages"][0]["content"])   # the earlier read is handed on
            self.assertEqual(bodies[1]["tools"][0]["max_uses"], 2)
            self.assertTrue(CX.off_slips(l2["context"]))

    def test_a_refresh_that_finds_nothing_keeps_the_earlier_call(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(CX, "ARCHIVE", d):
            answers = [{"call": "doubt", "flags": ["form"], "reason": "two wins in six", "sources": SRC}, {"call": "unread"}]
            n = []
            def post(body): n.append(1); return reply(answers[len(n) - 1])
            self.run_review([leg(list=True)], MORNING, post)
            noon = datetime(2026, 12, 5, 12, 0, tzinfo=timezone.utc)
            l = leg(list=True); self.run_review([l], noon, post)
            self.assertEqual((l["context"]["call"], l["context"]["reason"], l["context"]["reads"]), ("doubt", "two wins in six", 2))
            l = leg(list=True); self.assertEqual(self.run_review([l], noon + timedelta(hours=1), post)[0], 0)   # not asked a third time

    def test_a_refresh_cannot_wash_a_flag_out_by_not_mentioning_it(self):
        prev = {"call": "doubt", "verdict": "caution", "rule": 2, "flags": ["absence"], "reason": "Edouard is out", "sources": SRC}
        quiet = said("banker", [], reason="No new team news")                    # the second, narrower search saw nothing
        m = CX.merge(prev, quiet)
        self.assertEqual((m["call"], m["verdict"], m["flags"], m["reason"]), ("doubt", "caution", ["absence"], "Edouard is out"))
        worse = said("doubt", ["rotation"], reason="Baidoo is ill and five changes are expected")
        m = CX.merge(prev, worse)
        self.assertEqual((m["call"], m["flags"], m["reason"]), ("avoid", ["absence", "rotation"], "Baidoo is ill and five changes are expected"))
        fit = said("banker", [], cleared=["absence"], reason="Edouard starts")
        m = CX.merge(prev, fit)
        self.assertEqual((m["call"], m["flags"], m["reason"]), ("banker", [], "Edouard starts"))
        self.assertIn('"cleared"', CX.prompt(leg(), prev)); self.assertNotIn('"cleared"', CX.prompt(leg()))
        self.assertIn("Flags it raised: absence", CX.prompt(leg(), prev))

    def test_a_refresh_through_review_keeps_the_earlier_flag(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(CX, "ARCHIVE", d):
            answers = [{"call": "doubt", "flags": ["absence"], "reason": "Edouard is out", "sources": SRC},
                       {"call": "banker", "flags": [], "reason": "No new team news", "sources": []}]
            n = []
            def post(body): n.append(1); return reply(answers[len(n) - 1])
            self.run_review([leg(list=True)], MORNING, post)
            l = leg(list=True); self.run_review([l], datetime(2026, 12, 5, 12, 0, tzinfo=timezone.utc), post)
            c = l["context"]
            self.assertEqual((c["call"], c["reason"], c["reads"], c["at"]), ("doubt", "Edouard is out", 2, "2026-12-05T12:00:00Z"))
            self.assertTrue(CX.off_slips(c))

    def test_an_old_caution_is_read_again_under_the_new_rubric(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(CX, "ARCHIVE", d):
            CX.save("2026-12-05", {CX.key_of(leg()): {"verdict": "caution", "reason": "rotation is a possible risk",
                                                      "at": "2026-12-05T00:10:00Z", "reads": 1}})
            bodies = []
            def post(body): bodies.append(body); return reply({"call": "avoid", "flags": ["absence", "rotation"], "reason": "x", "sources": SRC})
            l = leg(cxCard=True); self.run_review([l], NOW, post)
            self.assertEqual((l["context"]["call"], l["context"]["reads"]), ("avoid", 2))
            self.assertNotIn("An earlier check", bodies[0]["messages"][0]["content"])    # a first read under this rubric
            self.assertEqual(bodies[0]["tools"][0]["max_uses"], CX.MAX_SEARCHES)


class Slips(unittest.TestCase):
    """A doubt is "Not for slips" on the page, so no slip the site builds takes it."""
    def model_leg(self, **kw):
        return dict({"sport": "football", "event": "Ajax v Other", "pick": "Ajax", "home": "Ajax", "away": "Other",
                     "code": "en.1", "comp": "Premier League", "odds": 1.50, "est": False, "fair": 0.64, "pModel": 0.68,
                     "why": None, "hit": 0.8, "opp": 7.0, "when": "2026-12-12T15:00:00Z", "date": "2026-12-12"}, **kw)

    def test_a_doubt_keeps_the_pick_off_the_card(self):
        l = self.model_leg()
        self.assertIsNone(G.card_fault(l))
        l["context"] = {"verdict": "caution", "rule": 2, "call": "doubt", "reason": "the striker is out"}
        self.assertIn("context check calls it a doubt: the striker is out", G.card_fault(l))
        l["context"] = {"verdict": "clear", "rule": 2, "call": "banker"}
        self.assertIsNone(G.card_fault(l))
        l["context"] = {"verdict": "unread", "rule": 2}
        self.assertIsNone(G.card_fault(l))

    def test_an_old_caution_never_vetoes(self):
        l = self.model_leg(context={"verdict": "caution", "reason": "rotation is a possible risk"})
        self.assertIsNone(G.card_fault(l)); self.assertIsNone(G.slips_fault(l))

    def test_the_doubt_veto_can_be_switched_off_and_an_avoid_still_vetoes(self):
        doubt = self.model_leg(context={"verdict": "caution", "rule": 2})
        avoid = self.model_leg(context={"verdict": "against", "rule": 2, "reason": "five starters rested"})
        with mock.patch.object(G, "CARD_CONTEXT_DOUBT", False):
            self.assertIsNone(G.card_fault(doubt)); self.assertIsNone(G.slips_fault(doubt))
            self.assertIsNotNone(G.card_fault(avoid)); self.assertIn("an avoid", G.slips_fault(avoid))
        with mock.patch.object(G, "CARD_CONTEXT", False):
            self.assertIsNone(G.card_fault(doubt)); self.assertIsNone(G.card_fault(avoid))

    def test_the_daily_2x_and_the_list_card_leave_a_doubt_out(self):
        after = datetime(2026, 12, 12, 7, 0, tzinfo=timezone.utc)
        def pick(name, pm, **kw):
            return self.model_leg(event=f"{name} v X", pick=name, home=name, pModel=pm, fair=pm - 0.02, odds=1.45, list=True, **kw)
        a, b, c = pick("A", 0.90), pick("B", 0.88, context={"verdict": "caution", "rule": 2, "reason": "x"}), pick("C", 0.86)
        g = G.daily_group_v1([a, b, c], after)
        self.assertEqual(sorted(l["pick"] for l in g["legs"]), ["A", "C"])
        g = G.list_group([a, b, c], set(), after)
        self.assertEqual(sorted(l["pick"] for l in g["legs"]), ["A", "C"])
        b["context"] = {"verdict": "caution", "reason": "x"}            # the old hedge: still taken, as it was
        self.assertEqual(sorted(l["pick"] for l in G.daily_group_v1([a, b, c], after)["legs"]), ["A", "B"])

    def test_which_picks_are_read(self):
        ok = {"list": True, "odds": 1.33, "pModel": 0.81}
        self.assertTrue(G.cx_wanted(ok))
        self.assertFalse(G.cx_wanted(dict(ok, est=True)))                       # no bookmaker prices it
        self.assertFalse(G.cx_wanted(dict(ok, odds=1.04)))                      # too short to add to a slip
        self.assertFalse(G.cx_wanted(dict(ok, odds=None)))
        self.assertTrue(G.cx_wanted({"reserve": True, "odds": 1.33, "pModel": 0.74}))     # Lens on 5 Dec
        self.assertFalse(G.cx_wanted({"reserve": True, "odds": 1.60, "pModel": 0.64}))
        self.assertFalse(G.cx_wanted({"odds": 1.33, "pModel": 0.82}))           # on neither: Karpaty on 5 Dec
        with mock.patch.object(G, "CX_LIST", False):
            self.assertFalse(G.cx_wanted(ok))

    def test_the_page_gets_the_call_and_its_flags(self):
        l = self.model_leg(context={"verdict": "caution", "rule": 2, "call": "doubt", "flags": ["absence"], "reason": "r",
                                    "at": "2026-12-12T07:40:00Z", "reads": 2, "model": "x"})
        c = list(G.context_page([l]).values())[0]
        self.assertEqual((c["call"], c["flags"], c["rule"], c["reads"], c["verdict"]), ("doubt", ["absence"], 2, 2, "caution"))
        self.assertNotIn("model", c)
        old = list(G.context_page([self.model_leg(context={"verdict": "caution", "reason": "r"})]).values())[0]
        self.assertNotIn("call", old); self.assertNotIn("rule", old)


class Graded(unittest.TestCase):
    def test_the_nightly_review_tallies_the_new_calls_apart(self):
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
        import card_review_post as P
        t = lambda legs, landed, model: {"legs": legs, "landed": landed, "rate": landed / legs, "model": model, "fair": None, "zModel": 0.0}
        self.assertEqual(P.calls_section(None), [])
        out = "\n".join(P.calls_section({"clear": t(40, 33, 0.80), "caution": t(20, 11, 0.75), "against": t(5, 2, 0.72)}))
        self.assertIn("| banker | 40 |", out); self.assertIn("| doubt | 20 |", out); self.assertIn("| avoid | 5 |", out)
        self.assertIn("25 so far", out)
        fired = "\n".join(P.calls_section({"caution": t(40, 34, 0.75), "against": t(12, 10, 0.72)}))
        self.assertIn("Calls tripwire fired", fired)
        stays = "\n".join(P.calls_section({"caution": t(40, 22, 0.75), "against": t(12, 5, 0.72)}))
        self.assertIn("stays", stays)
        whole = "\n".join(P.context_section({"against": t(3, 1, 0.7), "rule2": {"caution": t(2, 1, 0.75)}}))
        self.assertIn("since 11 Nov", whole); self.assertIn("since 6 Dec", whole)

    def test_the_record_splits_the_new_rubric_from_the_old(self):
        def row(i, verdict, rule=None, won=True):
            c = {"verdict": verdict}
            if rule: c["rule"] = rule
            return ("2026-12-06", {"date": "2026-12-06", "event": f"E{i}", "pick": f"P{i}", "sport": "nba", "pModel": 0.75,
                                   "fair": 0.7, "context": c, "_won": won})
        rows = [row(1, "caution"), row(2, "caution", 2, won=False), row(3, "caution", 2), row(4, "clear", 2), row(5, "unread", 2)]
        with mock.patch.object(G, "pool_rows", lambda d: rows), mock.patch.object(G, "name_indexes", lambda idx: ({}, {})), \
                mock.patch.object(G, "settle_pool", lambda l, idx, names: ("won" if l["_won"] else "lost", None)):
            r = G.context_record({}, "x")
        self.assertEqual(r["caution"]["legs"], 3)                       # every caution, as before
        self.assertEqual((r["rule2"]["caution"]["legs"], r["rule2"]["caution"]["landed"]), (2, 1))
        self.assertEqual(r["rule2"]["clear"]["legs"], 1)
        self.assertNotIn("unread", r); self.assertNotIn("unread", r["rule2"])


class Briefing(unittest.TestCase):
    """The pushes at Douglas's betting times never name a doubt as a strongest pick."""
    def test_a_doubt_is_named_apart_with_its_reason(self):
        import notify as N
        def pick(p, pm, cx=None):
            l = {"list": True, "event": f"{p} v X", "pick": p, "pModel": pm, "when": "2026-12-05T19:45:00Z"}
            if cx: l["context"] = cx
            return l
        og = {"pool": {"2026-12-05": [
            pick("Lens", 0.92, {"verdict": "caution", "rule": 2, "reason": "Striker Edouard is out and Lens play in Europe on Wednesday"}),
            pick("Toulouse", 0.89), pick("Utah Valley", 0.87), pick("Old", 0.86, {"verdict": "caution", "reason": "hedge"})]}, "days": []}
        title, body = N.briefing(og, {"days": []}, datetime(2026, 12, 5, 7, 40, tzinfo=timezone.utc), "morning")
        lines = body.split("\n")
        self.assertTrue(lines[0].startswith("Group A: Toulouse")); self.assertNotIn("Lens", lines[0])
        self.assertIn("Not for slips: Lens (Striker Edouard is out", body)
        treble = next(l for l in lines if l.startswith("Model treble"))
        self.assertNotIn("Lens", treble); self.assertIn("Old", treble)        # the old hedge is still a pick
        self.assertIn("4 picks", title)


class OtherSlips(unittest.TestCase):
    """The Bets slip and Scale's groups run after groupings.py and read its calls."""
    def test_off_keys_reads_the_pages_contexts(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(CX.off_keys(d), set())
            json.dump({"contexts": {"football|lens|le havre": {"verdict": "caution", "rule": 2},
                                    "football|ajax|other": {"verdict": "clear", "rule": 2},
                                    "nba|a|b": {"verdict": "caution"}}}, open(os.path.join(d, "groupings.json"), "w"))
            self.assertEqual(CX.off_keys(d), {"football|lens|le havre"})
        self.assertEqual(CX.page_key("football", "Lens", "Le Havre"), G._lb_key("football", "Lens", "Le Havre"))

    def test_the_slip_leaves_a_doubt_out(self):
        import slip as SL
        now = datetime(2026, 12, 5, 8, 0, tzinfo=timezone.utc)
        row = lambda home: {"key": home, "sport": "football", "home": home, "away": "X", "pick": home, "side": "h",
                            "start": "2026-12-05T19:45:00Z", "conf": 0.74, "list": True, "last": {"o": 1.33}}
        rows = [row("Lens"), row("Ajax")]
        with mock.patch.object(SL, "leg_chance", lambda sport, band, rates: (0.80, 0.03, "x")):
            legs, off = SL.candidates("2026-12-05", rows, {}, now, off_keys={CX.page_key("football", "Lens", "X")})
            self.assertEqual([l["pick"] for l in legs], ["Ajax"])
            self.assertEqual(off, {"not for slips (context check)": 1})
            legs, off = SL.candidates("2026-12-05", rows, {}, now)          # the replay passes none
            self.assertEqual(len(legs), 2)

    def test_a_scale_group_leaves_a_doubt_out(self):
        import scale as SC
        now = datetime(2026, 12, 5, 8, 0, tzinfo=timezone.utc)
        pick = lambda h, ch: {"key": h, "sport": "nba", "home": h, "away": "X", "tier": "list", "start": "2026-12-05T19:45:00Z",
                              "chance": ch, "conf": 0.85, "price": 1.5}
        picks = [pick("A", 0.70), pick("B", 0.65), pick("C", 0.60)]
        first = SC.build_groups(picks, now)[0]
        self.assertEqual(first["legs"], ["A", "B"])
        first = SC.build_groups(picks, now, {CX.page_key("nba", "A", "X")})[0]
        self.assertEqual(first["legs"], ["B", "C"])


if __name__ == "__main__":
    unittest.main()
