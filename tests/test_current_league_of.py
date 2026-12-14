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


class CurrentClubOf(unittest.TestCase):
    """14 Dec 2026: a cup side found in its division's table under another
    spelling, by the club matcher's conservative match."""

    def ok(self, comp):
        return lambda c: E.eligible_league(c, comp)

    def test_exact_name_first(self):
        tables = {"pt.1": table("CS Marítimo", "Maritimo")}
        self.assertEqual(B.current_club_of("Maritimo", tables, self.ok("pt.cup")), ("pt.1", "Maritimo"))

    def test_espn_spelling_finds_openfootball_name(self):
        tables = {"pt.1": table("CS Marítimo", "FC Porto")}
        self.assertEqual(B.current_club_of("Maritimo", tables, self.ok("pt.cup")), ("pt.1", "CS Marítimo"))

    def test_nec_nijmegen(self):
        tables = {"nl.1": table("NEC", "PSV"), "nl.2": table("Jong PSV")}
        self.assertEqual(B.current_club_of("NEC Nijmegen", tables, self.ok("nl.cup")), ("nl.1", "NEC"))

    def test_other_country_refused(self):
        tables = {"nl.1": table("NEC")}
        self.assertEqual(B.current_club_of("NEC Nijmegen", tables, self.ok("pt.cup")), (None, None))

    def test_ambiguous_refused(self):
        tables = {"pt.1": table("Sporting Clube de Braga", "Sporting Clube de Portugal")}
        self.assertEqual(B.current_club_of("Sporting", tables, self.ok("pt.cup")), (None, None))

    def test_no_game_played_skipped(self):
        tables = {"pt.1": table("CS Marítimo", played=0)}
        self.assertEqual(B.current_club_of("Maritimo", tables, self.ok("pt.cup")), (None, None))

    def test_wider_api_football_league_stays_exact(self):
        code = next(iter(sorted(B.S.AF_EXTRA)))
        country = E.LEAGUES[code]["country"]
        cup = next((c for c, m in E.LEAGUES.items() if m.get("cup") and m["country"] == country), None)
        if not cup:
            self.skipTest("no cup for that country")
        tables = {code: table("Sporting Clube Exemplo")}
        self.assertEqual(B.current_club_of("Sporting Exemplo", tables, self.ok(cup)), (None, None))

    def test_line_names_each_join(self):
        line = B.cur_matched_line({("Maritimo", "CS Marítimo", "pt.1"): "pt.cup"})
        self.assertIn("Maritimo as CS Marítimo [pt.1, pt.cup]", line)


if __name__ == "__main__":
    unittest.main()
