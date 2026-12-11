"""11 Dec 2026: a cup side whose division has no prior season on file is found
in its division's current-season table (build.current_league_of), so women's
cup ties are rated from the same table as the clubs' league games."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import build as B
import engine as E


def table(*names, played=8):
    return {n: {"P": played} for n in names}


class CurrentLeagueOf(unittest.TestCase):
    def setUp(self):
        self.tables = {"en.w1": table("Arsenal", "Chelsea"), "es.w1": table("Barcelona"),
                       "en.1": table("Arsenal"), "en.w.cup": table("Arsenal")}

    def ok(self, comp):
        return lambda c: E.eligible_league(c, comp)

    def test_womens_league_cup_finds_the_wsl(self):
        self.assertEqual(B.current_league_of("Arsenal", self.tables, self.ok("en.w.cup")), "en.w1")

    def test_womens_champions_league_reads_any_european_womens_league(self):
        self.assertEqual(B.current_league_of("Barcelona", self.tables, self.ok("uwcl")), "es.w1")

    def test_never_the_mens_league_or_a_cup(self):
        tables = {"en.1": table("Arsenal"), "en.w.cup": table("Arsenal")}
        self.assertIsNone(B.current_league_of("Arsenal", tables, self.ok("en.w.cup")))

    def test_exact_name_only(self):
        self.assertIsNone(B.current_league_of("Arsenal Women", self.tables, self.ok("en.w.cup")))

    def test_no_game_played_is_not_a_table(self):
        tables = {"en.w1": table("Arsenal", played=0)}
        self.assertIsNone(B.current_league_of("Arsenal", tables, self.ok("en.w.cup")))

    def test_other_country_refused_in_a_domestic_cup(self):
        self.assertIsNone(B.current_league_of("Barcelona", self.tables, self.ok("en.w.cup")))


if __name__ == "__main__":
    unittest.main()
