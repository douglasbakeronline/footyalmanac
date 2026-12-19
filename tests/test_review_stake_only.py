"""19 Dec 2026: a stake-only replay variant (`flatstake`) is never named a
candidate beating live (claude/card-review-stake-only-2026-12-19.md)."""
import os, sys, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, os.path.join(HERE, ".."))

import card_review_post as P
import card_replay as CR


def var(per_day, p, legs, ret=0.8):
    return {"vsLivePerDay": per_day, "pWorse": p, "legs": legs, "return": ret,
            "groups": 30, "won": 10, "expected": 12, "emptyDays": 20}


class StakeOnly(unittest.TestCase):
    def test_flatstake_is_stake_only(self):
        self.assertTrue(P.stake_only("flatstake"))
        self.assertEqual(set(CR.VARIANTS["flatstake"]), {"CARD_STAKE"})

    def test_rule_variants_are_not(self):
        for v in ("comp3", "pay15", "m7opp5", "m7pickfair"):
            if v in CR.VARIANTS:
                self.assertFalse(P.stake_only(v), v)
        self.assertFalse(P.stake_only("no-such-variant"))

    def test_candidates_leave_out_stake_only(self):
        rep = {"variants": {"live": var(None, None, 105, 0.82), "flatstake": var(0.24, 0.17, 105),
                            "comp3": var(0.30, 0.17, 117)}}
        self.assertEqual([v for v, _ in P.candidates(rep)], ["comp3"])

    def test_line_names_it_with_why(self):
        rep = {"live": var(None, None, 105, 0.823), "flatstake": var(0.24, 0.17, 105)}
        line = " ".join(P.stake_only_line(rep))
        self.assertIn("flatstake", line)
        self.assertIn("staking less", line)
        self.assertIn("-17.7%", line)
        self.assertEqual(P.stake_only_line({"live": var(None, None, 105), "flatstake": var(-0.1, 0.8, 105)}), [])

    def test_clean_window_both_prices(self):
        fv = {"live": var(None, None, 90), "flatstake": dict(var(0.34, 0.10, 93), daysDiffer=22, legsDiffer=93),
              "comp3": dict(var(0.34, 0.10, 117), daysDiffer=8, legsDiffer=36)}
        lv = {"live": var(None, None, 80), "flatstake": dict(var(0.39, 0.11, 72), daysDiffer=17, legsDiffer=72),
              "comp3": dict(var(0.40, 0.10, 103), daysDiffer=11, legsDiffer=43)}
        out = "\n".join(P.clean_window_section({"variants": fv, "from": "2026-11-10", "to": "2026-12-18"},
                                               {"variants": lv}, rules=()))
        both = [l for l in out.splitlines() if l.startswith("Ahead of live at both prices")]
        self.assertTrue(both and "comp3" in both[0] and "flatstake" not in both[0])
        self.assertIn("staking less", out)


if __name__ == "__main__":
    unittest.main()
