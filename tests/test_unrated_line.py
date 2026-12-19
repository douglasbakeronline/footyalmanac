"""10 Dec 2026: the build log names the sides a fixture was dropped for (no
rating on file), so a spelling miss cannot hide behind a count (rule 6)."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import build as B


class UnratedLine(unittest.TestCase):
    def test_by_competition_most_first(self):
        line = B.unrated_line([("it.cup", "Inter U23"), ("af.9", "Club X"), ("af.9", "Club Y"), ("af.9", "Club X")])
        self.assertEqual(line, "  unrated sides: af.9 3: Club X, Club Y; it.cup 1: Inter U23")

    def test_long_lists_are_cut(self):
        named = [("af.1", f"C{i}") for i in range(9)] + [(f"x.{i}", "Z") for i in range(3)]
        line = B.unrated_line(named, keep=2)
        self.assertIn("af.1 9: C0, C1, C2, C3, C4, C5 (+3)", line)
        self.assertTrue(line.endswith("; and 2 more competition(s)"))


class UnratedWhy(unittest.TestCase):
    """13 Dec 2026: the reason beside each unrated side outside the
    API-Football wider leagues."""
    def test_reasons(self):
        self.assertEqual(B.unrated_why(None, "NEC Nijmegen", None, "NEC Nijmegen"), "no division")
        self.assertEqual(B.unrated_why("nl.1", "NEC", "NEC Nijmegen", "NEC Nijmegen"), "nl.1: no prior as NEC, 0 played")
        self.assertEqual(B.unrated_why("ch.1", "FC Lugano", None, "FC Lugano"), "ch.1: no prior as its own name, not in its table")

    def test_line_skips_wider_leagues_and_repeats(self):
        named = [("af.298", "Ayutthaya", "no division"), ("nl.cup", "NEC Nijmegen", "no division"),
                 ("nl.cup", "NEC Nijmegen", "no division"), ("eu.ec", "FC Lugano", "ch.1: no prior as its own name, 0 played"),
                 ("en.w.cup", "Burnley", None)]
        self.assertEqual(B.unrated_why_line(named),
                         "  unrated why: NEC Nijmegen [nl.cup] (no division); FC Lugano [eu.ec] (ch.1: no prior as its own name, 0 played)")
        self.assertIsNone(B.unrated_why_line([("af.1", "X", "no division"), ("it.cup", "Y")]))

    def test_api_football_cups_are_explained(self):
        """19 Dec 2026: "afc." cups are not wider leagues; their sides were
        skipped by a startswith("af") test (afc.384, afc.677 on 19 Dec)."""
        named = [("afc.384", "Ashdod", "no division"), ("af.845", "Colley Stars", "no division")]
        self.assertEqual(B.unrated_why_line(named), "  unrated why: Ashdod [afc.384] (no division)")

    def test_one_reason_for_a_whole_round_reads_once(self):
        named = [("afc.384", f"C{i}", "no division") for i in range(5)] + [("nl.cup", "NEC Nijmegen", "no division")]
        self.assertEqual(B.unrated_why_line(named),
                         "  unrated why: 5 sides [afc.384] (no division): C0, C1, C2 (+2); NEC Nijmegen [nl.cup] (no division)")
        three = [("afc.384", f"C{i}", "no division") for i in range(3)]
        self.assertEqual(B.unrated_why_line(three).count("[afc.384]"), 3)

    def test_old_pairs_still_read(self):
        line = B.unrated_line([("it.cup", "Inter U23", "no division"), ("af.9", "Club X")])
        self.assertEqual(line, "  unrated sides: af.9 1: Club X; it.cup 1: Inter U23")


if __name__ == "__main__":
    unittest.main()
