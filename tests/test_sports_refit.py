"""The Elo sports' weekly refit (sports.py --refit, 9 Dec 2026): the windows it
rolls, the gate a candidate must clear against the live entry, and the two
passes before sports.json moves."""
import json, os, sys, tempfile, unittest
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import sports


class Windows(unittest.TestCase):
    def test_mid_season(self):
        fit, check = sports.season_windows(date(2026, 12, 9))
        self.assertEqual(fit, (date(2025, 7, 1), date(2026, 7, 1)))
        self.assertEqual(check, (date(2026, 7, 1), date(2026, 12, 10)))

    def test_before_and_on_the_boundary(self):
        self.assertEqual(sports.season_windows(date(2027, 3, 1))[0], (date(2025, 7, 1), date(2026, 7, 1)))
        self.assertEqual(sports.season_windows(date(2027, 7, 1))[0], (date(2026, 7, 1), date(2027, 7, 1)))

    def test_the_by_hand_windows_did_not_move(self):
        self.assertEqual(sports.FIT, (date(2024, 7, 1), date(2025, 7, 1)))
        self.assertEqual(sports.CHECK, (date(2025, 7, 1), sports.ARCHIVE_START))


def _rows(n, conf, hit_every):
    return [(conf, i % hit_every != 0, {}) for i in range(n)]


class Verdict(unittest.TestCase):
    def test_a_clear_gain_passes(self):
        v = sports.refit_verdict([0.60] * 400, [0.62] * 400, _rows(400, 0.7, 4), _rows(400, 0.7, 4))
        self.assertTrue(v["pass"])
        self.assertAlmostEqual(v["gain"], 0.02, places=4)
        self.assertIsNone(v["why"])

    def test_too_few_games(self):
        v = sports.refit_verdict([0.60] * 100, [0.62] * 100, _rows(100, 0.7, 4), _rows(100, 0.7, 4))
        self.assertFalse(v["pass"])
        self.assertIn("under 250", v["why"])

    def test_a_gain_under_the_bar(self):
        v = sports.refit_verdict([0.6200] * 400, [0.6201] * 400, _rows(400, 0.7, 4), _rows(400, 0.7, 4))
        self.assertFalse(v["pass"])
        self.assertIn("gain", v["why"])

    def test_worse_never_passes(self):
        v = sports.refit_verdict([0.64] * 400, [0.62] * 400, _rows(400, 0.7, 4), _rows(400, 0.7, 4))
        self.assertFalse(v["pass"])

    def test_the_honesty_guard(self):
        # better log loss, but its 65%+ calls are quoted five points further from what they land
        v = sports.refit_verdict([0.60] * 400, [0.62] * 400, _rows(400, 0.80, 4), _rows(400, 0.75, 4))
        self.assertFalse(v["pass"])
        self.assertIn("gap widens", v["why"])

    def test_different_games_are_refused(self):
        v = sports.refit_verdict([0.6] * 400, [0.62] * 399, [], [])
        self.assertFalse(v["pass"])
        self.assertIn("different games", v["why"])

    def test_a_candidate_that_does_not_beat_home_is_refused(self):
        v = sports.refit_verdict([0.60] * 400, [0.62] * 400, _rows(400, 0.7, 4), _rows(400, 0.7, 4), publish=False)
        self.assertFalse(v["pass"])
        self.assertIn("home side", v["why"])


class TwoPasses(unittest.TestCase):
    def test_same_candidate_twice_applies(self):
        c = {"params": {"k": 20}, "cal": None}
        apply, st = sports.consecutive_passes("nba", c, True, {}, "2026-12-07")
        self.assertFalse(apply)
        self.assertEqual(st["nba"]["passes"], 1)
        apply, st = sports.consecutive_passes("nba", c, True, st, "2026-12-14")
        self.assertTrue(apply)
        self.assertNotIn("nba", st)

    def test_the_same_week_read_again_is_not_a_second_pass(self):
        c = {"params": {"k": 20}, "cal": None}
        _, st = sports.consecutive_passes("nba", c, True, {}, "2026-12-07")
        apply, st2 = sports.consecutive_passes("nba", c, True, st, "2026-12-07")     # a re-run the same day
        self.assertFalse(apply)
        self.assertEqual(st2["nba"]["passes"], 1)
        apply, st3 = sports.consecutive_passes("nba", c, True, st2, "2026-12-10")    # three days on
        self.assertFalse(apply)
        self.assertEqual(st3["nba"], st["nba"])
        apply, _ = sports.consecutive_passes("nba", c, True, st3, "2026-12-14")
        self.assertTrue(apply)

    def test_a_failed_week_or_a_new_candidate_starts_again(self):
        c = {"params": {"k": 20}, "cal": None}
        _, st = sports.consecutive_passes("nba", c, True, {}, "2026-12-07")
        _, st2 = sports.consecutive_passes("nba", c, False, st, "2026-12-14")
        self.assertNotIn("nba", st2)
        apply, st3 = sports.consecutive_passes("nba", {"params": {"k": 25}, "cal": None}, True, st, "2026-12-14")
        self.assertFalse(apply)
        self.assertEqual((st3["nba"]["passes"], st3["nba"]["since"]), (1, "2026-12-14"))


