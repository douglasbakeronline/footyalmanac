"""9 Dec 2026 (night): a variant's lead over live split into the days it built
nothing and the days it built its own groups (card_replay.lead_split,
card_review_post.lead_split_line; claude/card-lead-split-2026-12-09.md)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import card_replay as CR  # noqa: E402
import card_review_post as P  # noqa: E402


def g(won, odds=2.0, stake=2, picks=("a", "b", "c")):
    return {"stake": stake, "odds": odds, "won": won, "legs": [{"pick": p, "won": won} for p in picks]}


class LeadSplit(unittest.TestCase):
    def test_parts_add_up_to_the_paired_lead(self):
        live = {"d1": [g(False)], "d2": [g(False)], "d3": [g(True)]}
        var = {"d2": [g(True, picks=("x", "y", "z"))], "d3": [g(True)], "d4": [g(False)]}
        s = CR.lead_split(live, var)
        alld, diffs, _, _ = CR.pair_days(live, var)
        self.assertAlmostEqual(s["leadAbstain"] + s["leadBuilt"], sum(diffs) / len(diffs), places=3)
        # d1: live lost 2 units, the variant sat out: +2 over 4 days
        self.assertEqual(s["abstainDays"], 1)
        self.assertAlmostEqual(s["leadAbstain"], 0.5)
        # d2: +2 v -2 = +4; d3 level; d4 the variant alone, -2: +2 over 4 days
        self.assertAlmostEqual(s["leadBuilt"], 0.5)

    def test_a_variant_that_only_abstains_has_no_built_lead(self):
        live = {"d1": [g(False)], "d2": [g(True)]}
        var = {"d2": [g(True)]}
        s = CR.lead_split(live, var)
        self.assertEqual(s["abstainDays"], 1)
        self.assertGreater(s["leadAbstain"], 0)
        self.assertEqual(s["leadBuilt"], 0.0)

    def test_abstaining_on_a_winning_live_day_costs(self):
        s = CR.lead_split({"d1": [g(True)]}, {})
        self.assertAlmostEqual(s["leadAbstain"], -2.0)

    def test_empty(self):
        self.assertEqual(CR.lead_split({}, {}), {"leadAbstain": 0.0, "leadBuilt": 0.0, "abstainDays": 0})


class LeadSplitLine(unittest.TestCase):
    def test_line_names_both_parts(self):
        vs = {"m7near5": {"vsLivePerDay": 1.0, "leadAbstain": 0.8, "leadBuilt": 0.2, "abstainDays": 12}}
        out = P.lead_split_line(vs, ["m7near5"], " (first price)")
        self.assertEqual(len(out), 1)
        self.assertIn("`m7near5` +1.00: +0.80 from 12 day(s) it built nothing, +0.20 from its own groups", out[0])
        self.assertIn("(first price)", out[0])

    def test_no_abstain_days_reads_as_own_groups(self):
        out = P.lead_split_line({"comp3": {"vsLivePerDay": 0.56, "leadAbstain": 0.0, "leadBuilt": 0.56, "abstainDays": 0}}, ["comp3"])
        self.assertIn("`comp3` +0.56, all from its own groups", out[0])

    def test_no_split_on_file_says_nothing(self):
        self.assertEqual(P.lead_split_line({"comp3": {"vsLivePerDay": 0.5}}, ["comp3"]), [])
        self.assertEqual(P.lead_split_line({}, ["comp3"]), [])

    def test_clean_window_carries_the_line(self):
        r = {"groups": 3, "won": 2, "expected": 1.2, "return": 1.3, "vsLivePerDay": 0.6, "pWorse": 0.1,
             "legs": 9, "daysDiffer": 2, "legsDiffer": 6, "leadAbstain": 0.5, "leadBuilt": 0.1, "abstainDays": 2}
        live = {"groups": 4, "won": 1, "expected": 1.6, "return": 0.6}
        rep = {"from": "2026-11-10", "to": "2026-12-09", "variants": {"live": live, "comp3": r}}
        out = P.clean_window_section(rep, rep, rules=())
        self.assertTrue(any(l.startswith("Where each lead comes from (first price)") for l in out))


if __name__ == "__main__":
    unittest.main()
