import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import scale_ladder as L


class Football(unittest.TestCase):
    def test_a_three_nil_win(self):
        r = L.football_landed(3, 0)
        self.assertTrue(r["w_o25"] and r["wtn"] and r["by3"] and r["t_o25"])
        self.assertFalse(r["w_o35"] or r["wbtts"])

    def test_a_draw(self):
        r = L.football_landed(1, 1)
        self.assertTrue(r["dc"])
        self.assertFalse(r["win"] or r["by2"] or r["w_o15"])


class Tennis(unittest.TestCase):
    def row(self, note, ok=True, **kw):
        return dict({"note": note, "ok": ok}, **kw)

    def test_the_winner_in_three_sets(self):
        sets = L.tennis_sets(self.row("(3) Ben Shelton (USA) bt (6) Arthur Fils (FRA) 6-2 3-6 6-3"))
        r = L.tennis_landed(sets)
        self.assertTrue(r["win"] and r["fs_win"] and r["g35"])
        self.assertFalse(r["straight"] or r["g55"])

    def test_the_pick_lost(self):
        sets = L.tennis_sets(self.row("A (GER) bt B (ESP) 6-4 6-4", ok=False))
        self.assertEqual(sets, [(4, 6), (4, 6)])
        self.assertFalse(L.tennis_landed(sets)["win"])

    def test_a_retirement_is_void(self):
        self.assertIsNone(L.tennis_sets(self.row("A bt B 6-4 2-1", retired=True)))


class Margins(unittest.TestCase):
    def test_rockets_by_28(self):
        r = L.margin_landed("nba", 28)
        self.assertTrue(all(r[k] for k in r))

    def test_a_three_point_nfl_win(self):
        r = L.margin_landed("nfl", 3)
        self.assertTrue(r["win"] and r["by3"])
        self.assertFalse(r["by4"] or r["by7"])


class Build(unittest.TestCase):
    def test_tallies_by_band_tier_and_needs(self):
        f = {"graded": [{"confidence": 0.9, "pick": "h", "result": [3, 0], "list": True, "date": "2026-11-10"},
                        {"confidence": 0.9, "pick": "a", "result": [1, 1], "date": "2026-11-10"}]}
        rows = list(L.rows(f, {}, {}))
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0][3], "list")
        self.assertEqual(L.band_of(0.9), "85+")
        self.assertEqual(L._done({"n": 4, "landed": 2}), {"n": 4, "landed": 2, "rate": 0.5, "needs": 2.0})


class TennisParsing(unittest.TestCase):
    def test_tie_break_scores_keep_games_not_points(self):
        sets = L.tennis_sets({"note": "A (ESP) bt B (FRA) 7-6(5) 6-7 (3) 7-5", "ok": True})
        self.assertEqual(sets, [(7, 6), (6, 7), (7, 5)])

    def test_seed_numbers_are_not_sets(self):
        sets = L.tennis_sets({"note": "(3) A (USA) bt (6) B (FRA) 6-2 6-3", "ok": True})
        self.assertEqual(sets, [(6, 2), (6, 3)])

    def test_void_and_missing_notes(self):
        self.assertIsNone(L.tennis_sets(None))
        self.assertIsNone(L.tennis_sets({"note": "A bt B 6-4 6-4", "ok": True, "void": True}))
        self.assertIsNone(L.tennis_sets({"note": "", "ok": True}))
        self.assertIsNone(L.tennis_sets({"note": "A bt B 6-4", "ok": True}))

    def test_game_margins(self):
        r = L.tennis_landed([(6, 3), (6, 3)])
        self.assertTrue(r["straight"] and r["g35"] and r["g55"])
        self.assertFalse(r["g75"])
        r = L.tennis_landed([(6, 4), (6, 4)])
        self.assertTrue(r["g35"])
        self.assertFalse(r["g55"])

    def test_first_set_lost_but_match_won(self):
        r = L.tennis_landed([(4, 6), (6, 3), (6, 4)])
        self.assertTrue(r["win"])
        self.assertFalse(r["fs_win"] or r["straight"])


class FootballEdges(unittest.TestCase):
    def test_one_nil(self):
        r = L.football_landed(1, 0)
        self.assertTrue(r["win"] and r["wtn"] and r["dc"])
        self.assertFalse(r["w_o15"] or r["by2"] or r["wbtts"])

    def test_a_loss_settles_nothing_but_the_losses(self):
        r = L.football_landed(0, 2)
        self.assertFalse(any(r.values()))

    def test_win_and_both_score(self):
        r = L.football_landed(3, 1)
        self.assertTrue(r["wbtts"] and r["by2"] and r["w_o35"])
        self.assertFalse(r["wtn"] or r["by3"])


