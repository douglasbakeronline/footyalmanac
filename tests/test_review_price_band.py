"""The Card's price bands on the results ledger and the decisions table's
1.30-1.60 row (card_review_post.price_band_tally, 30 Nov 2026,
claude/card-price-band-row-2026-11-30.md)."""
import os, sys, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "tools"))
sys.path.insert(0, os.path.dirname(HERE))
import card_review_post as C
import groupings as G


def leg(o, conf=0.72, result="won", sport="football", comp="en.1", date="2026-11-20", celtic=False):
    return {"sport": sport, "comp": comp, "date": date, "conf": conf, "result": result, "celtic": celtic,
            "first": {"o": o}}


class TestCardRuleLeg(unittest.TestCase):
    def test_admits_a_core_value_leg(self):
        self.assertTrue(C.card_rule_leg(leg(1.45)))

    def test_refuses_what_the_rule_refuses(self):
        self.assertFalse(C.card_rule_leg(leg(1.45, sport="ncaab", comp=None)))      # sport off the Card
        self.assertFalse(C.card_rule_leg(leg(1.45, comp="af.317")))                  # not a core league
        self.assertFalse(C.card_rule_leg(leg(1.45, celtic=True)))                    # Celtic's Law
        self.assertFalse(C.card_rule_leg(leg(1.45, conf=0.58)))                      # under CARD_FAIR_MIN
        self.assertFalse(C.card_rule_leg(leg(1.30, conf=0.70)))                      # no value: fair 73%
        self.assertFalse(C.card_rule_leg(leg(2.10, conf=0.70)))                      # outside CARD_ODDS
        self.assertFalse(C.card_rule_leg(leg(1.45, result="pending")))
        self.assertFalse(C.card_rule_leg(leg(1.30, conf=0.74, sport="tennis", comp=None)))  # tennis floor 75%

    def test_core_league_test_reads_the_live_constant(self):
        if not G.CARD_CORE_ONLY: self.skipTest("live rule takes the wider leagues")
        self.assertFalse(C.card_rule_leg(leg(1.45, comp="af.317")))


class TestPriceBandTally(unittest.TestCase):
    def test_bands_and_window(self):
        rows = [leg(1.20, 0.86), leg(1.45), leg(1.45, result="lost"), leg(1.90, 0.62, result="lost"),
                leg(1.45, date="2026-10-20")]       # before the window
        t = C.price_band_tally(rows)
        self.assertEqual(t["1.15-1.30"]["n"], 1)
        self.assertEqual(t["1.30-1.60"]["n"], 2)
        self.assertEqual(t["1.30-1.60"]["landed"], 1)
        self.assertAlmostEqual(t["1.30-1.60"]["ret"], (0.45 - 1) / 2, places=4)
        self.assertEqual(t["1.60-1.90"]["n"], 1)      # 1.90 sits in the top band

    def test_empty_ledger(self):
        self.assertEqual(C.price_band_tally([]), {})


class TestPriceBandRow(unittest.TestCase):
    def rows(self, bands):
        return [r for r in C.decisions_section({}, {}, today_="2026-12-01", bands=bands) if "1.30-1.60 legs" in r]

    def test_waiting_under_the_count(self):
        r = self.rows({"1.30-1.60": {"n": 86, "landed": 50, "model": 60.5, "z": -2.6, "ret": -0.1}})
        self.assertEqual(len(r), 1)
        self.assertIn("| waiting |", r[0])

    def test_due_when_crossed(self):
        r = self.rows({"1.30-1.60": {"n": 160, "landed": 100, "model": 112.0, "z": -2.1, "ret": -0.08}})
        self.assertIn("**due**", r[0])

    def test_not_due_above_the_line(self):
        r = self.rows({"1.30-1.60": {"n": 160, "landed": 112, "model": 112.0, "z": 0.0, "ret": 0.02}})
        self.assertIn("| waiting |", r[0])

    def test_no_row_without_a_ledger(self):
        self.assertEqual(self.rows({}), [])


if __name__ == "__main__":
    unittest.main()
