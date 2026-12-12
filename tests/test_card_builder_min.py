"""12 Dec 2026 (claude/card-builder-min-2026-12-12.md): the maximin builder,
groupings.CARD_CHOOSE_BY "min", pre-registered as the replay variant
m7pickmin. Among the groups the rule admits it takes the one whose weakest
leg the model rates highest (the combined chance breaks ties), so a group is
built from the strongest legs rather than from the legs the model rates
furthest over the price. Live stays "model"."""
import math, os, sys, unittest
from unittest import mock
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "tools"))
import groupings as G
import card_replay as R
import card_review_post as C


def leg(ev, model, odds, fair=None):
    return {"pick": ev, "event": ev, "p": model, "pModel": model, "fair": fair if fair is not None else model - 0.02,
            "odds": odds, "implied": 1 / odds, "sport": "nba", "code": "nba", "when": "2026-12-12T20:00:00Z"}


class MaximinBuilder(unittest.TestCase):
    def setUp(self):
        self.saved = G.CARD_CHOOSE_BY

    def tearDown(self):
        G.CARD_CHOOSE_BY = self.saved

    def _pick(self, by, L, legs=(3, 4)):
        G.CARD_CHOOSE_BY = by
        with mock.patch.object(G, "card_fault", lambda l, wide=False: None), \
             mock.patch.object(G, "mult_combo", lambda c, lo, hi: (lambda o: o if lo <= o <= hi else None)(math.prod(l["odds"] for l in c))), \
             mock.patch.object(G, "CARD_LEGS", legs):
            g = G.best_card(L, set(), G.parse("2026-12-12T00:00:00Z"), "Card 2x")
        return g, {l["event"] for l in g["legs"]} if g else set()

    def test_live_unchanged(self):
        self.assertEqual(G.CARD_CHOOSE_BY, "model")
        self.assertEqual(G.CARD_RULE, 14)

    def test_min_takes_the_strongest_legs(self):
        # Three 68% legs at 1.40 pay 2.74 (combined 31%); four legs at 80% and
        # 1.20 pay 2.07 (combined 41%). Live maximises the combined chance
        # too here; add a 66% leg at 1.75 so live's best three include it
        # (A, B and the long leg: 0.80 * 0.80 * 0.66 = 42%, 1.20 * 1.20 * 1.75
        # = 2.52) while the maximin group leaves it out.
        L = [leg("A", 0.80, 1.20), leg("B", 0.80, 1.20), leg("C", 0.80, 1.20), leg("D", 0.80, 1.20),
             leg("X", 0.66, 1.75)]
        _, live = self._pick("model", L)
        self.assertIn("X", live)
        g, picks = self._pick("min", L)
        self.assertEqual(picks, {"A", "B", "C", "D"})
        # the group's chance is still the model's own
        self.assertAlmostEqual(g["p"], round(math.prod(l["pModel"] for l in g["legs"]), 4))

    def test_min_ties_on_combined_chance(self):
        # every leg at 80%: the weakest leg ties, so the larger combined chance
        # (three legs, not four) wins
        L = [leg(e, 0.80, 1.30) for e in "ABCD"]
        _, picks = self._pick("min", L)
        self.assertEqual(len(picks), 3)

    def test_variant_registered(self):
        self.assertEqual(R.VARIANTS["m7pickmin"], {"CARD_CHOOSE_BY": "min"})
        self.assertNotIn("m7pickmin", R.RULE6_FAMILY)
        with open(os.path.join(HERE, "tools", "card_legs_history.py")) as f: src = f.read()
        self.assertIn('"m7pickmin"', src)
        import card_hold_replay as H
        self.assertIn("m7pickmin", H.GATED)

    def test_decisions_row(self):
        rep = {"variants": {"m7pickmin": {"vsLivePerDay": 0.4, "pWorse": 0.2, "legs": 120, "daysDiffer": 9, "legsDiffer": 30}}}
        close = {"variants": {"m7pickmin": {"vsLivePerDay": 0.3, "pWorse": 0.25, "legs": 110}}}
        hist = {"seasons": {"fit": {"season": "2025-26", "cardM7Paired": {"m7pickmin": {"perDay": 0.1, "pWorse": 0.2, "legs": 90, "identical": False}}},
                            "check": {"season": "2026-27", "cardM7Paired": {"m7pickmin": {"perDay": 0.1, "pWorse": 0.2, "legs": 40, "identical": False}}}}}
        out = C.decisions_section({}, rep, hist, today_="2026-12-12", rep_close=close)
        r = [l for l in out if l.startswith("| The group with the strongest weakest leg")]
        self.assertEqual(len(r), 1)
        self.assertIn("**due**", r[0])
        self.assertIn("how the Card chooses", r[0])
        out = C.decisions_section({}, {"variants": {"m7pickmin": {"vsLivePerDay": -0.1, "pWorse": 0.7, "legs": 30}}}, {}, today_="2026-12-12")
        r = [l for l in out if l.startswith("| The group with the strongest weakest leg")]
        self.assertIn("| waiting |", r[0])


if __name__ == "__main__":
    unittest.main()
