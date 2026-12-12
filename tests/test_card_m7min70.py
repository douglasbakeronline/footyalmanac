"""The model at 70%+ on every Card leg (`m7min70`, 12 Dec 2026,
claude/card-m7min70-2026-12-12.md): registered on the pool replay and the
football-data seasons, refuses a leg under 70% that live admits, and has its
row in the nightly review's decisions table, read by the whole gate."""
import os, sys, unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "tools"))
import groupings as G  # noqa: E402
import card_replay as R  # noqa: E402
import card_review_post as C  # noqa: E402


def leg(p, fair):
    return {"pick": "Home FC", "sport": "football", "code": "en.1", "why": next(iter(G.CLEAN_WHY)),
            "odds": round(1 / fair * 0.95, 2), "pModel": p, "fair": fair, "hit": p, "opp": 6.0}


def row(out, start):
    hits = [l for l in out if l.startswith("| " + start)]
    return hits[0] if hits else ""


class M7Min70(unittest.TestCase):
    NAME = "The model at 70%+ on every Card leg"

    def test_registered(self):
        self.assertEqual(R.VARIANTS["m7min70"], {"CARD_FAIR_MIN": 0.70})
        src = open(os.path.join(HERE, "tools", "card_legs_history.py")).read()
        self.assertIn('"m7min70"', src)

    def test_refuses_under_70_only(self):
        patch = R.VARIANTS["m7min70"]
        under, over = leg(0.66, 0.64), leg(0.74, 0.72)
        self.assertIsNone(G.model_fault(under))       # live admits a 66% leg
        self.assertIn("under 70%", G.fault_under(under, patch) or "")
        self.assertIsNone(G.fault_under(over, patch))
        self.assertEqual(G.CARD_FAIR_MIN, 0.60)        # live untouched

    def test_review_row(self):
        rep = {"variants": {"m7min70": {"vsLivePerDay": 0.4, "pWorse": 0.23, "legs": 36, "daysDiffer": 9, "legsDiffer": 30}}}
        close = {"variants": {"m7min70": {"vsLivePerDay": 0.11, "pWorse": 0.41, "legs": 33}}}
        r = row(C.decisions_section({}, rep, {}, today_="2026-12-12", rep_close=close), self.NAME)
        self.assertIn("`m7min70` v live +0.40 a day, p(worse) 0.23, 36 legs", r)
        self.assertIn("no football-data read on file", r)
        self.assertIn("| waiting |", r)


if __name__ == "__main__":
    unittest.main()
