"""sports_check.py's small helpers: the two game shapes, score totals, the
matcher's time window and swapped sides, the near-game names, the state file
reader and writer, and which disagreements stand. Standard library only."""
import json, os, sys, tempfile, unittest
from datetime import datetime, timezone
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import sports_check as SC


def game(h="Utah Jazz", a="Los Angeles Lakers", t="2026-11-30T21:00:00+00:00", sh=100, sa=90, gid=1, st="FT"):
    return {"id": gid, "date": t, "status": {"short": st}, "teams": {"home": {"name": h}, "away": {"name": a}},
            "scores": {"home": {"total": sh}, "away": {"total": sa}}}


def row(h="Utah Jazz", a="Los Angeles Lakers", when="2026-11-30T21:00Z"):
    return {"home": h, "away": a, "when": when}


class Total(unittest.TestCase):
    def test_shapes(self):
        self.assertEqual(SC._total({"total": 7}), 7)
        self.assertEqual(SC._total(7), 7)
        self.assertIsNone(SC._total({"total": None}))
        self.assertIsNone(SC._total(None))
        self.assertIsNone(SC._total("7"))


class GameOf(unittest.TestCase):
    def test_flat_shape(self):
        gid, t, st, h, a, sh, sa = SC.game_of(game())
        self.assertEqual((gid, st, h, a, sh, sa), (1, "FT", "Utah Jazz", "Los Angeles Lakers", 100, 90))
        self.assertEqual(t, datetime(2026, 11, 30, 21, 0, tzinfo=timezone.utc))

    def test_timestamp_fallback_and_missing_parts(self):
        ts = int(datetime(2026, 11, 30, 18, 0, tzinfo=timezone.utc).timestamp())
        g = {"id": 5, "timestamp": ts, "teams": {}, "scores": {}}
        gid, t, st, h, a, sh, sa = SC.game_of(g)
        self.assertEqual((gid, st, h, a, sh, sa), (5, "", "", "", None, None))
        self.assertEqual(t, datetime.fromtimestamp(ts, timezone.utc))

    def test_no_date_at_all(self):
        self.assertIsNone(SC.game_of({"id": 1})[1])


class Match(unittest.TestCase):
    def test_exact_and_swapped(self):
        got = SC.match(row(), [game()])
        self.assertEqual((got[0], got[1], got[4]), (1, "FT", [100, 90]))
        sw = SC.match(row("Los Angeles Lakers", "Utah Jazz"), [game()])
        self.assertEqual(sw[4], [90, 100])         # scores follow the row's home and away

    def test_window(self):
        near = game(t="2026-11-30T23:59:00+00:00")
        far = game(t="2026-12-01T00:30:00+00:00")
        self.assertIsNotNone(SC.match(row(), [near]))
        self.assertIsNone(SC.match(row(), [far]))

    def test_no_time_on_row_matches_on_names(self):
        self.assertIsNotNone(SC.match({"home": "Utah Jazz", "away": "Los Angeles Lakers"},
                                      [game(t="2020-01-01T00:00:00+00:00")]))

    def test_picks_the_right_game(self):
        games = [game("Boston Celtics", "Miami Heat", gid=1), game(gid=2)]
        self.assertEqual(SC.match(row(), games)[0], 2)

    def test_empty(self):
        self.assertIsNone(SC.match(row(), []))


class NearGames(unittest.TestCase):
    def test_named_first_then_timed(self):
        games = [game("Boston Celtics", "Miami Heat", t="2026-11-30T21:30:00+00:00"),
                 game("Utah Jazz", "Denver Nuggets", t="2026-11-30T02:00:00+00:00")]
        got = SC.near_games(row("Utah Jazz", "Nobody FC"), games)
        self.assertEqual(got, ["Utah Jazz v Denver Nuggets 02:00", "Boston Celtics v Miami Heat 21:30"])

    def test_none_and_unrelated(self):
        self.assertEqual(SC.near_games(row(), None), [])
        self.assertEqual(SC.near_games(row("A Team", "B Team"),
                                       [game("Boston Celtics", "Miami Heat", t="2026-11-29T01:00:00+00:00")]), [])

    def test_cap(self):
        games = [game("Utah Jazz", f"Team {i}", gid=i) for i in range(6)]
        self.assertEqual(len(SC.near_games(row("Utah Jazz", "Zzz"), games)), SC.NEAR_KEEP)


class Sim(unittest.TestCase):
    def test_range(self):
        self.assertEqual(SC._sim("Utah Jazz", "Utah Jazz"), 1.0)
        self.assertLess(SC._sim("Utah Jazz", "Boston Celtics"), 0.5)


class Files(unittest.TestCase):
    def test_load_default_on_missing_or_corrupt(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(SC._load(os.path.join(d, "nope.json"), {"x": 1}), {"x": 1})
            p = os.path.join(d, "bad.json")
            open(p, "w").write("{not json")
            self.assertEqual(SC._load(p, []), [])

    def test_write_round_trips_and_leaves_no_tmp(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "a", "b", "s.json")
            SC._write(p, {"b": 1, "a": "é"})
            self.assertEqual(SC._load(p, None), {"a": "é", "b": 1})
            self.assertEqual(open(p, encoding="utf-8").read(), '{"a":"é","b":1}')
            self.assertEqual(os.listdir(os.path.dirname(p)), ["s.json"])


class Doubt(unittest.TestCase):
    def test_doubt(self):
        self.assertFalse(SC._doubt({}))
        self.assertTrue(SC._doubt({"reads": SC.CONFIRM_READS - 1}))
        self.assertFalse(SC._doubt({"reads": SC.CONFIRM_READS}))

    def test_disagreements_skip_doubts_and_key_both_dates(self):
        with tempfile.TemporaryDirectory() as d:
            ent = {"date": "2026-06-30", "home": "H", "away": "A", "when": "2026-06-30T23:30:00Z"}
            SC._write(os.path.join(d, "periods", SC.STATE), {"disagree": {
                "1": dict(ent, reads=SC.CONFIRM_READS),
                "2": dict(ent, home="Doubtful", reads=1)}})
            got = SC.disagreements(d)
            self.assertEqual(set(got), {("2026-06-30", "H", "A"), ("2026-07-01", "H", "A")})
            self.assertEqual(got[("2026-06-30", "H", "A")]["src"], "API-Sports")

    def test_missing_state(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(SC.disagreements(d), {})


if __name__ == "__main__":
    unittest.main()
