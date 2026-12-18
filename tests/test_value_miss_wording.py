"""18 Dec 2026: a value-demand miss of a few hundredths of a point read as no
miss at all, on the Bets tab ("the model (66%) sees no value at the
bookmakers' 66%") and in the review ("missed the value demand by 0.0
point(s) (model 65.5% v the bookmakers' 65.5%)"). Both now carry enough
decimals to show the difference. claude/value-miss-wording-2026-12-18.md"""
import os, sys, unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import groupings as G
import card_review_post as C


class PctPair(unittest.TestCase):
    def test_whole_when_they_differ(self):
        self.assertEqual(G.pct_pair(0.63, 0.66), ("63%", "66%"))

    def test_one_decimal_when_whole_ties(self):
        self.assertEqual(G.pct_pair(0.6542, 0.6548), ("65.4%", "65.5%"))

    def test_two_decimals_when_one_ties(self):
        self.assertEqual(G.pct_pair(0.65482, 0.65498), ("65.48%", "65.50%"))

    def test_equal_stays_equal(self):
        self.assertEqual(G.pct_pair(0.655, 0.655), ("66%", "66%"))


class FaultText(unittest.TestCase):
    def leg(self, model, fair):
        return {"pick": "AEK", "event": "AEK v X", "sport": "football", "code": "gr.1", "why": None, "pModel": model,
                "hit": 0.9, "fair": fair, "odds": 1.45, "when": "2026-12-16T18:00:00Z"}

    def test_value_fault_shows_the_gap(self):
        old = G.CARD_MODEL_EDGE
        try:
            G.CARD_MODEL_EDGE = 0.0
            f = G.model_fault(self.leg(0.6541, 0.6546))
        finally:
            G.CARD_MODEL_EDGE = old
        self.assertIn("sees no value", f)          # miss_of keys on this phrase
        self.assertIn("(65.4%)", f)
        self.assertIn("bookmakers' 65.5%", f)


class ReviewMargin(unittest.TestCase):
    def test_tiny_miss_two_decimals(self):
        self.assertEqual(C._miss_text({"pick": "AEK", "cond": "value", "gap": -0.04, "model": 0.6549, "fair": 0.6553}),
                         "AEK missed the value demand by 0.04 point(s) (model 65.49% v the bookmakers' 65.53%)")

    def test_under_a_hundredth(self):
        self.assertEqual(C._miss_text({"pick": "AEK", "cond": "value", "gap": 0.0, "model": 0.65501, "fair": 0.65504}),
                         "AEK missed the value demand by under 0.01 point(s) (model 65.50% v the bookmakers' 65.50%)")

    def test_tie_at_one_decimal(self):
        # 16 Dec 2026, Orlando Pirates: "by 0.1 point(s) (model 67.8% v the bookmakers' 67.8%)"
        self.assertEqual(C._miss_text({"pick": "Orlando Pirates", "cond": "value", "gap": -0.08,
                                       "model": 0.6776, "fair": 0.67835}),
                         "Orlando Pirates missed the value demand by 0.08 point(s) (model 67.76% v the bookmakers' 67.84%)")

    def test_ordinary_miss_unchanged(self):
        self.assertEqual(C._miss_text({"pick": "X", "cond": "value", "gap": -0.43, "model": 0.646, "fair": 0.6503}),
                         "X missed the value demand by 0.4 point(s) (model 64.6% v the bookmakers' 65.0%)")


if __name__ == "__main__":
    unittest.main()
