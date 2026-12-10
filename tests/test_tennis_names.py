"""Tennis name matching: the same words in another order (7 Oct 2026)."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import build_tennis as B


class WordOrder(unittest.TestCase):
    def test_family_name_first(self):
        idx = B.build_index({"Juncheng Shang": {}, "Yunchaokete Bu": {}})
        self.assertEqual(B.match_player("Shang Juncheng", *idx), "Juncheng Shang")
        self.assertEqual(B.match_player("Bu Yunchaokete", *idx), "Yunchaokete Bu")

    def test_two_players_same_words_refused(self):
        idx = B.build_index({"Xinyu Wang": {}, "Wang Xinyu": {}})
        self.assertIsNone(B.match_player("Xinyu Wang Jr", *idx))
        # exact spelling still wins
        self.assertEqual(B.match_player("Wang Xinyu", *idx), "Wang Xinyu")

    def test_rank_layer_off(self):
        self.assertFalse(B.ATP_RANK_LAYER)
        self.assertEqual(B.LIST_MIN["ATP"], 0.80)

    def test_tennis_back_on_the_list(self):
        # 28 Oct 2026: both tours on at 75%; below it, 62%+ is reserve
        self.assertTrue(B.list_eligible(0.95, "WTA", "Round 1", 50, 50))
        self.assertTrue(B.list_eligible(0.95, "ATP", "Round 1", 50, 50, ranked=True))
        self.assertFalse(B.list_eligible(0.74, "WTA", "Round 1", 50, 50))
        self.assertFalse(B.list_reserve(0.95, "WTA", "Round 1", 50, 50))
        self.assertTrue(B.list_reserve(0.63, "ATP", "Round 1", 50, 50))
        self.assertFalse(B.list_reserve(0.95, "ATP", "Qualifying", 50, 50))


class SpellingsTheArchiveKeeps(unittest.TestCase):
    """10 Dec 2026: players ESPN spells another way went unrated for months
    (build_tennis.py --unrated-report): their matches never reached the board."""

    def setUp(self):
        self.idx = B.build_index({n: {} for n in (
            "Christopher Oconnell", "Benjamin O'Connell", "Xin Yu Wang", "Xin Tong Wang", "Xinyi Wang",
            "Daniel Merida Aguilar", "Diego Dedura Palomero", "Mariano Dedura Palomero",
            "Irene Burillo Escorihuela", "Africa Burillo Berezak", "Maria Aran Teixido Garcia",
            "Ares Teixido Garcia", "Alba Garcia", "Iva Primorac", "Maria Fernanda Herazo Gonzalez", "Mell Elizabeth Reasco Gonzalez")})

    def test_found(self):
        for espn, archive in (("Christopher O'Connell", "Christopher Oconnell"), ("Benjamin O'Connell", "Benjamin O'Connell"),
                              ("Wang Xinyu", "Xin Yu Wang"), ("Daniel Merida", "Daniel Merida Aguilar"),
                              ("Diego Dedura", "Diego Dedura Palomero"), ("Irene Burillo", "Irene Burillo Escorihuela"),
                              ("Aran Teixido Garcia", "Maria Aran Teixido Garcia"), ("Iva Primorac Pavicic", "Iva Primorac"),
                              ("Maria Herazo Gonzalez", "Maria Fernanda Herazo Gonzalez"),
                              ("Mell Reasco Gonzalez", "Mell Elizabeth Reasco Gonzalez")):
            self.assertEqual(B.match_player(espn, *self.idx), archive, espn)

    def test_never_a_guess(self):
        for espn in ("Teixido Garcia", "Caroline Werner", "Wang Xin", "Maria Gonzalez",
                     "Burillo Escorihuela Garcia"):
            self.assertIsNone(B.match_player(espn, *self.idx), espn)


if __name__ == "__main__":
    unittest.main()
