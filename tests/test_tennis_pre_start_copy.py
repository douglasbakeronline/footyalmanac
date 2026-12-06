"""5 Dec 2026: Semenistaja v Cherubini (Quito, 4 Dec) was listed 15:00, began
15:05 by ESPN's record, and a 15:38 build that still saw it "pre" re-stamped
the archived row, so score_tennis refused the only copy as late and the List
2x leg sat pending. The archive now keeps the last copy published before the
listed start (preStart), score_tennis grades from it, and a staked tennis leg
settles from history-tennis/ when no grade exists."""
import json, os, sys, tempfile, unittest
from unittest import mock
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import build_tennis as B
import score_tennis as ST
import groupings as G

ROW = {"id": "186915", "tour": "WTA", "date": "2026-12-04", "time": "15:00",
       "playerA": "Darja Semenistaja", "playerB": "Diletta Cherubini",
       "pick": "Darja Semenistaja", "confidence": 0.763}


class PreStartCopy(unittest.TestCase):
    def archive(self, d, copies):
        with mock.patch.object(B, "PRED_DIR", d):
            for published, conf in copies:
                B.archive([{**ROW, "confidence": conf}], published, day="2026-12-04")
        return json.load(open(os.path.join(d, "2026-12-04.json")))

    def test_copy_after_start_keeps_the_earlier_one(self):
        with tempfile.TemporaryDirectory() as d:
            rows = self.archive(d, [("2026-12-04T01:25:07Z", 0.76), ("2026-12-04T13:59:00Z", 0.763),
                                    ("2026-12-04T15:38:51Z", 0.77)])
        r = rows[0]
        self.assertEqual(r["published"], "2026-12-04T15:38:51Z")
        self.assertEqual(r["preStart"]["published"], "2026-12-04T13:59:00Z")
        self.assertEqual(r["preStart"]["confidence"], 0.763)
        self.assertNotIn("preStart", r["preStart"])

    def test_carried_through_later_copies(self):
        with tempfile.TemporaryDirectory() as d:
            rows = self.archive(d, [("2026-12-04T13:59:00Z", 0.763), ("2026-12-04T15:38:51Z", 0.77),
                                    ("2026-12-04T16:10:00Z", 0.78)])
        self.assertEqual(rows[0]["preStart"]["published"], "2026-12-04T13:59:00Z")

    def test_none_while_before_start(self):
        with tempfile.TemporaryDirectory() as d:
            rows = self.archive(d, [("2026-12-04T01:25:07Z", 0.76), ("2026-12-04T13:59:00Z", 0.763)])
        self.assertNotIn("preStart", rows[0])

    def test_score_tennis_grades_the_pre_start_copy(self):
        with tempfile.TemporaryDirectory() as d:
            self.archive(d, [("2026-12-04T13:59:00Z", 0.763), ("2026-12-04T15:38:51Z", 0.77)])
            with mock.patch.object(B, "PRED_DIR", d):
                best, late = ST.load_predictions({"186915": "2026-12-04T15:05:00Z"})
        m = best["186915"]
        self.assertEqual(m["published"], "2026-12-04T13:59:00Z")
        self.assertEqual(m["confidence"], 0.763)
        self.assertEqual(late, 0)

    def test_pre_start_copy_after_recorded_start_refused(self):
        with tempfile.TemporaryDirectory() as d:
            self.archive(d, [("2026-12-04T14:59:00Z", 0.763), ("2026-12-04T15:38:51Z", 0.77)])
            with mock.patch.object(B, "PRED_DIR", d):
                best, late = ST.load_predictions({"186915": "2026-12-04T14:30:00Z"})
        self.assertEqual(best, {})
        self.assertEqual(late, 1)


class SettleFromHistory(unittest.TestCase):
    def index(self, matches, graded=()):
        d = tempfile.mkdtemp()
        os.makedirs(os.path.join(d, "history-tennis"))
        json.dump({"through": "2026-12-04", "matches": matches}, open(os.path.join(d, "history-tennis", "wta.json"), "w"))
        json.dump({"graded": list(graded)}, open(os.path.join(d, "tennis-record.json"), "w"))
        with mock.patch.object(G, "HERE", d):
            return G.results_index()

    LEG = {"sport": "tennis", "id": "186915", "pick": "Darja Semenistaja",
           "event": "Darja Semenistaja v Diletta Cherubini", "date": "2026-12-04"}
    RES = {"id": "186915", "date": "2026-12-04", "time": "15:05", "p0": "Darja Semenistaja",
           "p1": "Diletta Cherubini", "winner": "Darja Semenistaja",
           "note": "(4) Darja Semenistaja (LAT) bt Diletta Cherubini (ITA) 6-3 6-2"}

    def test_ungraded_leg_settles_from_the_result(self):
        st, res = G.settle(self.LEG, self.index([self.RES]))
        self.assertEqual(st, "won")
        self.assertIn("6-3 6-2", res)

    def test_grade_still_decides(self):
        st, _ = G.settle(self.LEG, self.index([self.RES], [{"key": "186915", "void": True}]))
        self.assertEqual(st, "void")

    def test_reused_id_not_settled(self):
        other = {**self.RES, "p1": "Someone Else", "winner": "Someone Else"}
        st, _ = G.settle(self.LEG, self.index([other]))
        self.assertEqual(st, "pending")

    def test_walkover_void(self):
        wo = {**self.RES, "note": "Darja Semenistaja bt Diletta Cherubini w/o"}
        st, _ = G.settle(self.LEG, self.index([wo]))
        self.assertEqual(st, "void")


if __name__ == "__main__":
    unittest.main()
