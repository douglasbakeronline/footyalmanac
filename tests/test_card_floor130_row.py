"""The 1.30 price floor (`m7floor130`) as a row of the nightly review's
decisions table, read by the whole gate like `m7near5` (10 Dec 2026,
claude/card-floor130-row-2026-12-10.md)."""
import os, sys, unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "tools"))
import card_review_post as C  # noqa: E402
import card_replay as R  # noqa: E402


def row(out, start):
    hits = [l for l in out if l.startswith("| " + start)]
    return hits[0] if hits else ""


def paired(per_day, p, legs=60):
    return {"perDay": per_day, "pWorse": p, "legs": legs, "identical": False}


class Floor130Row(unittest.TestCase):
    NAME = "No Card leg under 1.30"

    def test_variant_registered(self):
        self.assertEqual(R.VARIANTS["m7floor130"]["CARD_ODDS"], (1.30, 1.90))

    def test_waiting_then_due(self):
        hist = {"seasons": {"fit": {"season": "2025-26", "cardM7Paired": {"m7floor130": paired(0.29, 0.164)}},
                            "check": {"season": "2026-27", "cardM7Paired": {"m7floor130": paired(0.08, 0.413, 6)}}}}
        rep = {"variants": {"m7floor130": {"vsLivePerDay": 0.1, "pWorse": 0.4, "legs": 39, "daysDiffer": 18, "legsDiffer": 54}}}
        close = {"variants": {"m7floor130": {"vsLivePerDay": 0.05, "pWorse": 0.45, "legs": 35}}}
        r = row(C.decisions_section({}, rep, hist, today_="2026-12-10", rep_close=close), self.NAME)
        self.assertIn("`m7floor130` v live +0.10 a day, p(worse) 0.4, 39 legs", r)
        self.assertIn("football-data ahead in 1 of 2 season(s)", r)
        self.assertIn("| waiting |", r)
        self.assertIn("Douglas (a Card rule change; rule 14 was his call)", r)
        big = {"variants": {"m7floor130": dict(rep["variants"]["m7floor130"], pWorse=0.2, legs=120)}}
        bigc = {"variants": {"m7floor130": {"vsLivePerDay": 0.2, "pWorse": 0.25, "legs": 110}}}
        ahead = {"seasons": {k: {"season": v["season"], "cardM7Paired": {"m7floor130": paired(0.2, 0.2)}}
                             for k, v in hist["seasons"].items()}}
        self.assertIn("**due**", row(C.decisions_section({}, big, ahead, today_="2026-12-10", rep_close=bigc), self.NAME))
        self.assertIn("| waiting |", row(C.decisions_section({}, big, hist, today_="2026-12-10", rep_close=bigc), self.NAME))

    def test_builder_rows_keep_their_owner(self):
        rep = {"variants": {"m7pickfair": {"vsLivePerDay": 0.1, "pWorse": 0.4, "legs": 39}}}
        r = row(C.decisions_section({}, rep, {}, today_="2026-12-10"), "The group chosen on the bookmakers")
        self.assertIn("how the Card chooses", r)


if __name__ == "__main__":
    unittest.main()
