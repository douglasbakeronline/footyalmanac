"""odds.match_af refuses another competition's fixture (17 Dec 2026,
claude/af-match-league-guard-2026-12-17.md). The eight graded results
periods.py had named as "scored another way" were all a fixture of another
league whose names cleared 0.5; build.py and markets.py price through the same
matcher."""
import gzip, json, os, sys, tempfile, unittest
from datetime import date, datetime, timezone
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import odds as O
import periods, sources

T = datetime(2026, 11, 28, 15, tzinfo=timezone.utc)


class Guard(unittest.TestCase):
    def test_the_eight_cases_shape_still_clear_the_names(self):
        # the names alone pass, which is why the guard is needed
        self.assertGreaterEqual(min(O.name_sim("Mintack", "Manacor"), O.name_sim("Tonnerre", "Porreres")), 0.5)

    def test_another_league_id_refused(self):
        idx = [("9", T, "Manacor", "Porreres", 999, "Spain")]
        self.assertEqual(O.match_af([("a", T, "2026-11-28", "Mintack", "Tonnerre")], idx), {"a": "9"})
        self.assertEqual(O.match_af([("a", T, "2026-11-28", "Mintack", "Tonnerre", "af.813")], idx), {})

    def test_refused_keys_named(self):
        idx = [("9", T, "Manacor", "Porreres", 999, "Spain")]
        other = []
        O.match_af([("a", T, "2026-11-28", "Mintack", "Tonnerre", "af.813"),
                    ("b", T, "2026-11-28", "Celtic", "Rangers", "af.813")], idx, refused=other)
        self.assertEqual(other, ["a"])

    def test_same_country_other_league_refused_by_id(self):
        idx = [("9", T, "Kalamata", "Levadiakos", 494, "Greece")]
        self.assertEqual(O.match_af([("a", T, "2026-11-28", "Kastoria", "Vatolakkos", "af.578")], idx), {})

    def test_own_league_id_kept(self):
        idx = [("9", T, "Tonnerre B", "Mintack FC", 813, "Cameroon"),
               ("8", T, "Mintack", "Tonnerre", 813, "Cameroon")]
        self.assertEqual(O.match_af([("a", T, "2026-11-28", "Mintack", "Tonnerre", "af.813")], idx), {"a": "8"})

    def test_weak_names_other_country_refused_without_an_id(self):
        # py.1 has no API-Football id on file: the country decides
        self.assertIsNone(O.af_league_id("py.1"))
        idx = [("9", T, "Deportivo Lara", "Fundación Lara Deportiva", 299, "Venezuela")]
        self.assertEqual(O.match_af([("a", T, "2026-11-28", "Sportivo Trinidense", "Deportivo Recoleta", "py.1")], idx), {})

    def test_strong_names_survive_a_country_spelling(self):
        idx = [("9", T, "Olimpia", "Cerro Porteno", 250, "Paraguay-X")]
        self.assertEqual(O.match_af([("a", T, "2026-11-28", "Olimpia", "Cerro Porteño", "py.1")], idx), {"a": "9"})

    def test_country_spelled_with_a_hyphen_is_the_same(self):
        idx = [("9", T, "Sparta Praha B", "Viktoria Plzen B", None, "Czech-Republic")]
        out = O.match_af([("a", T, "2026-11-28", "Sparta Prague B", "Plzen B", "cze.1")], idx)
        # cze.1's id (345) is known, but the row carries none: only the country is read, and it agrees
        self.assertEqual(out, {"a": "9"})

    def test_continental_board_league_skips_the_country(self):
        idx = [("9", T, "Celtic", "Rangers", None, "Scotland")]
        self.assertEqual(O.match_af([("a", T, "2026-11-28", "Celtic", "Rangers", "eu.cl")], idx), {"a": "9"})

    def test_old_four_field_index_rows_still_read(self):
        idx = [("9", T, "Manacor", "Porreres")]
        self.assertEqual(O.match_af([("a", T, "2026-11-28", "Mintack", "Tonnerre", "af.813")], idx), {"a": "9"})

    def test_league_ids(self):
        self.assertEqual(O.af_league_id("af.813"), 813)
        self.assertEqual(O.af_league_id("en.1"), 39)
        self.assertEqual(O.af_league_id("en.5"), 43)
        self.assertIsNone(O.af_league_id("eu.cl"))
        self.assertIsNone(O.af_league_id(None))


def _row(lid, country, fid, home, away, ft, ht):
    return sources._compact({"league": {"id": lid, "season": 2026, "country": country},
                             "fixture": {"id": fid, "date": "2026-11-28T15:00:00+00:00", "status": {"short": "FT"}},
                             "teams": {"home": {"name": home}, "away": {"name": away}},
                             "score": {"fulltime": {"home": ft[0], "away": ft[1]},
                                       "halftime": {"home": ht[0], "away": ht[1]}}})


class Periods(unittest.TestCase):
    KEY = "af.813|2026-11-28|Mintack|Tonnerre"

    def test_old_disagreement_looked_for_again_and_refused(self):
        with tempfile.TemporaryDirectory() as here:
            cache = os.path.join(here, ".afcache"); os.makedirs(cache)
            with gzip.open(os.path.join(cache, "day-2026-11-28.json.gz"), "wt") as fh:
                json.dump({"final": True, "rows": [_row(999, "Spain", 7, "Manacor", "Porreres", (2, 1), (1, 0))]}, fh)
            json.dump({"graded": [{"league": "af.813", "date": "2026-11-28", "home": "Mintack", "away": "Tonnerre",
                                   "result": [1, 0], "kickoff": "2026-11-28T15:00:00Z"}]},
                      open(os.path.join(here, "record-graded.json"), "w"))
            os.makedirs(os.path.join(here, "periods"))
            json.dump({self.KEY: {"graded": [1, 0], "af": [2, 1], "fid": 7, "afHome": "Manacor",
                                  "afAway": "Porreres", "sim": [0.57, 0.5]}},
                      open(os.path.join(here, "periods", "disagree.json"), "w"))
            want, found, _ = periods.build(here, today=date(2026, 11, 30), cache_dir=cache)
            self.assertEqual((want, found), (1, 0))
            self.assertEqual(json.load(open(os.path.join(here, "periods", "disagree.json"))), {})
            self.assertIn(self.KEY, json.load(open(os.path.join(here, "periods", "missed.json"))))

    def test_new_disagreement_carries_the_version(self):
        with tempfile.TemporaryDirectory() as here:
            cache = os.path.join(here, ".afcache"); os.makedirs(cache)
            with gzip.open(os.path.join(cache, "day-2026-11-28.json.gz"), "wt") as fh:
                json.dump({"final": True, "rows": [_row(813, "Cameroon", 7, "Mintack", "Tonnerre", (2, 1), (1, 0))]}, fh)
            json.dump({"graded": [{"league": "af.813", "date": "2026-11-28", "home": "Mintack", "away": "Tonnerre",
                                   "result": [1, 0], "kickoff": "2026-11-28T15:00:00Z"}]},
                      open(os.path.join(here, "record-graded.json"), "w"))
            periods.build(here, today=date(2026, 11, 30), cache_dir=cache)
            dis = json.load(open(os.path.join(here, "periods", "disagree.json")))
            self.assertEqual(dis[self.KEY]["v"], periods.MATCH_V)
            # kept on the next run: no second look
            self.assertEqual(periods.build(here, today=date(2026, 11, 30), cache_dir=cache)[0], 0)


if __name__ == "__main__":
    unittest.main()
