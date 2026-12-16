"""API-Football's women's " W" suffix read by the one-fixture fallback
(16 Dec 2026: Brighton & Hove Albion v Chelsea noFixture beside
"Brighton W v Chelsea W")."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import groupings as G


class WomenSuffix(unittest.TestCase):
    def test_brighton_and_tottenham(self):
        self.assertTrue(G.af_same("Brighton W", "Brighton & Hove Albion"))
        self.assertTrue(G.af_same("Tottenham W", "Tottenham Hotspur"))

    def test_already_read_unchanged(self):
        self.assertTrue(G.af_same("Chelsea W", "Chelsea"))
        self.assertTrue(G.af_same("Brighton", "Brighton & Hove Albion"))

    def test_other_club_still_refused(self):
        self.assertFalse(G.af_same("Brighton W", "Chelsea"))
        self.assertFalse(G.af_same("Tottenham W", "Arsenal"))

    def test_only_trailing_token(self):
        self.assertIsNone(G._women_base("Wolves"))
        self.assertIsNone(G._women_base("W"))
        self.assertIsNone(G._women_base("Brighton Women"))
        self.assertEqual(G._women_base("Brighton W"), "Brighton")


if __name__ == "__main__":
    unittest.main()
