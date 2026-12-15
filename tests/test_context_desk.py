"""6 Dec 2026 (Douglas: "Can I have it for all list picks above 70%?"): the
context desk. A scheduled Claude session on his plan reads every Daily List
and reserve pick at 70%+ with web search (tools/context_desk.py tells it
which, gives it the rubric and takes the reads back), pushes them to the
`context-desk` branch, and the build takes a desk read newer than the stored
verdict (context_review.desk_load, desk_read) without spending the API key.
No network."""
import json, os, sys, tempfile, unittest
from datetime import datetime, timedelta, timezone
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "tools"))
import context_review as CX
import context_desk as D
import groupings as G

NOW = datetime(2026, 12, 5, 6, 40, tzinfo=timezone.utc)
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

def item(home, conf, start="2026-12-05T19:45:00Z", sport="football", list_=True, px=1.33, **kw):
    return dict({"sport": sport, "home": home, "away": "Opp", "pick": home, "comp": "League", "confidence": conf,
                 "start": start, "timed": True, "list": list_, "reserve": not list_, "px": px}, **kw)


class Board(unittest.TestCase):
    def patched(self, today, tomorrow=()):
        days = {"2026-12-05": list(today), "2026-12-06": list(tomorrow)}
        return mock.patch.multiple(D.DL, pinned=lambda day, arch, now, **k: [dict(i) for i in days.get(day, [])],
                                   read_archives=lambda day, here: [], ledger_prices=lambda here: {},
                                   attach_prices=lambda items, prices: items)

    def test_list_and_reserve_at_70_still_to_start(self):
        rows = [item("Lens", 0.74, list_=False), item("Toulouse", 0.89), item("Weak", 0.69, list_=False),
                item("Board", 0.85, list=False, reserve=False), item("Gone", 0.90, start="2026-12-05T06:00:00Z"),
                item("Far", 0.88, start="2026-12-06T23:30:00Z")]
        with self.patched(rows):
            got = D.board(NOW)
        self.assertEqual(sorted(p["pick"] for p in got), ["Lens", "Toulouse"])
        lens = next(p for p in got if p["pick"] == "Lens")
        self.assertEqual((lens["key"], lens["tier"], lens["rated"], lens["price"], lens["day"]),
                         ("football|lens|opp", "reserve", 74, 1.33, "2026-12-05"))

    def test_an_untimed_pick_is_read_on_its_day(self):
        with self.patched([item("Girona", 0.80, start="2026-12-05T00:00:00Z", timed=False)]):
            got = D.board(NOW)
        self.assertEqual([(p["pick"], p["start"]) for p in got], [("Girona", None)])

    def test_order_list_first_then_what_is_worth_a_slip(self):
        rows = [item("Res", 0.95, list_=False), item("Short", 0.99, px=1.01), item("NoPrice", 0.97, px=None),
                item("Hoops", 0.93, sport="ncaab"), item("Ball", 0.81)]
        with self.patched(rows), tempfile.TemporaryDirectory() as d:
            todo, more = D.due(NOW, d)
        self.assertEqual([p["pick"] for p in todo], ["Ball", "Hoops", "Short", "NoPrice", "Res"])
        self.assertEqual(more, 0); self.assertTrue(all(p["need"] == "first" for p in todo))

    def test_the_limit_leaves_the_rest_for_the_next_run(self):
        with self.patched([item(f"T{i}", 0.80 + i / 100) for i in range(6)]), tempfile.TemporaryDirectory() as d:
            todo, more = D.due(NOW, d, limit=4)
        self.assertEqual((len(todo), more), (4, 2))

    def test_record_then_due_then_refresh(self):
        rows = [item("Lens", 0.74, list_=False), item("Toulouse", 0.89)]
        with self.patched(rows), tempfile.TemporaryDirectory() as d:
            reads = [{"key": "football|lens|opp", "pick": "Lens", "call": "doubt", "flags": ["absence", "rotation"],
                      "reason": "Edouard is out and Lens play in Europe on Wednesday", "news": "Edouard out", "sources": SRC},
                     {"key": "football|toulouse|opp", "pick": "Toulouse", "call": "doubt", "flags": [], "reason": "fine", "sources": SRC},
                     {"key": "football|nobody|opp", "call": "banker"},
                     {"key": "football|lens|opp", "pick": "Le Havre", "call": "banker"}]
            ok, bad = D.record(reads, NOW, d)
            self.assertEqual([(p["pick"], e["call"]) for p, e in ok], [("Lens", "avoid"), ("Toulouse", "banker")])   # settled from the flags
            self.assertEqual(len(bad), 2); self.assertIn("names 'Le Havre'", bad[1][1])
            data = json.load(open(D.desk_file(d, "2026-12-05")))
            self.assertEqual((data["football|lens|opp"]["by"], data["football|lens|opp"]["reads"], data["football|lens|opp"]["at"]),
                             ("desk", 1, "2026-12-05T06:40:00Z"))
            self.assertEqual(D.due(NOW + timedelta(hours=1), d)[0], [])                      # both read; an avoid is never read again
            noon = datetime(2026, 12, 5, 12, 40, tzinfo=timezone.utc)                        # inside eight hours of 19:45
            todo, _ = D.due(noon, d)
            self.assertEqual([(p["pick"], p["need"]) for p in todo], [("Toulouse", "refresh")])
            self.assertEqual(todo[0]["earlier"]["call"], "banker")
            # the refresh found nothing: the earlier call stands, and it is not asked a third time
            ok, bad = D.record([{"key": "football|toulouse|opp", "call": "unread"}], noon, d)
            self.assertEqual((ok[0][1]["call"], ok[0][1]["reads"], ok[0][1]["reason"]), ("banker", 2, "fine"))
            self.assertEqual(D.due(noon + timedelta(hours=1), d)[0], [])

    def test_a_refresh_adds_a_flag_and_cannot_drop_one_unnamed(self):
        with self.patched([item("Lens", 0.74)]), tempfile.TemporaryDirectory() as d:
            D.record([{"key": "football|lens|opp", "call": "doubt", "flags": ["absence"], "reason": "Edouard is out", "sources": SRC}], NOW, d)
            noon = datetime(2026, 12, 5, 12, 40, tzinfo=timezone.utc)
            ok, _ = D.record([{"key": "football|lens|opp", "call": "banker", "flags": [], "reason": "no new team news"}], noon, d)
            self.assertEqual((ok[0][1]["call"], ok[0][1]["flags"], ok[0][1]["reason"]), ("doubt", ["absence"], "Edouard is out"))

    def test_a_read_for_a_game_under_way_is_refused(self):
        with self.patched([item("Early", 0.80, start="2026-12-05T06:00:00Z")]), tempfile.TemporaryDirectory() as d:
            ok, bad = D.record([{"key": "football|early|opp", "call": "banker"}], NOW, d)
            self.assertEqual((ok, bad[0][1]), ([], "already under way"))

    def test_old_files_are_dropped_and_a_bad_file_is_refused(self):
        with self.patched([item("Lens", 0.74)]), tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "desk"))
            for day in ("2026-11-20", "2026-12-01"):
                json.dump({}, open(D.desk_file(d, day), "w"))
            D.record([{"key": "football|lens|opp", "call": "banker"}], NOW, d)
            self.assertEqual(sorted(os.listdir(os.path.join(d, "desk"))), ["2026-12-01.json", "2026-12-05.json"])
            with self.assertRaises(ValueError): D.record({"key": "x"}, NOW, d)
            with self.assertRaises(ValueError): D.record([{}] * (D.MAX_READS + 1), NOW, d)

    def test_the_brief_carries_every_flag_and_no_percent_sign(self):
        b = D.brief()
        for f in CX.FLAGS: self.assertIn(f'"{f}"', b)
        self.assertIn("do not hedge", b); self.assertNotIn("%", b)


