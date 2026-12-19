"""Pinnacle's miss reads, 19 Dec 2026: a competition named in two or more
distinctive words is read only against leagues sharing two of them ("Top 14"
had read Japan Top League), and a sport whose games the feed does not list
yet takes its id from a league named exactly as its own competition (the
NBA overnight). Log only. No network."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import groupings as G
from test_pinnwire_sport_scope import leg, ev, run


class CompetitionWords(unittest.TestCase):
    def test_top_14_is_not_japan_top_league(self):
        evs = [ev("Toyota Shuttles", "Skyactivs Hiroshima", 10, "Japan Top League", starts="2026-12-19T12:00:00Z")]
        self.assertEqual(G._pw_in_comp("Top 14", evs, None), ([], 0))

    def test_top_14_found_under_its_country(self):
        evs = [ev("Stade Rochelais", "Castres", 10, "France - Top 14"),
               ev("Toyota Shuttles", "Skyactivs Hiroshima", 10, "Japan Top League")]
        hits, n = G._pw_in_comp("Top 14", evs, None)
        self.assertEqual((n, hits), (1, ["Stade Rochelais v Castres [France - Top 14]"]))

    def test_one_word_competition_needs_one(self):
        evs = [ev("Newcastle Red Bulls", "Bath", 10, "Gallagher Premiership")]
        self.assertEqual(G._pw_in_comp("Premiership", evs, None)[1], 1)


class SportIdFromLeague(unittest.TestCase):
    def test_nba_id_read_from_its_league_when_no_game_is_listed(self):
        feed = [ev("Philadelphia 76ers", "Dallas Mavericks", 3, "NBA"),
                ev("Pau Lacq Orthez", "Elan Chalon", 3, "France - LNB Pro A", starts="2026-12-20T17:00:00Z"),
                ev("Japan A", "Japan B", 10, "Japan Top League")]
        L = [leg("nba", "NBA", "Miami Heat", "Sacramento Kings", odds=1.3),
             leg("rugby", "Top 14", "Bordeaux Begles", "Pau", when="2026-12-20T16:00:00Z")]
        self.assertEqual(G._pw_sport_ids(L, feed), {"nba": "3"})
        m = next(x for x in run(L, feed)["noGame"] if x["event"] == "Bordeaux Begles v Pau")
        self.assertEqual(m["near"], [])

    def test_shared_competition_name_reads_nothing(self):
        # "Premiership" is football's and rugby's: its league tells neither
        feed = [ev("Coleraine", "Bangor", 1, "Premiership")]
        L = [leg("football", "Premiership", "Kilmarnock", "Dundee United", odds=2.0),
             leg("rugby", "Premiership", "Newcastle Falcons", "Bath Rugby")]
        self.assertEqual(G._pw_sport_ids(L, feed), {})

    def test_a_game_read_beats_the_league(self):
        feed = [ev("Indiana Pacers", "Portland Trail Blazers", 3, "NBA"),
                ev("X", "Y", 9, "NBA"), ev("Z", "W", 9, "NBA")]
        L = [leg("nba", "NBA", "Indiana Pacers", "Portland Trail Blazers", odds=1.4)]
        self.assertEqual(G._pw_sport_ids(L, feed), {"nba": "3"})


if __name__ == "__main__":
    unittest.main()
