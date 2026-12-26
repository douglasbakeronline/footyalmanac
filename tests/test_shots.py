"""Football ratings from shots as well as goals (shots.py, 26 Dec 2026)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import build as B  # noqa: E402
import engine as E  # noqa: E402
import shots as X  # noqa: E402

HEAD = "Div,Date,HomeTeam,AwayTeam,FTHG,FTAG,HS,AS,HST,AST,AvgH\n"
TEAMS = ["Arsenal", "Chelsea", "Everton", "Fulham", "Burnley"]


def season(year):
    """Every pair once a day apart: Arsenal shoot most, every game 1-1."""
    out, d = [], 0
    for h in TEAMS:
        for a in TEAMS:
            if h != a:
                d += 1
                out.append((f"{year}-{8 + d // 28:02}-{d % 28 + 1:02}", h, a, 1, 1))
    return out


def rows(matches, code="en.1"):
    s = lambda t: 24 if t == "Arsenal" else 10
    return [{"code": code, "date": d, "home": h, "away": a, "hg": x, "ag": y,
             "all": (s(h), s(a)), "target": (s(h) // 2, s(a) // 2)} for d, h, a, x, y in matches]


class Parse(unittest.TestCase):
    def test_reads_both_kinds_and_skips_a_row_without_shots(self):
        got = X.parse(HEAD + "E0,16/08/2025,Arsenal,Chelsea,2,1,14,9,6,3,1.80\nE0,17/08/2025,Everton,Fulham,0,0,,,,,2.1\n", "en.1")
        self.assertEqual(got, [{"code": "en.1", "date": "2025-08-16", "home": "Arsenal", "away": "Chelsea",
                                "hg": 2, "ag": 1, "all": (14, 9), "target": (6, 3)}])


class Blend(unittest.TestCase):
    def test_league_total_is_unchanged_and_the_shooting_side_rises(self):
        ms = season(2025)
        sr = rows(ms)
        t = X.add(E.build_table(ms), ms, X.paired("en.1", ms, sr), X.conversion(sr))
        self.assertAlmostEqual(sum(r["xGF"] for r in t.values()), sum(r["GF"] for r in t.values()))
        goals, shots = E.strength_from_table(t), E.strength_from_table(t, shots=True)
        self.assertEqual(goals["Arsenal"], goals["Burnley"])
        self.assertGreater(shots["Arsenal"]["att"], shots["Burnley"]["att"])
        self.assertLess(shots["Arsenal"]["def"], shots["Burnley"]["def"])
        self.assertEqual(t["Arsenal"]["GF"], 8)        # what a reader sees is as played

    def test_a_game_with_no_shots_counts_its_goals(self):
        ms = [("2025-08-16", "Arsenal", "Chelsea", 3, 0)]
        t = X.add(E.build_table(ms), ms, {}, None)
        self.assertEqual((t["Arsenal"]["xGF"], t["Chelsea"]["xGA"]), (3, 3))

    def test_a_pair_whose_score_differs_is_not_used(self):
        ms = [("2025-08-16", "Arsenal", "Chelsea", 3, 0)]
        self.assertEqual(X.paired("en.1", ms, rows([("2025-08-16", "Arsenal", "Chelsea", 2, 0)])), {})


class Leagues(unittest.TestCase):
    def tearDown(self):
        X.ACTIVE.clear()

    def run_with(self, last_rows, now_rows):
        last, now = season(2025), season(2026)
        return B.shot_ratings({"en.1": ("2025-26", last)}, {"en.1": now},
                              fetch=lambda c, s: last_rows(last) if s == "2025-26" else now_rows(now))

    def test_a_paired_league_is_rated_on_shots(self):
        prior, cur = self.run_with(rows, rows)
        self.assertEqual(X.ACTIVE, {"en.1"})
        self.assertGreater(cur["en.1"]["Arsenal"]["att"], 1.1)
        self.assertGreater(prior["en.1"]["Arsenal"]["att"], 1.1)

    def test_too_few_pairs_or_no_file_keeps_the_league_on_goals(self):
        for last, now in ((lambda m: rows(m)[:10], rows), (rows, lambda m: rows(m)[:5]), (lambda m: [], rows)):
            self.assertEqual(self.run_with(last, now), ({}, {}))
            self.assertEqual(X.ACTIVE, set())

    def test_a_failed_read_never_stops_the_build(self):
        def boom(m):
            raise OSError("down")
        self.assertEqual(self.run_with(boom, rows), ({}, {}))


class Curve(unittest.TestCase):
    def test_own_curve_is_used_only_when_passed(self):
        a = E.probabilities_from_xg(2.4, 0.6)
        self.assertEqual(a, E.probabilities_from_xg(2.4, 0.6, cal=None))
        b = E.probabilities_from_xg(2.4, 0.6, cal=X.CALIBRATION)
        self.assertNotEqual(a["home"], b["home"])
        self.assertAlmostEqual(b["home"] + b["draw"] + b["away"], 1.0)


if __name__ == "__main__":
    unittest.main()
