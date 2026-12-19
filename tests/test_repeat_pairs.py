import unittest
import build


class RepeatPairs(unittest.TestCase):
    def test_flags_same_pair_on_two_dates(self):
        fx = {"af.813": [{"date": "2026-12-19", "home": "Kumba", "away": "FAP"},
                         {"date": "2026-12-20", "home": "Kumba", "away": "FAP"},
                         {"date": "2026-12-20", "home": "FAP", "away": "Kumba"}]}
        self.assertEqual(build.repeat_pairs(fx), [("af.813", "Kumba", "FAP", ["2026-12-19", "2026-12-20"])])

    def test_far_apart_and_single_ignored(self):
        fx = {"x": [{"date": "2026-12-01", "home": "A", "away": "B"},
                    {"date": "2026-12-20", "home": "A", "away": "B"},
                    {"date": "2026-12-20", "home": "C", "away": "D"}]}
        self.assertEqual(build.repeat_pairs(fx), [])


if __name__ == "__main__":
    unittest.main()
