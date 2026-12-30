"""30 Dec 2026, evening (Douglas: "Yes, all four"): the reserve's price line,
football league games rated from the bookmakers, no Strong or slip leg the
bookmakers doubt, and the Scale groups' 1.30 limit.
claude/bookmaker-corrected-football-2026-12-30.md"""
import copy, os, sys, unittest
from datetime import datetime, timezone
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import agree as A, groupings as G, learn as L, scale as S, score

NEW, OLD = "2027-01-02T15:00:00Z", "2026-12-30T15:00:00Z"
CFG = {"families": {f: {"market": {"on": f != "football-cups", "applied": f != "football-cups", "w": 1.0}} for f in ("football-core", "football-wider", "football-cups")}}


def game(lg="en.1", ko=NEW, p=(0.76, 0.14, 0.10), m=(0.60, 0.22, 0.18)):
    return {"league": lg, "kickoff": ko, "date": ko[:10], "home": {"name": "H"}, "away": {"name": "A"},
            "p": dict(zip("hda", p)), "confidence": max(p), "market": {"p": list(m), "avg": [1.55, 4.0, 5.5]}, "own": False, "reserve": True}


class Rating(unittest.TestCase):
    def test_a_league_game_follows_the_bookmakers_and_keeps_the_models_number(self):
        g = A.rate_football(game(), CFG)
        self.assertAlmostEqual(g["confidence"], 0.60, places=3)
        self.assertAlmostEqual(sum(g["p"].values()), 1, places=3)
        self.assertEqual((g["model"]["confidence"], g["model"]["pick"], g["rated"]["by"]), (0.76, "h", "bookmakers"))
        self.assertAlmostEqual(A.model_conf(g), 0.76)
        again = copy.deepcopy(g); self.assertEqual(A.rate_football(g, CFG), again)      # never corrected twice

    def test_left_alone(self):
        for g in (game(ko=OLD), dict(game(), unrated=True), dict(game(), market=None)):
            self.assertEqual(A.rate_football(copy.deepcopy(g), CFG), g)
        self.assertEqual(A.rate_football(game(), {}), game())

    def test_cups_stay_on_the_model(self):
        fam = next(c for c in ("afc.1", "afc.45", "uefa.champions", "eng.fa") if L.family("football", c) == "football-cups")
        self.assertNotIn("model", A.rate_football(game(fam), CFG))

    def test_a_turned_pick_reads_the_models_chance_for_the_published_one(self):
        g = A.rate_football(game(p=(0.45, 0.25, 0.30), m=(0.30, 0.25, 0.45)), CFG)
        self.assertAlmostEqual(A.model_conf(g), 0.30)
        self.assertTrue(G.rated_bits(g).get("turned"))


class Reserve(unittest.TestCase):
    def row(self, conf): return {"own": False, "reserve": True, "confidence": conf}

    def test_the_line(self):
        for odds, conf, on in ((1.30, 0.70, True), (1.31, 0.79, False), (None, 0.85, True), (None, 0.84, False)):
            self.assertEqual(A.settle(self.row(conf), odds, NEW)["reserve"], on, (odds, conf))

    def test_games_before_the_change_are_untouched(self):
        self.assertTrue(A.settle(self.row(0.70), 1.50, OLD)["reserve"])

    def test_a_shorter_price_brings_it_back(self):
        r = A.settle(self.row(0.72), 1.45, NEW)
        self.assertFalse(r["reserve"])
        self.assertTrue(A.settle(r, 1.28, NEW)["reserve"])

    def test_a_list_pick_is_never_lost(self):
        r = A.settle({"own": True, "reserve": True, "confidence": 0.86}, 1.12, NEW)
        self.assertTrue(r["list"]); self.assertFalse(r["reserve"])


