import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import card_publish_drift as D  # noqa: E402


def item(day, legs, rule=14, wide=False, kind="card", gone=False):
    it = {"kind": kind, "source": "build", "first": {"rule": rule, "wide": wide, "legs": legs}}
    if gone:
        it["gone"] = "2026-12-01T00:00:00Z"
    return (day, it)


def leg(ev, fair, p=0.7, sport="football"):
    return {"event": ev, "pick": ev.split(" v ")[0], "sport": sport, "pModel": p, "fair": fair}


class PublishDriftTest(unittest.TestCase):
    def test_first_fair_reads_priced_then_real_price(self):
        self.assertEqual(D.first_fair({"priced": {"fair": 0.6}, "est": True, "fair": 0.9}), 0.6)
        self.assertEqual(D.first_fair({"est": False, "fair": 0.55}), 0.55)
        self.assertIsNone(D.first_fair({"est": True, "fair": 0.55}))

    def test_move_of(self):
        self.assertEqual(D.move_of(0.60, 0.58), "drifted")
        self.assertEqual(D.move_of(0.60, 0.62), "shortened")
        self.assertEqual(D.move_of(0.60, 0.605), "flat")
        self.assertIsNone(D.move_of(None, 0.6))

    def test_published_legs_filters_and_dedupes(self):
        pool = {("A v B", "A"): {"priced": {"fair": 0.62}, "lastFair": 0.61},
                ("C v D", "C"): {"est": True, "fair": 0.7},          # no real price: left out
                ("E v F", "E"): {"est": False, "fair": 0.66, "lastFair": 0.7}}
        items = [item("2026-11-20", [leg("A v B", 0.60), leg("C v D", 0.6)]),
                 item("2026-11-20", [leg("A v B", 0.59)]),            # same leg again: first kept
                 item("2026-11-21", [leg("E v F", 0.65)], rule=6),    # bookmaker-rule Card: out
                 item("2026-11-21", [leg("E v F", 0.65)], wide=True), # filler: out
                 item("2026-11-05", [leg("E v F", 0.65)]),            # before the window
                 item("2026-11-22", [leg("E v F", 0.64)], gone=True)]
        out = D.published_legs(items, pool)
        self.assertEqual([(l["event"], l["fairPub"]) for l in out], [("A v B", 0.60), ("E v F", 0.64)])
        self.assertEqual(out[0]["fairFirst"], 0.62)
        self.assertTrue(out[1]["gone"])

    def test_read_splits_by_move(self):
        legs = [{"sport": "football", "p": 0.7, "fairFirst": 0.62, "fairPub": 0.60, "fairLast": 0.60, "won": True},
                {"sport": "nba", "p": 0.7, "fairFirst": 0.62, "fairPub": 0.62, "fairLast": 0.65, "won": False},
                {"sport": "nba", "p": 0.7, "fairFirst": 0.62, "fairPub": 0.62, "fairLast": 0.62, "won": None}]
        r = D.read(legs)
        self.assertEqual(r["all"]["p"], {"n": 2, "won": 1, "expected": 1.4, "z": -0.62})
        self.assertEqual(r["beforePub"]["drifted"]["model"]["won"], 1)
        self.assertEqual(r["beforePub"]["flat"]["model"]["n"], 1)
        self.assertEqual(r["afterPub"]["shortened"]["fair"]["expected"], 0.65)
        self.assertEqual(r["bySport"]["nba"]["n"], 1)


if __name__ == "__main__":
    unittest.main()
