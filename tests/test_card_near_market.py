"""7 Dec 2026 (claude/card-near-market-2026-12-07.md): a ceiling on the
model's lead over the bookmakers' chance, CARD_MODEL_ABOVE_MAX. Inert live
(None); the pre-registered variants m7near5 and m7near10 set it, on the pool
replay, the football-data seasons and a row of the nightly decisions table."""
import os, sys, unittest
from unittest import mock
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "tools"))
import groupings as G
import card_replay as R
import card_review_post as C


def leg(model, fair, odds=1.45, sport="football"):
    return {"pick": "A", "sport": sport, "code": "en.1", "odds": odds, "fair": fair, "pModel": model,
            "pTested": model, "hit": model, "why": None, "opp": 6.0, "draw": 4.0, "est": False, "p": fair}


def row(out, name):
    hits = [l for l in out if l.startswith(f"| {name}")]
    return hits[0] if hits else ""


class Ceiling(unittest.TestCase):
    def test_live_unchanged(self):
        self.assertIsNone(G.CARD_MODEL_ABOVE_MAX)
        self.assertEqual(G.CARD_RULE, 14)
        # 15 points above the bookmakers: the live Card still takes it
        self.assertIsNone(G.model_fault(leg(0.80, 0.65)))

    def test_variant_refuses_a_wide_lead(self):
        p = R.VARIANTS["m7near5"]
        self.assertEqual(p, {"CARD_MODEL_ABOVE_MAX": 0.05})
        self.assertIn("more than 5 points above", G.fault_under(leg(0.72, 0.66), p))
        self.assertIsNone(G.fault_under(leg(0.70, 0.66), p))
        self.assertIsNone(G.fault_under(leg(0.71, 0.66), p))   # exactly 5 above: kept
        # under the bookmakers is still the value demand's refusal
        self.assertIn("sees no value", G.fault_under(leg(0.64, 0.66), p))
        self.assertIn("more than 10 points above", G.fault_under(leg(0.80, 0.66), R.VARIANTS["m7near10"]))
        self.assertIsNone(G.fault_under(leg(0.75, 0.66), R.VARIANTS["m7near10"]))

    def test_no_fair_chance_not_read(self):
        l = leg(0.80, None)
        self.assertIsNone(G.fault_under(dict(l, fair=None), {"CARD_MODEL_ABOVE_MAX": 0.05, "CARD_MODEL_EDGE": None}))

    def test_patch_restored(self):
        G.fault_under(leg(0.80, 0.65), R.VARIANTS["m7near5"])
        self.assertIsNone(G.CARD_MODEL_ABOVE_MAX)

    def test_on_football_data_too(self):
        with open(os.path.join(HERE, "tools", "card_legs_history.py")) as f: src = f.read()
        self.assertIn('"m7near5", "m7near10"', src)

    def test_decisions_row(self):
        hist = {"seasons": {"fit": {"season": "2025-26", "cardM7Paired": {"m7near5": {"perDay": 0.1, "pWorse": 0.2, "legs": 90, "identical": False}}},
                            "check": {"season": "2026-27", "cardM7Paired": {"m7near5": {"perDay": -0.1, "pWorse": 0.7, "legs": 20, "identical": False}}}}}
        rep = {"variants": {"m7near5": {"vsLivePerDay": 0.2, "pWorse": 0.36, "legs": 33, "daysDiffer": 9, "legsDiffer": 30}}}
        close = {"variants": {"m7near5": {"vsLivePerDay": -0.33, "pWorse": 0.69, "legs": 27}}}
        r = row(C.decisions_section({}, rep, hist, today_="2026-12-07", rep_close=close), "The model at most 5 points")
        self.assertIn("`m7near5` v live +0.20 a day, p(worse) 0.36, 33 legs", r)
        self.assertIn("at the last pre-start price -0.33 a day", r)
        self.assertIn("football-data ahead in 1 of 2 season(s)", r)
        self.assertIn("| waiting |", r)
        self.assertIn("Douglas", r)
        big = {"variants": {"m7near5": dict(rep["variants"]["m7near5"], pWorse=0.2, legs=120)}}
        bigc = {"variants": {"m7near5": {"vsLivePerDay": 0.3, "pWorse": 0.25, "legs": 110}}}
        ahead = {"seasons": {k: {"season": v["season"], "cardM7Paired": {"m7near5": {"perDay": 0.1, "pWorse": 0.2, "legs": 90, "identical": False}}}
                             for k, v in hist["seasons"].items()}}
        self.assertIn("**due**", row(C.decisions_section({}, big, ahead, today_="2026-12-07", rep_close=bigc), "The model at most 5 points"))
        self.assertIn("| waiting |", row(C.decisions_section({}, big, hist, today_="2026-12-07", rep_close=bigc), "The model at most 5 points"))
        # not in tonight's replay: no row
        self.assertEqual(row(C.decisions_section({}, {}, hist, today_="2026-12-07"), "The model at most"), "")


if __name__ == "__main__":
    unittest.main()