class Doubt(unittest.TestCase):
    def test_the_line(self):
        self.assertTrue(A.doubted(0.76, 1.5, 0.66)); self.assertFalse(A.doubted(0.76, 1.5, 0.67)); self.assertFalse(A.doubted(0.76, None))

    def test_strong_comes_down_to_firm_and_back(self):
        r = {"confidence": 0.76, "tier": "Strong", "pick": "H", "home": "H"}
        A.mark(r, 1.5, 0.60); self.assertEqual((r["tier"], r["doubt"]), ("Firm", True))
        A.mark(r, 1.3, 0.74); self.assertEqual(r["tier"], "Strong"); self.assertNotIn("doubt", r)

    def test_graded_the_same_way(self):
        self.assertNotEqual(score.tier_of(0.76, False, False, True), score.tier_of(0.76, False))
        self.assertEqual(score.tier_of(0.64, False, False, True), score.tier_of(0.64, False))

    def test_no_slip_takes_it(self):
        l = {"pModel": 0.76, "odds": 1.33, "fair": 0.62}
        self.assertTrue(G.book_doubt(l)); self.assertFalse(G.book_doubt(dict(l, fair=0.72))); self.assertFalse(G.book_doubt(dict(l, est=True)))


class ScaleLimit(unittest.TestCase):
    NOW = datetime(2027, 1, 2, 8, tzinfo=timezone.utc)

    def pick(self, k, mo, **kw):
        p = {"key": k, "sport": "tennis", "tier": "list", "start": NEW, "pick": k, "home": k, "away": k + "x",
             "comp": "c", "conf": 0.85, "chance": 0.6, "price": 1.6, "best": 1.6, "event": k}
        return dict(p, **({"mo": mo} if mo else {}), **kw)

    def test_only_short_priced_legs(self):
        self.assertTrue(S.short_enough(self.pick("a", 1.30)))
        for p in (self.pick("b", 1.31), self.pick("c", None), self.pick("d", 1.2, doubt=True)): self.assertFalse(S.short_enough(p))
        ps = [self.pick("a", 1.2), self.pick("b", 1.25), self.pick("c", 1.5), self.pick("d", None)]
        legs = {k for g in S.build_groups(ps, self.NOW, cap=True) for k in g["legs"]}
        self.assertEqual(legs, {"a", "b"})
        self.assertGreater(len({k for g in S.build_groups(ps, self.NOW) for k in g["legs"]}), 2)      # the rule before


class AfterTheGame(unittest.TestCase):
    """The faults the review before the merge found."""
    def test_the_list_record_reads_a_graded_re_rated_row(self):
        import json, tempfile, daylist
        m = {"p": {"h": 0.86, "d": 0.09, "a": 0.05}, "pick": "h", "confidence": 0.86}
        self.assertAlmostEqual(A.model_conf({"p": [0.82, 0.11, 0.07], "confidence": 0.82, "model": m}), 0.86)
        with tempfile.TemporaryDirectory() as d:
            row = {"league": "en.1", "date": "2027-01-02", "home": "H", "away": "A", "p": [0.82, 0.11, 0.07], "confidence": 0.82, "pick": "h",
                   "list": True, "reserve": False, "won": True, "model": m}
            json.dump({"graded": [row]}, open(os.path.join(d, "record-graded.json"), "w"))
            self.assertEqual(daylist.bar_record({}, d, prices={})["was"]["all"]["n"], 1)

    def test_the_ledger_drops_a_model_number_the_newer_copy_no_longer_has(self):
        import ledger
        base = {"key": "k", "sport": "football", "home": "H", "away": "A", "start": NEW, "conf": 0.6}
        out = ledger.merge([dict(base, model=0.3, modelSide="a", modelConf=0.5)], [base], datetime(2027, 1, 1, tzinfo=timezone.utc))[0]
        self.assertNotIn("model", out); self.assertNotIn("modelSide", out)
        self.assertEqual(ledger.merge([dict(base, sport="ncaab", model=0.3)], [dict(base, sport="ncaab")], datetime(2027, 1, 1, tzinfo=timezone.utc))[0]["model"], 0.3)

    def test_the_gap_tools_read_the_models_own_number(self):
        sys.path.insert(0, os.path.join(HERE, "tools"))
        import market_gap
        r = {"sport": "football", "conf": 0.62, "model": 0.76, "first": {"o": 1.5}, "result": "lost"}
        self.assertEqual([x["conf"] for x, _, _ in market_gap.settled([r])], [0.76])
        self.assertEqual(market_gap.own_row(dict(r, sport="ncaab"))["conf"], 0.62)


if __name__ == "__main__":
    unittest.main()