class MarginsAndBands(unittest.TestCase):
    def test_a_loss_by_points(self):
        r = L.margin_landed("nba", -5)
        self.assertFalse(any(r.values()))

    def test_every_sport_has_bets(self):
        for sp in L.MARGINS:
            keys = [b[0] for b in L.bets_for(sp)]
            self.assertEqual(keys[0], "win")
            self.assertEqual(len(keys), len(L.MARGINS[sp]) + 1)
        self.assertEqual(L.bets_for("football"), L.FOOTBALL)
        self.assertEqual(L.bets_for("tennis"), L.TENNIS)

    def test_band_edges(self):
        self.assertIsNone(L.band_of(0.549))
        self.assertEqual(L.band_of(0.55), "55-65")
        self.assertEqual(L.band_of(0.65), "65-75")
        self.assertEqual(L.band_of(1.0), "85+")

    def test_tier_order_list_wins(self):
        self.assertEqual(L.tier_of({"list": True, "reserve": True}), "list")
        self.assertEqual(L.tier_of({"reserve": True}), "reserve")
        self.assertEqual(L.tier_of({}), "else")

    def test_done_with_no_landings_has_no_needs(self):
        self.assertEqual(L._done({"n": 3, "landed": 0}), {"n": 3, "landed": 0, "rate": 0.0})
        self.assertEqual(L._done({"n": 0, "landed": 0}), {"n": 0, "landed": 0})


class Rows(unittest.TestCase):
    def test_football_filters(self):
        g = [{"confidence": 0.54, "pick": "h", "result": [2, 0]},
             {"confidence": 0.7, "pick": "d", "result": [1, 1]},
             {"confidence": 0.7, "pick": "h", "result": [2, 0], "unrated": True},
             {"confidence": 0.7, "pick": "h"},
             {"confidence": 0.7, "pick": "a", "result": [0, 2], "reserve": True, "date": "d"}]
        out = list(L.rows({"graded": g}, {}, {}))
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0][3], "reserve")
        self.assertTrue(out[0][4]["wtn"])

    def test_sport_margin_follows_the_pick_side(self):
        g = [{"sport": "nba", "confidence": 0.8, "home": "H", "pick": "A", "score": [100, 112],
              "when": "2026-11-10T20:00"},
             {"sport": "nba", "confidence": 0.8, "home": "H", "pick": "H", "score": [100, 112]},
             {"sport": "golf", "confidence": 0.8, "score": [1, 0]},
             {"sport": "nba", "confidence": 0.8, "void": True, "score": [1, 0]}]
        out = list(L.rows({}, {}, {"graded": g}))
        self.assertEqual(len(out), 2)
        self.assertEqual(out[0][1], "2026-11-10")
        self.assertTrue(out[0][4]["by10"])
        self.assertFalse(out[1][4]["win"])

    def test_tennis_below_floor_and_retired_skipped(self):
        t = [{"confidence": 0.5, "note": "A bt B 6-4 6-4", "ok": True},
             {"confidence": 0.9, "note": "A bt B 6-4 6-4", "ok": True, "retired": True},
             {"confidence": 0.9, "note": "A bt B 6-4 6-4", "ok": True}]
        self.assertEqual(len(list(L.rows({}, {"graded": t}, {}))), 1)


class BuildFiles(unittest.TestCase):
    def test_build_from_files_splits_recent(self):
        import json, tempfile
        from datetime import date
        with tempfile.TemporaryDirectory() as d:
            fg = {"graded": [
                {"confidence": 0.9, "pick": "h", "result": [2, 0], "list": True, "date": "2026-12-01"},
                {"confidence": 0.9, "pick": "h", "result": [0, 1], "date": "2026-09-01"}]}
            with open(os.path.join(d, "record-graded.json"), "w") as f:
                json.dump(fg, f)
            out = L.build(d, today=date(2026, 12, 12))
            fb = out["sports"]["football"]
            self.assertEqual(fb["picks"], 2)
            self.assertEqual(fb["all"]["win"], {"n": 2, "landed": 1, "rate": 0.5, "needs": 2.0})
            self.assertEqual(fb["recent"]["win"]["n"], 1)
            self.assertEqual(fb["tier"]["list"]["win"]["landed"], 1)
            self.assertEqual(fb["tier"]["else"]["win"]["landed"], 0)
            self.assertIn("85+", fb["band"])

    def test_missing_files_give_empty_ladder(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(L.build(d)["sports"], {})


if __name__ == "__main__":
    unittest.main()
