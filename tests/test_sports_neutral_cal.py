"""A neutral court and the calibration's home term (27 Nov 2026, sports.NEUTRAL0)."""
import math
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import sports  # noqa: E402

CAL = {"a": -0.03, "b": 0.92, "early": {"a": 0.31, "b": 0.98}, "months": [11, 12]}


def logit(p):
    return math.log(p / (1 - p))


class NeutralIntercept(unittest.TestCase):
    def test_old_cal_unchanged_at_a_neutral_site(self):
        # sports.json as it stands carries no flag: the board's numbers do not move
        for when in ("2026-11-27T20:00Z", "2027-02-01T20:00Z"):
            self.assertEqual(sports.calibrate(0.7, CAL, when, True), sports.calibrate(0.7, CAL, when))

    def test_flag_drops_the_intercept_at_a_neutral_site_only(self):
        cal = {**CAL, "neutral0": True}
        p = sports.calibrate(0.7, cal, "2026-11-27T20:00Z", True)
        self.assertAlmostEqual(logit(p), 0.98 * logit(0.7), places=9)
        p = sports.calibrate(0.7, cal, "2027-02-01T20:00Z", True)
        self.assertAlmostEqual(logit(p), 0.92 * logit(0.7), places=9)
        # a venue game keeps the full curve
        self.assertEqual(sports.calibrate(0.7, cal, "2026-11-27T20:00Z", False),
                         sports.calibrate(0.7, CAL, "2026-11-27T20:00Z"))

    def test_neutral_symmetry(self):
        # with no intercept, swapping the listed sides swaps the chance
        cal = {**CAL, "neutral0": True}
        a = sports.calibrate(0.64, cal, "2026-11-27T20:00Z", True)
        b = sports.calibrate(0.36, cal, "2026-11-27T20:00Z", True)
        self.assertAlmostEqual(a + b, 1.0, places=9)

    def test_fit_on_venue_games_only(self):
        def game(i, neutral, home_won):
            return ({"when": f"2024-11-{1 + i % 28:02d}T20:00Z", "hs": 70 if home_won else 60,
                     "as": 60 if home_won else 70, "neutral": neutral}, 0.6, True)
        venue = [game(i, False, i % 3 != 0) for i in range(300)]
        late = [({**g, "when": "2025-02" + g["when"][7:]}, p, w) for g, p, w in venue]
        neutral = [game(i, True, False) for i in range(300)]   # listed sides that always lose
        win = sports.FIT
        plain = sports.fit_phase_calibration(venue + late + neutral, win, (11, 12))
        venue_only = sports.fit_phase_calibration(venue + late, win, (11, 12))
        flagged = sports.fit_phase_calibration(venue + late + neutral, win, (11, 12), neutral0=True)
        self.assertTrue(flagged["neutral0"])
        self.assertNotIn("neutral0", plain)
        self.assertEqual(flagged["early"], venue_only["early"])
        self.assertNotEqual(plain["early"], venue_only["early"])

    def test_ncaab_is_the_only_sport(self):
        self.assertEqual(sports.NEUTRAL0, {"ncaab"})
        self.assertTrue(sports.NEUTRAL0 <= set(sports.PHASE_MONTHS))

    def test_live_curve_carries_the_flag(self):
        # 28 Nov 2026: the refit that switched it on. A later sports.json
        # written without the flag would hand the +0.31 back to the side
        # ESPN lists first at a neutral court.
        cal = (sports.load_params().get("ncaab") or {}).get("cal") or {}
        self.assertTrue(cal.get("neutral0"))
        when = "2026-11-29T20:00Z"
        self.assertAlmostEqual(sports.calibrate(0.64, cal, when, True) + sports.calibrate(0.36, cal, when, True), 1.0, places=9)
        self.assertLess(sports.calibrate(0.7, cal, when, True), sports.calibrate(0.7, cal, when, False))


