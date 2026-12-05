"""Regression tests for tune_strengths.py (the European league-strength fit).

The module had no tests. These pin the pure helpers: the openfootball line
parser, the Dixon-Coles outcome grid, scoring, the paired bootstrap and the
regularised fit (en.1 stays the anchor, a stronger league is pulled up).
"""
import math
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import tune_strengths as T


class ParseFileTests(unittest.TestCase):
    def parse(self, text):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "cl.txt")
            with open(p, "w", encoding="utf-8") as f:
                f.write(text)
            return T.parse_file(p, "2024-25")

    def test_plain_and_halftime_lines(self):
        rows = self.parse(
            "  20.45  Arsenal FC (ENG)   v  Inter (ITA)   2-1 (1-0)\n"
            "  Real Madrid (ESP)  v  Bayern München (GER)  0-0\n")
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[1], ("2024-25", "ESP", "GER", 0, 0))

    def test_ties_and_noise_dropped(self):
        rows = self.parse(
            "Group A\n"
            "Roma (ITA)  v  Ajax (NED)  1-1 pen. 4-3\n"
            "Roma (ITA)  v  Ajax (NED)  3-2 a.e.t.\n"
            "Roma (ITA)  v  Ajax (NED)  2-2 agg\n"
            "not a match line\n")
        self.assertEqual(rows, [])


class OutcomeTests(unittest.TestCase):
    def test_sums_to_one_and_symmetric(self):
        h, d, a = T.outcome(1.4, 1.1)
        self.assertAlmostEqual(h + d + a, 1.0, places=9)
        self.assertGreater(h, a)
        h2, d2, a2 = T.outcome(1.1, 1.4)
        self.assertAlmostEqual(h, a2, places=9)
        self.assertAlmostEqual(d, d2, places=9)

    def test_rho_zero_is_independent_poisson(self):
        h, d, a = T.outcome(1.0, 1.0, rho=0.0)
        self.assertAlmostEqual(h, a, places=9)
        self.assertAlmostEqual(d, 0.3, delta=0.02)


class ScoreTests(unittest.TestCase):
    def test_hit_rate_and_loss(self):
        strength = {"A": 2.0, "B": 0.5}
        rows = [("s", "A", "B", 3, 0), ("s", "B", "A", 0, 2),
                ("s", "A", "B", 0, 1)]
        per, hit = T.score(rows, strength, 1.3, 1.3, 1.0)
        self.assertEqual(len(per), 3)
        self.assertAlmostEqual(hit, 2 / 3)
        self.assertLess(per[0], per[2])
        self.assertTrue(all(x >= 0 for x in per))


class PairedTests(unittest.TestCase):
    def test_clear_gain_and_determinism(self):
        a = [1.0] * 50
        b = [0.8] * 50
        mu, p = T.paired(a, b, reps=200)
        self.assertAlmostEqual(mu, 0.2)
        self.assertEqual(p, 1.0)
        self.assertEqual(T.paired(a, b, reps=200), (mu, p))

    def test_no_difference(self):
        mu, p = T.paired([1.0] * 20, [1.0] * 20, reps=100)
        self.assertEqual(mu, 0.0)
        self.assertEqual(p, 0.0)


class FitTests(unittest.TestCase):
    def test_anchor_fixed_and_strong_side_rises(self):
        rows = [("s", "es.1", "en.1", 3, 0)] * 40 + [("s", "en.1", "es.1", 0, 2)] * 40
        before = T.E.LEAGUES["es.1"]["strength"]
        strength, mu, ha, aa, n = T.fit_strengths(
            rows, ["en.1", "es.1"], epochs=100)
        self.assertEqual(strength["en.1"], round(T.E.LEAGUES["en.1"]["strength"], 3))
        self.assertGreater(strength["es.1"], before)
        self.assertAlmostEqual(mu, 1.25)
        self.assertEqual(n["en.1"], 80)


if __name__ == "__main__":
    unittest.main()
