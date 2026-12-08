"""8 Dec 2026 (claude/card-builder-fair-2026-12-08.md): which chance the Card's
builder maximises among the legs the rule admits, groupings.CARD_CHOOSE_BY.
Live "model"; the pre-registered variants m7pickfair and m7pickhalf choose on
the bookmakers' fair chance or halfway, with every leg's quoted chance kept."""
import math, os, sys, unittest
from unittest import mock
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "tools"))
import groupings as G
import card_replay as R
import card_review_post as C


def leg(ev, model, fair, odds):
    return {"pick": ev, "event": ev, "p": model, "pModel": model, "fair": fair, "odds": odds, "implied": 1 / odds,
            "sport": "nba", "code": "nba", "when": "2026-12-09T20:00:00Z"}


class Builder(unittest.TestCase):
    def setUp(self):
        self.saved = G.CARD_CHOOSE_BY

    def tearDown(self):
        G.CARD_CHOOSE_BY = self.saved

    def test_live_is_model(self):
        self.assertEqual(G.CARD_CHOOSE_BY, "model")
        self.assertEqual(G.CARD_RULE, 14)
        self.assertEqual(G.choose_p({"p": 0.8, "fair": 0.7}), 0.8)

    def test_choose_p(self):
        G.CARD_CHOOSE_BY = "fair"
        self.assertEqual(G.choose_p({"p": 0.8, "fair": 0.7}), 0.7)
        self.assertEqual(G.choose_p({"p": 0.8, "fair": None}), 0.8)
        G.CARD_CHOOSE_BY = "half"
        self.assertAlmostEqual(G.choose_p({"p": 0.8, "fair": 0.7}), 0.75)

    def test_variants(self):
        self.assertEqual(R.VARIANTS["m7pickfair"], {"CARD_CHOOSE_BY": "fair"})
        self.assertEqual(R.VARIANTS["m7pickhalf"], {"CARD_CHOOSE_BY": "half"})
        with open(os.path.join(HERE, "tools", "card_legs_history.py")) as f: src = f.read()
        self.assertIn('"m7pickfair", "m7pickhalf"', src)

    def _pick(self, by):
        # four NBA legs at one price, two from each competition: A and B the
        # model rates highest, C and D the bookmakers. Three at 1.40 pay 2.74.
        L = [leg("A", 0.82, 0.68, 1.40), leg("B", 0.81, 0.68, 1.40), leg("C", 0.74, 0.70, 1.40), leg("D", 0.74, 0.70, 1.40)]
        G.CARD_CHOOSE_BY = by
        with mock.patch.object(G, "card_fault", lambda l, wide=False: None), \
             mock.patch.object(G, "mult_combo", lambda c, lo, hi: math.prod(l["odds"] for l in c)), \
             mock.patch.object(G, "CARD_LEGS", (3,)):
            g = G.best_card(L, set(), G.parse("2026-12-09T00:00:00Z"), "Card 2x")
        return g, {l["event"] for l in g["legs"]}

    def test_choice_moves(self):
        g, picks = self._pick("model")
        self.assertTrue({"A", "B"} <= picks)
        g, picks = self._pick("fair")
        self.assertTrue({"C", "D"} <= picks)
        # the group's chance is still the model's own
        self.assertAlmostEqual(g["p"], round(math.prod(l["pModel"] for l in g["legs"]), 4))

    def test_decisions_row(self):
        hist = {"seasons": {"fit": {"season": "2025-26", "cardM7Paired": {"m7pickfair": {"perDay": 0.1, "pWorse": 0.2, "legs": 90, "identical": False}}},
                            "check": {"season": "2026-27", "cardM7Paired": {"m7pickfair": {"perDay": -0.1, "pWorse": 0.7, "legs": 20, "identical": False}}}}}
        rep = {"variants": {"m7pickfair": {"vsLivePerDay": 0.54, "pWorse": 0.05, "legs": 84, "daysDiffer": 9, "legsDiffer": 30}}}
        close = {"variants": {"m7pickfair": {"vsLivePerDay": -0.42, "pWorse": 0.91, "legs": 66}}}
        out = C.decisions_section({}, rep, hist, today_="2026-12-08", rep_close=close)
        r = [l for l in out if l.startswith("| The group chosen on the bookmakers' fair chance")]
        self.assertEqual(len(r), 1)
        self.assertIn("| waiting |", r[0])
        self.assertIn("how the Card chooses", r[0])


if __name__ == "__main__":
    unittest.main()