class Build(unittest.TestCase):
    """The build's side: a desk read is cleaned, settled and trusted for nothing else."""
    def leg(self, pick="Lens", **kw):
        return dict({"sport": "football", "event": f"{pick} v Opp", "pick": pick, "home": pick, "away": "Opp",
                     "when": "2026-12-05T19:45:00Z", "date": "2026-12-05", "odds": 1.33, "pModel": 0.74}, **kw)

    def entry(self, **kw):
        return dict({"pick": "Lens", "call": "doubt", "flags": ["absence"], "reason": "Edouard is out", "sources": SRC,
                     "at": "2026-12-05T06:45:00Z", "reads": 1, "by": "desk"}, **kw)

    def test_desk_read_is_settled_again_and_stamped(self):
        desk = {"football|lens|opp": self.entry(call="banker", flags=["absence", "rotation"], reason="x" * 900)}
        v = CX.desk_read(self.leg(), "2026-12-05", desk)
        self.assertEqual((v["call"], v["verdict"], v["rule"], v["by"], v["model"], v["at"]),
                         ("avoid", "against", 2, "desk", "desk", "2026-12-05T06:45:00Z"))      # never the file's own word for it
        self.assertEqual(len(v["reason"]), 300)

    def test_desk_read_refused(self):
        leg = self.leg()
        self.assertIsNone(CX.desk_read(leg, "d", {}))
        self.assertIsNone(CX.desk_read(leg, "d", {"football|lens|opp": self.entry(pick="Le Havre")}))     # the pick changed
        self.assertIsNone(CX.desk_read(leg, "d", {"football|lens|opp": self.entry(at="yesterday")}))
        self.assertIsNone(CX.desk_read(leg, "d", {"football|lens|opp": self.entry(call="maybe")}))
        self.assertIsNone(CX.desk_read(leg, "d", {"football|lens|opp": {"pick": "Lens", "verdict": "against", "at": "2026-12-05T06:45:00Z"}}))
        bad = self.entry(sources=[{"title": "x", "url": "javascript:alert(1)"}], call="avoid", flags=["absence"])
        v = CX.desk_read(leg, "d", {"football|lens|opp": bad})
        self.assertEqual((v["call"], v["sources"]), ("doubt", []))                              # an avoid needs a real source

    def test_desk_load_never_raises_and_is_fetched_once(self):
        CX._DESK.clear()
        n = []
        def fetch(day): n.append(day); return json.dumps({"k": {"pick": "A"}, "junk": 3}).encode()
        self.assertEqual(CX.desk_load("2026-12-05", fetch), {"k": {"pick": "A"}})
        self.assertEqual(CX.desk_load("2026-12-05", fetch), {"k": {"pick": "A"}}); self.assertEqual(n, ["2026-12-05"])
        def down(day): raise OSError("no network")
        self.assertEqual(CX.desk_load("2026-12-06", down), {})
        self.assertEqual(CX.desk_load("2026-12-07", lambda day: b"not json"), {})
        self.assertEqual(CX.desk_load("2026-12-08", lambda day: b"x" * (CX.DESK_MAX_BYTES + 1)), {})
        CX._DESK.clear()

    def test_review_takes_the_desk_read_and_spends_nothing(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(CX, "ARCHIVE", d):
            calls = []
            def post(body): calls.append(body); raise AssertionError("the API must not be asked")
            desk = lambda day: {"football|lens|opp": self.entry()} if day == "2026-12-05" else {}
            l = self.leg(cxNoApi=True); rep = {}
            self.assertEqual(CX.review([l], datetime(2026, 12, 5, 7, 40, tzinfo=timezone.utc), rep, post=post, desk=desk), 0)
            self.assertEqual((l["context"]["call"], l["context"]["by"]), ("doubt", "desk"))
            self.assertTrue(CX.off_slips(l["context"]))
            self.assertEqual((rep["context"]["desk"], rep["context"]["deskNew"]), (1, 1))
            # an API-eligible leg the desk has just read is not due either
            l2 = self.leg(); self.assertEqual(CX.review([l2], datetime(2026, 12, 5, 7, 40, tzinfo=timezone.utc), {}, post=post, desk=desk), 0)
            self.assertEqual(l2["context"]["by"], "desk")

    def test_a_desk_read_only_replaces_an_older_verdict(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(CX, "ARCHIVE", d):
            l = self.leg(cxNoApi=True)
            CX.save("2026-12-05", {CX.key_of(l): {"verdict": "against", "call": "avoid", "rule": 2, "flags": ["absence", "form"],
                                                  "reason": "the API's later read", "at": "2026-12-05T12:00:00Z", "reads": 2}})
            CX.review([l], datetime(2026, 12, 5, 12, 5, tzinfo=timezone.utc), {}, desk=lambda day: {"football|lens|opp": self.entry()})
            self.assertEqual(l["context"]["reason"], "the API's later read")
            # and never one stamped in the future
            l = self.leg("Ajax", cxNoApi=True)
            future = self.entry(pick="Ajax", at="2026-12-06T09:00:00Z")
            CX.review([l], datetime(2026, 12, 5, 12, 5, tzinfo=timezone.utc), {}, desk=lambda day: {"football|ajax|opp": future})
            self.assertNotIn("context", l)

    def test_a_game_after_midnight_is_found_in_the_next_days_file(self):
        # Timberwolves v Clippers, 00:00 UK on Monday 7 Dec: the build's Sunday, the desk's Monday
        l = dict(self.leg("Minnesota Timberwolves"), sport="nba", when="2026-12-07T00:00:00Z")
        e = self.entry(pick="Minnesota Timberwolves", call="banker", flags=[], start="2026-12-07T00:00:00Z", at="2026-12-06T14:50:00Z")
        files = {"2026-12-07": {"nba|minnesota timberwolves|opp": e}}
        v = CX.desk_for(l, "2026-12-06", lambda day: files.get(day, {}))
        self.assertEqual((v["call"], v["by"]), ("banker", "desk"))
        self.assertIsNone(CX.desk_for(l, "2026-12-04", lambda day: files.get(day, {})))
        # the same pair a week on is another game
        later = dict(l, when="2026-12-14T00:00:00Z")
        self.assertIsNone(CX.desk_for(later, "2026-12-13", lambda day: {"nba|minnesota timberwolves|opp": e}))

    def test_a_leg_read_by_the_desk_alone_never_spends_a_call(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(CX, "ARCHIVE", d):
            def post(body): raise AssertionError("the API must not be asked")
            l = self.leg(cxNoApi=True, list=True)
            self.assertEqual(CX.review([l], datetime(2026, 12, 5, 7, 40, tzinfo=timezone.utc), {}, post=post, desk=lambda day: {}), 0)
            self.assertNotIn("context", l)

    def test_which_picks_are_the_desks(self):
        self.assertTrue(G.cx_desk({"list": True, "pModel": 0.78, "est": True}))             # priced or not
        self.assertTrue(G.cx_desk({"reserve": True, "pModel": 0.70}))
        self.assertFalse(G.cx_desk({"reserve": True, "pModel": 0.69}))
        self.assertFalse(G.cx_desk({"pModel": 0.90}))                                       # on neither


if __name__ == "__main__":
    unittest.main()
