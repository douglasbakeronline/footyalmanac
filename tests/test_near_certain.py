"""26 Dec 2026: the Daily List's higher bars, college football's points rating
and best of five for the men's Grand Slams (claude/near-certain-2026-12-26.md)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import build as B  # noqa: E402
import build_tennis as BT  # noqa: E402
import sports as S  # noqa: E402


def game(h, a, hs, as_, when="2025-10-01T17:00Z", neutral=False):
    return {"id": f"{h}{a}{when}", "when": when, "pool": "cfb", "h": h, "a": a, "hs": hs, "as": as_, "neutral": neutral}


BASE = {"k": 32, "hfa": 50, "regress": 0.5, "mov": 1}


class Bars(unittest.TestCase):
    def test_no_sport_lists_under_85(self):
        self.assertGreaterEqual(min([*B.LIST_MIN.values(), B.LIST_MIN_AFX, *BT.LIST_MIN.values()]), 0.85)
        P = S.load_params()
        for sport in S.SPORTS:
            sp = P.get(sport)
            if sp and sp.get("listMin"):
                bar = S.list_bar(sport, S.stored_threshold(sp))
                self.assertGreaterEqual(bar, 0.85, sport)
                self.assertEqual(sp["listMin"], bar, sport)   # else the weekly refit always refuses
        self.assertEqual(S.list_bar("rugby", 0.85), 0.90)

    def test_a_floor_never_earns_a_place(self):
        self.assertIsNone(S.list_bar("nba", None))


class PointsRating(unittest.TestCase):
    def test_only_the_sport_that_passed_carries_it(self):
        self.assertEqual(set(S.POINTS), {"cfb"})
        self.assertEqual(S.load_params()["cfb"]["params"]["points"], S.POINTS["cfb"])

    def test_a_side_that_outscores_its_opponents_goes_up(self):
        p = {**BASE, "points": S.POINTS["cfb"]}
        gs = [game("x", o, 45, 10, f"2025-09-{d:02}T17:00Z") for d, o in ((1, "p"), (8, "q"), (15, "r"))]
        elo = S.replay(gs, p)[0]
        self.assertGreater(elo.points.t[("cfb", "x")][0], 0)    # scores more
        self.assertLess(elo.points.t[("cfb", "x")][1], 0)       # concedes less
        self.assertGreater(elo.predict(game("x", "p", 0, 0))[0], 0.5)

    def test_a_game_is_priced_before_it_is_learnt_from(self):
        p = {**BASE, "points": S.POINTS["cfb"]}
        a = S.replay([game("x", "y", 70, 0)], p)[1][0][1]
        b = S.replay([game("x", "y", 0, 70)], p)[1][0][1]
        self.assertEqual(a, b)

    def test_the_elo_learns_from_its_own_number(self):
        gs = [game("x", "y", 45, 10, f"2025-09-{d:02}T17:00Z") for d in (1, 8, 15)]
        plain, both = S.replay(gs, BASE)[0], S.replay(gs, {**BASE, "points": S.POINTS["cfb"]})[0]
        self.assertEqual(plain.r, both.r)

    def test_summer_pull_happens_once(self):
        elo = S.Points(S.POINTS["cfb"])
        elo.t[("cfb", "x")] = [10.0, -10.0, "2025-01-01T17:00Z"]
        first = list(elo.get("cfb", "x", "2025-09-01T17:00Z"))
        self.assertAlmostEqual(first[0], 8.5)
        self.assertEqual(first, elo.get("cfb", "x", "2025-09-08T17:00Z"))


class BestOfFive(unittest.TestCase):
    def test_favourite_goes_up_and_the_two_sides_still_add_to_one(self):
        self.assertAlmostEqual(BT.five_from_three(0.5), 0.5)
        for p in (0.55, 0.7, 0.85, 0.95):
            self.assertGreater(BT.five_from_three(p), p)
            self.assertAlmostEqual(BT.five_from_three(p) + BT.five_from_three(1 - p), 1.0)

    def test_only_the_mens_slam_main_draw(self):
        self.assertTrue(BT.best_of_five("atp", "Australian Open", "Round 1"))
        self.assertFalse(BT.best_of_five("wta", "Australian Open", "Round 1"))
        self.assertFalse(BT.best_of_five("atp", "Australian Open", "Qualifying 1st Round"))
        self.assertFalse(BT.best_of_five("atp", "China Open", "Final"))


if __name__ == "__main__":
    unittest.main()
