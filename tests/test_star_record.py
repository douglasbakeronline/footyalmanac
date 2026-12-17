import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import star_record as SR


class StarRule(unittest.TestCase):
    def fb(self, **k):
        row = {"p": {"h": 0.86, "d": 0.09, "a": 0.05}, "confidence": 0.86, "list": True,
               "market": {"best": [1.25, 6.0, 12.0], "p": [0.80, 0.13, 0.07]}}
        row.update(k)
        return row

    def test_football(self):
        self.assertTrue(SR.football_star(self.fb())[0])
        self.assertFalse(SR.football_star(self.fb(list=False))[0])
        self.assertFalse(SR.football_star(self.fb(celtic=True))[0])
        self.assertFalse(SR.football_star(self.fb(market={"best": [1.45, 4, 6], "p": [0.66, 0.2, 0.14]}))[0])   # 1.40+
        self.assertFalse(SR.football_star(self.fb(market={"best": [1.30, 4, 6], "p": [0.74, 0.16, 0.10]}))[0])  # 12 points above
        self.assertTrue(SR.football_star(self.fb(market={}))[0])                                                 # unpriced passes

    def test_college_side(self):
        g = {"sport": "ncaab", "home": "A", "away": "B", "pick": "B", "confidence": 0.9}
        self.assertFalse(SR.sport_star(g))
        g.update(pick="A", neutral=True)
        self.assertFalse(SR.sport_star(g))
        g.update(neutral=False)
        self.assertTrue(SR.sport_star(g))

    def test_strict(self):
        self.assertFalse(SR.strict({"sport": "football", "star": True, "conf": 0.84}))
        self.assertTrue(SR.strict({"sport": "football", "star": True, "conf": 0.85}))
        self.assertTrue(SR.strict({"sport": "nfl", "star": True, "conf": 0.81}))


class Verdict(unittest.TestCase):
    def rep(self, star, strict, drop):
        rows = lambda won, n, c: [{"won": i < won, "conf": c} for i in range(n)]
        part = {"star": SR.tally(rows(*star)), "strict85": SR.tally(rows(*strict)), "starNot85": SR.tally(rows(*drop))}
        return {"live": part, "replay": part}

    def test_tally_quoted(self):
        t = SR.tally([{"won": True, "conf": 0.8}, {"won": False, "conf": 0.8}])
        self.assertEqual(t["quoted"], 1.6)
        self.assertAlmostEqual(t["z"], -0.6 / (0.32 ** 0.5), places=2)

    def test_before_the_read(self):
        v = SR.verdict(self.rep((9, 10, 0.8), (10, 10, 0.9), (4, 5, 0.8)), today="2026-12-01")
        self.assertIn("8 so far", v)

    def test_ahead_as_quoted(self):
        v = SR.verdict(self.rep((90, 100, 0.85), (78, 80, 0.9), (16, 20, 0.8)), today="2026-12-17")
        self.assertIn("goes to Douglas", v)
        self.assertIn("land as quoted", v)

    def test_ahead_under_quote(self):
        v = SR.verdict(self.rep((90, 100, 0.85), (80, 80, 0.9), (10, 20, 0.8)), today="2026-12-17")
        self.assertIn("under their own quotes", v)

    def test_not_ahead(self):
        v = SR.verdict(self.rep((95, 100, 0.85), (70, 80, 0.9), (16, 20, 0.8)), today="2026-12-17")
        self.assertIn("star stays", v)


if __name__ == "__main__":
    unittest.main()
