"""15 Dec 2026: a withdrawn Card group's football leg kept its real kick-off
(API-Football's time, `whenSrc`) while the results ledger holds the game
under openfootball's untimed row (start T00:00:00Z, `timed` False), so
`shown_results` matched on the exact start never found it: FC Porto v Estrela
(13 Dec, 20:30, won 3-2) and VfB Stuttgart v Union Berlin (12 Dec, won 2-1)
read "pending" for good. An untimed row of the same pick on the leg's date is
read when no row starts at the leg's time. claude/withdrawn-untimed-legs-2026-12-15.md"""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import card_review_post as C


def row(pick, start, result, timed, date=None):
    return {"pick": pick, "start": start, "result": result, "timed": timed, "date": date or start[:10]}


class ShownResultsUntimed(unittest.TestCase):
    def test_untimed_row_on_the_legs_date(self):
        rows = [row("FC Porto", "2026-12-13T00:00:00Z", "won", False)]
        self.assertEqual(C.shown_results("2026-12-13", [("FC Porto", "2026-12-13T20:30:00Z")], rows), [("FC Porto", "won")])

    def test_exact_start_still_first(self):
        rows = [row("FC Porto", "2026-12-13T00:00:00Z", "lost", False),
                row("FC Porto", "2026-12-13T20:30:00Z", "won", True)]
        self.assertEqual(C.shown_results("2026-12-13", [("FC Porto", "2026-12-13T20:30Z")], rows), [("FC Porto", "won")])

    def test_timed_row_at_another_time_not_read(self):
        # a timed row at another start is another game (a rematch, a moved fixture): never read
        rows = [row("Boston Celtics", "2026-12-13T23:00:00Z", "won", True)]
        self.assertEqual(C.shown_results("2026-12-13", [("Boston Celtics", "2026-12-13T20:00Z")], rows), [("Boston Celtics", None)])

    def test_untimed_row_on_another_date_not_read(self):
        rows = [row("FC Porto", "2026-12-20T00:00:00Z", "won", False)]
        self.assertEqual(C.shown_results("2026-12-13", [("FC Porto", "2026-12-13T20:30:00Z")], rows), [("FC Porto", None)])

    def test_duplicate_row_not_read(self):
        rows = [row("FC Porto", "2026-12-13T00:00:00Z", "duplicate", False)]
        self.assertEqual(C.shown_results("2026-12-13", [("FC Porto", "2026-12-13T20:30:00Z")], rows), [("FC Porto", None)])


if __name__ == "__main__":
    unittest.main()