class ListBar(unittest.TestCase):
    """A candidate that would move the sport's Daily List bar is never applied by the refit."""
    def setUp(self):
        self.old = (sports.history_for, sports.tune_sport, sports.replay, sports.losses)
        sports.history_for = lambda s: [{"final": True}]
        sports.replay = lambda games, p: (None, [])
        sports.losses = lambda preds, win, cal=None: ([0.60] * 400 if cal == "cand" else [0.62] * 400, _rows(400, 0.7, 4))

    def tearDown(self):
        sports.history_for, sports.tune_sport, sports.replay, sports.losses = self.old

    def _run(self, cand_bar):
        sports.tune_sport = lambda sport, verbose=True, fit=None, check=None: {
            "params": {"k": 16}, "cal": "cand", "publish": True, "listMin": cand_bar}
        return sports.refit_sport("nba", {"params": {"k": 12}, "cal": None, "listMin": 0.8}, date(2026, 12, 9))[1]

    def test_same_bar_passes(self):
        self.assertTrue(self._run(0.8)["pass"])

    def test_a_moved_or_lost_bar_is_left_to_tune(self):
        for bar in (0.75, None):
            v = self._run(bar)
            self.assertFalse(v["pass"])
            self.assertIn("Daily List bar would move", v["why"])


class Refit(unittest.TestCase):
    """refit() end to end on a stubbed read: what it writes and when."""
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.old = (sports.PARAMS, sports.REFIT_PENDING, sports.refit_sport, dict(sports.SPORTS))
        sports.PARAMS = os.path.join(self.dir.name, "sports.json")
        sports.REFIT_PENDING = os.path.join(self.dir.name, "sports-pending.json")
        for k in list(sports.SPORTS):
            if k not in ("nba", "nhl"): sports.SPORTS.pop(k)
        self.live = {"nba": {"params": {"k": 12}, "cal": None, "publish": True, "listMin": 0.75},
                     "nhl": {"params": {"k": 20}, "cal": None, "publish": False}, "generated": "2026-11-30"}
        with open(sports.PARAMS, "w") as f: json.dump(self.live, f)
        self.verdict = {"n": 400, "gain": 0.002, "pWorse": 0.1, "gapLive": 0.01, "gapCand": 0.01, "pass": True, "why": None}
        self.cand = {"params": {"k": 16}, "cal": {"a": 0.0, "b": 1.0}, "publish": True, "listMin": 0.8}
        sports.refit_sport = lambda sport, live, today=None: (self.cand, self.verdict)

    def tearDown(self):
        sports.PARAMS, sports.REFIT_PENDING, sports.refit_sport, saved = self.old
        sports.SPORTS.clear(); sports.SPORTS.update(saved)
        self.dir.cleanup()

    def _params(self):
        with open(sports.PARAMS) as f: return json.load(f)

    def test_first_pass_waits_second_applies(self):
        out = sports.refit(date(2026, 12, 7))
        self.assertEqual(self._params(), self.live)
        self.assertIn("pass 1 of 2", "\n".join(out))
        with open(sports.REFIT_PENDING) as f: self.assertEqual(json.load(f)["nba"]["passes"], 1)
        out = sports.refit(date(2026, 12, 14))
        P = self._params()
        self.assertEqual(P["nba"]["params"], {"k": 16})
        self.assertEqual(P["nba"]["refit"]["date"], "2026-12-14")
        self.assertEqual(P["generated"], "2026-12-14")
        self.assertIn("APPLIED", "\n".join(out))
        with open(sports.REFIT_PENDING) as f: self.assertEqual(json.load(f), {})

    def test_an_unpublished_sport_is_never_refitted(self):
        out = "\n".join(sports.refit(date(2026, 12, 7)) + sports.refit(date(2026, 12, 14)))
        self.assertIn("refit nhl: not published", out)
        self.assertEqual(self._params()["nhl"], self.live["nhl"])

    def test_a_fail_clears_the_run_and_writes_nothing(self):
        sports.refit(date(2026, 12, 7))
        self.verdict = dict(self.verdict, **{"pass": False, "why": "p(worse) 0.40, over 0.3"})
        out = sports.refit(date(2026, 12, 14))
        self.assertEqual(self._params(), self.live)
        self.assertIn("no change (p(worse) 0.40", "\n".join(out))
        with open(sports.REFIT_PENDING) as f: self.assertEqual(json.load(f), {})

    def test_dry_run_writes_nothing(self):
        sports.refit(date(2026, 12, 7), write=False)
        self.assertFalse(os.path.exists(sports.REFIT_PENDING))
        self.assertEqual(self._params(), self.live)


if __name__ == "__main__":
    unittest.main()