class NeutralEarlySlope(unittest.TestCase):
    """28 Nov 2026 (the owner's call): a neutral court in the early months
    takes its own, flatter slope ("nb" on the early curve)."""
    CAL = {**CAL, "neutral0": True, "early": {"a": 0.31, "b": 0.98, "nb": 0.7}}

    def test_slope_only_at_an_early_neutral_court(self):
        p = sports.calibrate(0.7, self.CAL, "2026-11-29T20:00Z", True)
        self.assertAlmostEqual(logit(p), 0.7 * logit(0.7), places=9)
        # a venue game in the same month keeps the early curve whole
        self.assertAlmostEqual(logit(sports.calibrate(0.7, self.CAL, "2026-11-29T20:00Z", False)),
                               0.31 + 0.98 * logit(0.7), places=9)
        # a neutral court after the early months: the late slope, no intercept
        self.assertAlmostEqual(logit(sports.calibrate(0.7, self.CAL, "2027-03-12T20:00Z", True)),
                               0.92 * logit(0.7), places=9)

    def test_it_only_lowers_a_quote_and_stays_symmetric(self):
        for raw in (0.55, 0.64, 0.8, 0.93):
            with_nb = sports.calibrate(raw, self.CAL, "2026-12-20T20:00Z", True)
            without = sports.calibrate(raw, {**self.CAL, "early": {"a": 0.31, "b": 0.98}}, "2026-12-20T20:00Z", True)
            self.assertLess(with_nb, without)
            self.assertGreater(with_nb, 0.5)   # never flips the pick
            self.assertAlmostEqual(with_nb + sports.calibrate(1 - raw, self.CAL, "2026-12-20T20:00Z", True), 1.0, places=9)

    def test_no_flag_no_slope(self):
        # "nb" without neutral0 is never read
        cal = {k: v for k, v in self.CAL.items() if k != "neutral0"}
        self.assertEqual(sports.calibrate(0.7, cal, "2026-11-29T20:00Z", True),
                         sports.calibrate(0.7, cal, "2026-11-29T20:00Z", False))

    def _games(self, n_neutral):
        def game(i, neutral, home_won, month="11"):
            return ({"when": f"2024-{month}-{1 + i % 28:02d}T20:00Z", "hs": 70 if home_won else 60,
                     "as": 60 if home_won else 70, "neutral": neutral}, 0.75, True)
        venue = [game(i, False, i % 4 != 0) for i in range(400)]
        late = [({**g, "when": "2025-02" + g["when"][7:]}, p, w) for g, p, w in venue]
        # rated 75%, winning only 60%: a slope well under 1
        neutral = [game(i, True, i % 5 < 3) for i in range(n_neutral)]
        return venue + late + neutral

    def test_fit_writes_the_slope_from_early_neutral_games(self):
        cal = sports.fit_phase_calibration(self._games(300), sports.FIT, (11, 12), neutral0=True, neutral_b=True)
        nb = cal["early"]["nb"]
        self.assertAlmostEqual(nb, logit(0.6) / logit(0.75), places=3)
        self.assertNotIn("nb", cal)   # the late curve has none
        plain = sports.fit_phase_calibration(self._games(300), sports.FIT, (11, 12), neutral0=True)
        self.assertNotIn("nb", plain["early"])
        self.assertEqual({k: v for k, v in cal["early"].items() if k != "nb"}, plain["early"])

    def test_too_few_neutral_games_no_slope(self):
        cal = sports.fit_phase_calibration(self._games(sports.NEUTRAL_B_MIN_N - 1), sports.FIT, (11, 12),
                                           neutral0=True, neutral_b=True)
        self.assertNotIn("nb", cal["early"])

    def test_live_curve_carries_the_slope(self):
        cal = (sports.load_params().get("ncaab") or {}).get("cal") or {}
        nb = (cal.get("early") or {}).get("nb")
        self.assertTrue(cal.get("neutral0"))
        self.assertIsNotNone(nb)
        self.assertTrue(0.4 < nb < cal["early"]["b"])
        self.assertEqual(sports.NEUTRAL_EARLY_B, {"ncaab"})
        self.assertTrue(sports.NEUTRAL_EARLY_B <= sports.NEUTRAL0)


if __name__ == "__main__":
    unittest.main()
