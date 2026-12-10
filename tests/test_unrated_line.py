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


if __name__ == "__main__":
    unittest.main()
