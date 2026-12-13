"""sources.season_date: openfootball's 2025-26 League One file dates rounds
24-46 in 2025 (Jan to May 2025, a year before they were played), 276 of 552
fixtures, 85 of them scored (13 Dec 2026)."""
import os, sys, unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import sources as S


class SeasonDate(unittest.TestCase):
    def test_a_spring_date_a_year_early_moves_into_the_season(self):
        self.assertEqual(S.season_date("2025-01-01", "2025-26"), "2026-01-01")
        self.assertEqual(S.season_date("2025-05-02", "2025-26"), "2026-05-02")

    def test_dates_inside_the_season_are_kept(self):
        for d in ("2025-08-01", "2025-12-29", "2026-02-14", "2026-06-30", "2025-07-01"):
            self.assertEqual(S.season_date(d, "2025-26"), d)

    def test_calendar_year_seasons_and_blanks_untouched(self):
        self.assertEqual(S.season_date("2025-01-10", "2025"), "2025-01-10")
        self.assertEqual(S.season_date("", "2025-26"), "")
        self.assertEqual(S.season_date(None, "2025-26"), None)

    def test_a_date_that_lands_nowhere_in_the_season_is_kept(self):
        # a year early is the only repair: two years out stays as written
        self.assertEqual(S.season_date("2024-03-01", "2025-26"), "2024-03-01")
        # a pre-season date in June of the start year would land after the season
        self.assertEqual(S.season_date("2025-06-28", "2025-26"), "2025-06-28")

    def test_a_leap_day_a_year_early_is_kept(self):
        self.assertEqual(S.season_date("2023-02-29", "2023-24"), "2023-02-29")


if __name__ == "__main__":
    unittest.main()
