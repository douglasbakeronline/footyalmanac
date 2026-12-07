"""tools/value_singles.py: the value-singles read (7 Dec 2026). Advisory tool;
these pin the two things a wrong answer would hide in: which copy of a fixture
is read, and which outcomes the rule backs."""
import os, sys, unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import value_singles as V


def row(pub, p=(0.5, 0.3, 0.2), best=(2.2, 3.2, 4.0), avg=(2.1, 3.1, 3.8), **kw):
    r = {"league": "en.1", "date": "2026-11-01", "home": "A", "away": "B", "p": {"h": p[0], "d": p[1], "a": p[2]},
         "published": pub, "kickoff": "2026-11-01T15:00:00Z",
         "market": {"p": [0.44, 0.29, 0.27], "best": list(best), "avg": list(avg), "books": 6}}
    r.update(kw); return r


GRADED = [{"league": "en.1", "date": "2026-11-01", "home": "A", "away": "B", "actual": "h", "verified": "verified",
           "kickoff": "2026-11-01T15:00:00Z"}]


class Fixtures(unittest.TestCase):
    def test_one_row_a_fixture_the_latest_copy_before_kickoff(self):
        days = [[row("2026-10-30T07:00:00Z", best=(2.5, 3.2, 4.0))], [row("2026-11-01T12:00:00Z", best=(2.2, 3.2, 4.0))],
                [row("2026-11-01T16:00:00Z", best=(9.0, 3.2, 4.0))]]          # the last was written after kick-off
        rows = V.fixtures(days, GRADED)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["best"][0], 2.2)
        self.assertEqual(rows[0]["actual"], 0)

    def test_unpriced_ungraded_and_late_rows_are_left_out(self):
        self.assertEqual(V.fixtures([[row("2026-11-01T12:00:00Z", market=None)]], GRADED), [])
        self.assertEqual(V.fixtures([[row("2026-11-01T12:00:00Z", best=(2.2, 1.0, 4.0))]], GRADED), [])
        self.assertEqual(V.fixtures([[row("2026-11-01T12:00:00Z", home="C")]], GRADED), [])
        late = [dict(GRADED[0], verified="late")]
        self.assertEqual(V.fixtures([[row("2026-11-01T12:00:00Z")]], late), [])

    def test_blind_spot_rows_are_marked(self):
        self.assertTrue(V.fixtures([[row("2026-11-01T12:00:00Z", celtic=True)]], GRADED)[0]["blind"])


class Bets(unittest.TestCase):
    def setUp(self):
        self.rows = V.fixtures([[row("2026-11-01T12:00:00Z")]], GRADED)   # value: home +10%, draw -4%, away -20%

    def test_backs_every_outcome_over_the_line_and_only_those(self):
        b = V.value_bets(self.rows, "best", 0.05)
        self.assertEqual(len(b), 1)
        self.assertAlmostEqual(b[0][1], 1.2)                 # home won, at the best price
        self.assertAlmostEqual(V.value_bets(self.rows, "avg", 0.05)[0][1], 1.1)   # judged at best, settled at average
        self.assertEqual(len(V.value_bets(self.rows, "best", -9)), 3)
        self.assertEqual(len(V.value_bets(self.rows, "best", -9, 0)), 2)          # the two with no value
        self.assertEqual(V.value_bets(self.rows, "best", 0.05, outcomes=(1, 2)), [])

    def test_a_loser_costs_the_stake(self):
        lost = V.fixtures([[row("2026-11-01T12:00:00Z")]], [dict(GRADED[0], actual="a")])
        self.assertEqual(V.value_bets(lost, "best", 0.05)[0][1], -1.0)

    def test_favourite_and_price_cuts(self):
        self.assertEqual(len(V.value_bets(self.rows, "best", 0.05, fav=True)), 1)
        self.assertEqual(V.value_bets(self.rows, "best", 0.05, fav=False), [])
        self.assertEqual(V.value_bets(self.rows, "best", 0.05, omin=3.0), [])

    def test_the_mirror_reads_the_models_pick_by_its_lead(self):
        self.assertEqual(len(V.pick_bets(self.rows, "best", 0.05, 0.10, floor=0.5)), 1)   # 50% v 44%
        self.assertEqual(V.pick_bets(self.rows, "best", 0.10, None, floor=0.5), [])
        self.assertEqual(V.pick_bets(self.rows, "best", floor=0.6), [])

    def test_tally_and_p_loss(self):
        t = V.tally([("d1", 1.0, 0.5), ("d1", -1.0, 0.5), ("d2", -1.0, 0.4)])
        self.assertEqual((t["n"], t["won"], t["profit"]), (3, 1, -1.0))
        self.assertEqual(V.p_loss([("d1", -1.0, 0.5), ("d2", -1.0, 0.5)]), 1.0)
        self.assertEqual(V.tally([]), {"n": 0})

    def test_ledger_reads_the_other_sports_pick_only(self):
        led = [{"sport": "nba", "date": "2026-11-01", "conf": 0.7, "result": "won", "first": {"o": 1.6, "b": 1.65}},
               {"sport": "nba", "date": "2026-11-01", "conf": 0.7, "result": "lost", "first": {"o": 1.3}},
               {"sport": "football", "date": "2026-11-01", "conf": 0.7, "result": "won", "first": {"o": 2.0}},
               {"sport": "nba", "date": "2026-11-02", "conf": 0.7, "result": None, "first": {"o": 2.0}}]
        d = V.ledger_bets(led)
        self.assertEqual(list(d), ["nba"])
        self.assertEqual((len(d["nba"]["value"]), len(d["nba"]["rest"])), (1, 1))
        self.assertAlmostEqual(d["nba"]["value"][0][1], 0.65)


if __name__ == "__main__":
    unittest.main()
