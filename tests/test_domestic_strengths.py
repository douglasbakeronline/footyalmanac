"""The gap between a country's divisions in cup ties (22 Dec 2026):
engine.tie_strengths and the tool it was fitted with."""
import os, sys, unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [HERE, os.path.join(HERE, "tools")]
import engine as E
import domestic_strengths as D


class TieStrengths(unittest.TestCase):
    def test_the_gap_is_stretched_the_same_both_ways(self):
        h, a = E.tie_strengths("en.4", "en.3", "efl.trophy")
        self.assertAlmostEqual(h / a, (0.58 / 0.66) ** E.DOMESTIC_STRETCH)
        self.assertEqual(E.tie_strengths("en.3", "en.4", "efl.trophy"), (a, h))

    def test_everything_else_is_untouched(self):
        for h, a, cup in (("en.4", "en.4", "en.fa"), ("en.1", "es.1", "eu.cl"), ("en.1", "es.2", "en.fa"),
                          ("nl.1", "nl.2", "nl.cup"), ("en.5", "en.6n", "en.fa")):
            self.assertEqual(E.tie_strengths(h, a, cup), (E.tie_strength(h, cup), E.tie_strength(a, cup)), (h, a, cup))

    def test_the_engine_carries_the_tools_number(self):
        ratio = lambda c, d: D.stretch(c, E.DOMESTIC_STRETCH) / D.stretch(d, E.DOMESTIC_STRETCH)
        h, a = E.tie_strengths("en.5", "en.2", "en.fa")
        self.assertAlmostEqual(h / a, ratio("en.5", "en.2"))
        self.assertEqual(set(D.FILES), set(E.DOMESTIC_FITTED))


class Parser(unittest.TestCase):
    def test_both_line_shapes_and_the_score_at_ninety(self):
        text = """= Cup
▪ Round 1
  Fri Nov 1 2024
    19:45  Tamworth FC             v Huddersfield Town        1-0 (1-0)
           Carlisle United         v Wigan Athletic           0-2 a.e.t. (0-0)
           Hednesford Town         v Gainsborough Trinity     4-5 pen. 4-4 a.e.t. (3-3, 2-0)
Sat Jan 11
  18:00  Holstein Kiel            3-4 pen. 3-3 a.e.t. (2-2, 0-0)  1. FC Magdeburg
         Udinese Calcio           4-1 (1-1)  US Catanzaro
"""
        self.assertEqual(D.parse(text, "2024-25"), [
            ("2024-11-01", "Tamworth FC", "Huddersfield Town", 1, 0),
            ("2024-11-01", "Carlisle United", "Wigan Athletic", 0, 0),
            ("2024-11-01", "Hednesford Town", "Gainsborough Trinity", 3, 3),
            ("2025-01-11", "Holstein Kiel", "1. FC Magdeburg", 2, 2),
            ("2025-01-11", "Udinese Calcio", "US Catanzaro", 4, 1)])


if __name__ == "__main__":
    unittest.main()
