"""Match dominance in the tennis ratings (26 Dec 2026): a clear win moves them
further than a close one, the live build and the fit agree, and the number
quoted stays a fair two-way chance."""
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import build_tennis as BT  # noqa: E402
import tune_tennis as TT  # noqa: E402


class Dominance(unittest.TestCase):
    def test_games_are_read_from_either_source(self):
        self.assertEqual(TT.games_won("6-4 6-7(5) 7-6(3)"), (19, 17))
        self.assertEqual(TT.games_won("(1) A. Able (SUI) bt B. Bold (AUT) 6-4 7-6 (7-5)"), (13, 10))
        self.assertEqual(TT.games_won("6-3 4-6 [10-8]"), (10, 9))
        self.assertIsNone(TT.games_won(None))
        self.assertIsNone(TT.games_won("RET"))

    def test_a_clear_win_counts_for_more_within_bounds(self):
        rout, close = TT.dominance((12, 2), 1.0), TT.dominance((19, 17), 1.0)
        self.assertGreater(rout, 1)
        self.assertLess(close, 1)
        self.assertLessEqual(rout, TT.DOM_BOUNDS[1])
        self.assertGreaterEqual(TT.dominance((0, 60), 5.0), TT.DOM_BOUNDS[0])
        for games, strength, retired in ((None, 1.0, False), ((12, 2), 0.0, False), ((3, 0), 1.0, True)):
            self.assertEqual(TT.dominance(games, strength, retired), 1.0)

    def test_the_live_update_matches_the_fit(self):
        c = json.load(open(os.path.join(ROOT, "tennis.json")))["wta"]["constants"]
        m = [{"winner": "A", "loser": "B", "surface": "Hard", "retired": False, "games": (12, 3)}]
        _, overall, surf, _ = TT.run_elo(m, c["surfaceWeight"], c["kBase"], c["retirementWeight"], dom=c["dominance"])
        pool = {p: {"overall": 1500.0, "matches": 0} for p in "AB"}
        BT.apply_result(pool, "A", "B", "Hard", c["kBase"], TT.dominance((12, 3), c["dominance"]))
        self.assertAlmostEqual(pool["A"]["overall"], overall["A"])
        self.assertAlmostEqual(pool["B"]["surface_Hard"], surf[("B", "Hard")])

    def test_the_file_and_the_code_agree(self):
        doc = json.load(open(os.path.join(ROOT, "tennis.json")))
        for t in ("atp", "wta"):
            self.assertEqual(doc[t]["constants"]["dominance"], TT.DOMINANCE[t])
            self.assertEqual(doc[t]["constants"]["slope"], TT.SLOPE[t])

    def test_the_quoted_number_is_two_way(self):
        c = {"slope": 0.85}
        for p in (0.5, 0.6, 0.93):
            self.assertAlmostEqual(BT.live_number(p, "atp", c) + BT.live_number(1 - p, "atp", c), 1.0)
        self.assertAlmostEqual(BT.live_number(0.5, "atp", c), 0.5)
        self.assertEqual(BT.live_number(0.8, "atp", {}), BT.dampen(0.8, BT.CONFIDENCE_SHRINK["atp"]))


if __name__ == "__main__":
    unittest.main()
