"""build.decided_series: a best-of-three play-off game 3 dropped once one side
has won the first two (30 Nov 2026, MLS first round: Nashville v FC
Cincinnati and Vancouver Whitecaps v Real Salt Lake were on the board for
3 Dec at 68%, the reserve and Card-reachable, after both series ended 2-0)."""
import os, sys, unittest
from datetime import date

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)

import build  # noqa: E402

START = date(2026, 11, 30)


def r(d, h, a, hg=None, ag=None):
    return {"date": d, "home": h, "away": a, "hg": hg, "ag": ag}


class DecidedSeriesTest(unittest.TestCase):
    def test_two_nil_series_drops_game_three(self):
        fx = {"us.1": [r("2026-12-03", "Nashville", "FC Cincinnati")]}
        sofar = {"us.1": [r("2026-11-22", "Nashville", "FC Cincinnati", 0, 1),
                          r("2026-11-28", "FC Cincinnati", "Nashville", 1, 0)]}
        out = build.decided_series(fx, sofar, START)
        self.assertEqual(fx["us.1"], [])
        self.assertEqual(out, [("us.1", "2026-12-03", "Nashville", "FC Cincinnati", "FC Cincinnati")])

    def test_home_side_won_both(self):
        fx = {"us.1": [r("2026-12-03", "Vancouver Whitecaps", "Real Salt Lake"),
                       r("2026-11-23", "Vancouver Whitecaps", "Real Salt Lake", 2, 0)]}
        sofar = {"us.1": [r("2026-11-28", "Real Salt Lake", "Vancouver Whitecaps", 0, 1),
                          r("2026-11-23", "Vancouver Whitecaps", "Real Salt Lake", 2, 0)]}  # a copy in both
        out = build.decided_series(fx, sofar, START)
        self.assertEqual(len(out), 1)
        self.assertEqual([x["date"] for x in fx["us.1"]], ["2026-11-23"])  # played rows stay

    def test_one_all_series_keeps_game_three(self):
        fx = {"us.1": [r("2026-12-02", "New England Revolution", "Philadelphia Union")]}
        sofar = {"us.1": [r("2026-11-21", "New England Revolution", "Philadelphia Union", 2, 0),
                          r("2026-11-28", "Philadelphia Union", "New England Revolution", 1, 0)]}
        self.assertEqual(build.decided_series(fx, sofar, START), [])
        self.assertEqual(len(fx["us.1"]), 1)

    def test_drawn_meeting_keeps_game_three(self):
        # a level game goes to penalties: the score does not say who won
        fx = {"us.1": [r("2026-12-03", "FC Dallas", "Portland Timbers")]}
        sofar = {"us.1": [r("2026-11-21", "FC Dallas", "Portland Timbers", 3, 0),
                          r("2026-11-29", "Portland Timbers", "FC Dallas", 1, 1)]}
        self.assertEqual(build.decided_series(fx, sofar, START), [])

    def test_game_two_unplayed_keeps_game_three(self):
        fx = {"us.1": [r("2026-12-03", "FC Dallas", "Portland Timbers"),
                       r("2026-11-30", "Portland Timbers", "FC Dallas")]}
        sofar = {"us.1": [r("2026-11-21", "FC Dallas", "Portland Timbers", 3, 0)]}
        self.assertEqual(build.decided_series(fx, sofar, START), [])
        self.assertEqual(len(fx["us.1"]), 2)

    def test_two_legged_tie_return_leg_kept(self):
        # Liga MX: one meeting, then the return; never a third
        fx = {"mx.1": [r("2026-11-30", "Cruz Azul", "León")]}
        sofar = {"mx.1": [r("2026-11-27", "León", "Cruz Azul", 0, 4)]}
        self.assertEqual(build.decided_series(fx, sofar, START), [])

    def test_game_one_hosted_by_the_other_side_kept(self):
        # a best of three has game 1 and game 3 at the same ground
        fx = {"us.1": [r("2026-12-03", "Nashville", "FC Cincinnati")]}
        sofar = {"us.1": [r("2026-11-22", "FC Cincinnati", "Nashville", 1, 0),
                          r("2026-11-28", "Nashville", "FC Cincinnati", 0, 1)]}
        self.assertEqual(build.decided_series(fx, sofar, START), [])

    def test_meetings_outside_the_window_kept(self):
        # league games a month earlier are not a series
        fx = {"us.1": [r("2026-12-03", "Nashville", "FC Cincinnati")]}
        sofar = {"us.1": [r("2026-10-01", "Nashville", "FC Cincinnati", 0, 1),
                          r("2026-11-28", "FC Cincinnati", "Nashville", 1, 0)]}
        self.assertEqual(build.decided_series(fx, sofar, START), [])

    def test_cups_left_alone(self):
        code = next(c for c, m in build.E.LEAGUES.items() if m.get("cup"))
        fx = {code: [r("2026-12-03", "A", "B")]}
        sofar = {code: [r("2026-11-22", "A", "B", 0, 1), r("2026-11-28", "B", "A", 1, 0)]}
        self.assertEqual(build.decided_series(fx, sofar, START), [])


class KeptForTheListTest(unittest.TestCase):
    def test_merged_file_and_old_entries_let_go(self):
        import tempfile, json
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, build.SERIES_OVER)
            json.dump({"f|us.1|2026-09-01|A|B": "B"}, open(path, "w"))
            out = build.keep_series_over([("us.1", "2026-12-03", "Nashville", "FC Cincinnati", "FC Cincinnati")], d, START)
            self.assertEqual(out, {"f|us.1|2026-12-03|Nashville|FC Cincinnati": "FC Cincinnati"})
            self.assertEqual(json.load(open(path)), out)

    def test_daylist_does_not_pin_a_dropped_game(self):
        from datetime import datetime, timezone
        import daylist as DL
        g = {"league": "us.1", "date": "2026-12-03", "kickoff": "2026-12-03T01:00:00Z", "home": "Nashville",
             "away": "FC Cincinnati", "p": {"h": 0.68, "d": 0.2, "a": 0.12}, "confidence": 0.68,
             "list": False, "reserve": True, "published": "2026-11-30T08:00:00Z"}
        now = datetime(2026, 12, 3, 9, 0, tzinfo=timezone.utc)
        key = "f|us.1|2026-12-03|Nashville|FC Cincinnati"
        # 01:00 UTC on 3 Dec is 3 Dec in the UK
        self.assertEqual(len(DL.pinned("2026-12-03", [("football", g)], now, dropped=[])), 1)
        self.assertEqual(DL.pinned("2026-12-03", [("football", g)], now, dropped=[key]), [])
        self.assertEqual(DL.football_item(g, {})["key"], key)   # the key the build writes


if __name__ == "__main__":
    unittest.main()
