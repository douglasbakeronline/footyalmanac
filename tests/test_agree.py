"""30 Dec 2026: the Daily List takes a pick the model and the bookmakers both
rate 80%+ (agree.py, claude/list-agreement-2026-12-30.md)."""
import gzip, json, os, sys, tempfile, unittest
from datetime import datetime, timezone
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import agree as AG  # noqa: E402
import build as B  # noqa: E402
import groupings as G  # noqa: E402

NOW = datetime(2026, 12, 31, 9, 0, tzinfo=timezone.utc)


def row(own=True, lst=False, res=False, **kw):
    return dict({"own": own, "list": lst, "reserve": res}, **kw)


class Rule(unittest.TestCase):
    def test_the_price_line(self):
        self.assertTrue(AG.agrees(1.19)); self.assertFalse(AG.agrees(1.20))
        for bad in (None, "", 0, 0.96): self.assertFalse(AG.agrees(bad))

    def test_both_halves_are_needed(self):
        f = lambda r, o: (lambda x: (x["list"], x["reserve"], x.get("why")))(AG.settle(r, o))
        self.assertEqual(f(row(), 1.12), (True, False, None))
        self.assertEqual(f(row(lst=True), 1.30), (False, True, "doubt"))
        self.assertEqual(f(row(lst=True), None), (False, True, "unpriced"))
        self.assertEqual(f(row(own=False, res=True, why="below"), 1.12), (False, True, "below"))
        self.assertEqual(f(row(own=False, why="celtic"), 1.05), (False, False, "celtic"))

    def test_settling_again_at_a_new_price_follows_the_price(self):
        r = AG.settle(row(lst=True), None)
        self.assertTrue(AG.settle(r, 1.10)["list"])
        r = AG.settle(r, 1.40)
        self.assertEqual((r["list"], r["reserve"]), (False, True))

    def test_an_older_row_is_left_alone(self):
        self.assertEqual(AG.settle({"list": True, "reserve": False}, 1.9), {"list": True, "reserve": False})

    def test_a_rejected_pick_still_reaches_the_pool(self):
        self.assertTrue({"doubt", "unpriced"} <= set(G.CLEAN_WHY) & set(B.WHY))


class Files(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(); self.d = self.t.name
        for f in ("groupings-archive", "predictions", "predictions-tennis", "predictions-sports"): os.makedirs(os.path.join(self.d, f))
        legs = [{"sport": "nba", "event": "A v B", "home": "A", "away": "B", "pick": "A", "odds": 1.4, "lastOdds": 1.15, "est": False},
                {"sport": "tennis", "event": "P v Q", "pick": "Q", "odds": 1.1, "est": True}]
        with gzip.open(os.path.join(self.d, "groupings-archive", "pool-2026-12-31.json.gz"), "wt") as f: json.dump({"legs": legs}, f)

    def tearDown(self): self.t.cleanup()

    def page(self, prices, at="2026-12-31T08:55:00Z"):
        with open(os.path.join(self.d, "groupings-data.js"), "w") as f:
            f.write("window.__GROUPINGS__=" + json.dumps({"generated": at, "prices": prices}) + ";")

    def test_the_pools_last_price_never_an_estimate(self):
        t = AG.prices(self.d, NOW)
        self.assertEqual(AG.price(t, "nba", "A", "B", "A", "2026-12-31"), 1.15)
        self.assertIsNone(AG.price(t, "nba", "A", "B", "B"))                      # the other side
        self.assertIsNone(AG.price(t, "nba", "A", "B", "A", "2027-01-20"))        # a rematch
        self.assertIsNone(AG.price(t, "tennis", "P", "Q", "Q"))

    def test_this_builds_prices_come_first_and_a_stale_file_does_not(self):
        self.page({"nba|a|b": {"p": "A", "o": 1.33}})
        self.assertEqual(AG.price(AG.prices(self.d, NOW), "nba", "A", "B", "A"), 1.33)
        self.page({"nba|a|b": {"p": "A", "o": 1.33}}, at="2026-12-29T08:55:00Z")
        self.assertEqual(AG.price(AG.prices(self.d, NOW), "nba", "A", "B", "A"), 1.15)

    def test_the_boards_own_average_stands_in_for_football(self):
        g = {"p": {"h": .86, "d": .1, "a": .04}, "home": {"name": "H"}, "away": {"name": "W"}, "date": "2026-12-31", "own": True,
             "list": False, "reserve": True, "market": {"avg": [1.14, 8, 17]}}
        self.assertTrue(AG.football(g, {})["list"])

    def test_a_started_game_keeps_what_it_was_published_with(self):
        r = lambda i, when: row(lst=False, res=True, id=i, sport="nba", home="A", away="B", pick="A", when=when)
        path = os.path.join(self.d, "predictions-sports", "2026-12-31.json")
        with open(path, "w") as f: json.dump([r(1, "2026-12-31T08:00Z"), r(2, "2026-12-31T20:00Z")], f)
        AG.main(self.d, NOW)
        self.assertEqual([x["list"] for x in json.load(open(path))], [False, True])

    def test_now_list_keeps_the_college_floor(self):
        self.assertTrue(AG.now_list("ncaab", .9, 1.06)); self.assertFalse(AG.now_list("ncaab", .9, 1.03))
        self.assertTrue(AG.now_list("nba", .9, 1.03)); self.assertFalse(AG.now_list("nba", .79, 1.1)); self.assertFalse(AG.now_list("nba", .9, None))


class LeftOff(unittest.TestCase):
    def test_an_unpriced_college_pick_waits_off_the_reserve_too(self):
        import daylist as DL
        r = {"sport": "ncaab", "reserve": True, "list": False, "why": "unpriced"}
        self.assertTrue(DL.left_off(r)); self.assertFalse(DL.left_off(dict(r, why="doubt"))); self.assertFalse(DL.left_off(dict(r, sport="nba")))
        g = dict(r, when="2026-12-31T20:00Z", home="A", away="B", pick="A")
        self.assertTrue(DL.was_left_off(g, {("x",): []}))
        page = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
        self.assertIn('it.g.why === "unpriced" && listPriceMin(spOf(it))', page)


class Deploy(unittest.TestCase):
    def test_settled_before_the_ledger_and_the_archive_commit(self):
        y = open(os.path.join(ROOT, ".github", "workflows", "deploy.yml"), encoding="utf-8").read()
        at = [y.index(s) for s in ("python3 groupings.py ||", "python3 agree.py", "python3 ledger.py", "- name: Commit the archive")]
        self.assertEqual(at, sorted(at))


if __name__ == "__main__":
    unittest.main()
