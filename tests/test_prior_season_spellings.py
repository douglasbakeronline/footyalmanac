"""openfootball renamed five core-league clubs between seasons (11 Dec 2026):
the 2026-27 name must reach the club's 2024-25 and 2025-26 rows, or the club is
rated from this season alone (claude/prior-season-spellings-2026-12-11.md)."""
import os, sys, unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import sources as S

# the prior pools as openfootball's 2025-26 files spell them
GR_PRIOR = {"AE Kifisias", "AE Lárissa", "AEK Athen", "Aris Saloniki", "Asteras Tripolis",
            "Atromitos", "Levadiakos", "OFI Heraklion", "Olympiakos Piraeus",
            "PAOK Saloniki", "Panathinaikos", "Panetolikos", "Panserraikos", "Volos NFC"}
BE_PRIOR = {"Cercle Brugge", "Club Brugge KV", "FCV Dender EH", "KAA Gent", "KRC Genk",
            "KV Mechelen", "KVC Westerlo", "Oud-Heverlee Leuven", "RAAL La Louviére",
            "RSC Anderlecht", "Royal Antwerp", "SV Zulte Waregem", "Sint-Truidense VV",
            "Sporting Charleroi", "Standard Liège", "Union Saint-Gilloise"}


class PriorSeasonSpellings(unittest.TestCase):
    def test_greek_2026_27_names_reach_their_prior(self):
        self.assertEqual(S.match_team("AEK", GR_PRIOR), "AEK Athen")
        self.assertEqual(S.match_team("Aris Thessaloniki", GR_PRIOR), "Aris Saloniki")
        self.assertEqual(S.match_team("OFI", GR_PRIOR), "OFI Heraklion")

    def test_espn_greek_names_too(self):
        self.assertEqual(S.match_team("AEK Athens", GR_PRIOR), "AEK Athen")
        self.assertEqual(S.match_team("OFI Crete", GR_PRIOR), "OFI Heraklion")
        # ESPN's bare "Aris" reaches openfootball's current name (the topup's
        # path); against the prior it is ambiguous with "AE Lárissa", refused
        self.assertEqual(S.match_team("Aris", {"Aris Thessaloniki", "PAOK"}), "Aris Thessaloniki")
        self.assertIsNone(S.match_team("Aris", GR_PRIOR))

    def test_belgian_2026_27_and_espn_names_reach_their_prior(self):
        self.assertEqual(S.match_team("STVV", BE_PRIOR), "Sint-Truidense VV")
        self.assertEqual(S.match_team("Sint-Truidense", BE_PRIOR), "Sint-Truidense VV")
        self.assertEqual(S.match_team("OH Leuven", BE_PRIOR), "Oud-Heverlee Leuven")

    def test_namesakes_stay_apart(self):
        pool = GR_PRIOR | {"AEK Larnaca", "Aris Limassol"}
        self.assertEqual(S.match_team("AEK Larnaca", pool), "AEK Larnaca")
        self.assertEqual(S.match_team("Aris Limassol", pool), "Aris Limassol")
        self.assertIsNone(S.match_team("AEK Larnaca", GR_PRIOR))
        self.assertIsNone(S.match_team("Aris Limassol", GR_PRIOR))

    def test_the_others_unchanged(self):
        self.assertEqual(S.match_team("PAOK", GR_PRIOR), "PAOK Saloniki")
        self.assertEqual(S.match_team("KAA Gent", BE_PRIOR), "KAA Gent")


if __name__ == "__main__":
    unittest.main()
