"""Audit of 3 Dec 2026 (claude/results-review-board.md): a game ESPN marks
completed but not played (postponed, abandoned, suspended, forfeit, cancelled)
must never be final, so it is never graded or fed to the Elo; a tied or
unplayed pick is void; tennis walkovers are void and retirements graded."""
import os, sys, unittest
from datetime import date
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import sports as SP
import score_tennis as ST

FEED = {"skip": [], "path": "football/x", "label": "X", "pool": "x"}


def ev(name):
    return {"id": "1", "date": "2026-12-01T20:00Z", "competitions": [{
        "date": "2026-12-01T20:00Z",
        "status": {"type": {"completed": True, "state": "post", "name": name}},
        "competitors": [
            {"homeAway": "home", "score": "3", "team": {"id": "1", "displayName": "H"}},
            {"homeAway": "away", "score": "0", "team": {"id": "2", "displayName": "A"}}]}]}


class Unplayed(unittest.TestCase):
    def test_not_played_statuses_are_never_final(self):
        for s in SP.NOT_PLAYED:
            self.assertFalse(SP._game(ev(s), FEED)["final"], s)
        self.assertTrue(SP._game(ev("STATUS_FINAL"), FEED)["final"])

    def test_not_played_needs_a_walked_history(self):
        r = {"id": "9", "when": "2026-11-01T20:00Z", "feed": "f"}
        today = date(2026, 12, 3)
        self.assertTrue(SP.not_played(r, {}, {"f": date(2026, 12, 1)}, today))
        self.assertFalse(SP.not_played(r, {}, {"f": date(2026, 11, 2)}, today))
        self.assertFalse(SP.not_played(r, {"9": {"final": True}}, {"f": date(2026, 12, 1)}, today))

    def test_tennis_walkover_by_note_void_retirement_graded(self):
        self.assertEqual(ST.outcome({}, {"note": "A bt B (WO)  walkover"})[0], "void")
        self.assertEqual(ST.outcome({}, {"note": "A bt B 6-4 3-0 ret", "winner": "A", "pool": {}})[0], "graded")
        self.assertEqual(ST.outcome({}, {"note": "A bt B 6-4 3-0 ret", "winner": None, "pool": {}})[0], None)


if __name__ == "__main__":
    unittest.main()
