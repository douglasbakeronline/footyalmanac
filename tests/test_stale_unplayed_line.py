"""build.stale_unplayed_line: newest first, old leftovers counted apart (26 Nov 2026)."""
import os, sys, unittest
from datetime import date
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import build


class StaleLine(unittest.TestCase):
    def test_newest_first_and_old_counted(self):
        rows = [("af.118", "2024-05-03", "Arsenal II", "Dinamo Brest II"),
                ("es.1", "2026-10-10", "Rayo", "Athletic"),
                ("ukr.1", "2026-11-20", "Shakhtar Donetsk", "Livyi Bereh")]
        s = build.stale_unplayed_line(rows, date(2026, 11, 26))
        self.assertTrue(s.startswith("::warning::3 unplayed"))
        self.assertLess(s.index("Shakhtar"), s.index("Rayo"))
        self.assertNotIn("Arsenal II", s)
        self.assertIn("1 more dated over 180 days back", s)

    def test_more_than_shown(self):
        rows = [("x", f"2026-11-{d:02d}", f"H{d}", "A") for d in range(1, 16)]
        s = build.stale_unplayed_line(rows, date(2026, 11, 26))
        self.assertIn("H15 v A", s)
        self.assertNotIn("H3 v A", s)
        self.assertIn("and 3 more", s)
        self.assertNotIn("days back", s)

    def test_core_leagues_first(self):
        # 4 Dec 2026: the one core game sat eighth behind wider-league rows
        rows = [("af.887", "2026-12-03", "Masar", "Mega Sport"),
                ("af.568", "2026-12-03", "Broki", "Inter Moengotapoe"),
                ("ukr.1", "2026-11-20", "Shakhtar Donetsk", "Livyi Bereh"),
                ("af.411", "2026-12-02", "PWD Bamenda", "Stade Renard")]
        s = build.stale_unplayed_line(rows, date(2026, 12, 4))
        self.assertIn("(1 outside the wider af.* leagues, named first)", s)
        self.assertLess(s.index("Shakhtar"), s.index("Masar"))
        self.assertLess(s.index("Masar"), s.index("PWD Bamenda"))

    def test_only_old(self):
        s = build.stale_unplayed_line([("x", "2024-01-01", "H", "A")], date(2026, 11, 26))
        self.assertIn("none recent", s)


def _fx(day, st, home, away):
    return {"fixture": {"date": f"{day}T11:00:00+00:00", "status": {"short": st}},
            "teams": {"home": {"name": home}, "away": {"name": away}}}


class StalePostponed(unittest.TestCase):
    # 16 Dec 2026: Zlín v Plzeň (cze.1, 14 Dec) was postponed and had been
    # read every build as a possible missing result.
    rows = [("cze.1", "2026-12-14", "FC Fastav Zlín", "Viktoria Plzeň"),
            ("sco.1", "2026-12-13", "Celtic", "Hibernian"),
            ("nl.1", "2026-12-06", "ADO Den Haag", "SBV Excelsior")]

    def test_marks_postponed_pair_only(self):
        fx = [_fx("2026-12-14", "PST", "FK Zlin", "Plzen"),
              _fx("2026-12-13", "NS", "Celtic", "Hibernian"),
              _fx("2026-12-06", "PST", "Ajax", "SBV Excelsior")]
        dead = build.stale_postponed(self.rows, fx)
        self.assertEqual(dead, {self.rows[0]: "PST"})
        s = build.stale_unplayed_line(self.rows, date(2026, 12, 15), dead)
        self.assertIn("Viktoria Plzeň (PST at API-Football)", s)
        self.assertIn("1 listed postponed or off by API-Football", s)
        self.assertNotIn("Hibernian (", s)

    def test_played_listing_wins(self):
        fx = [_fx("2026-12-14", "PST", "FK Zlin", "Plzen"),
              _fx("2026-12-12", "FT", "FK Zlin", "Plzen")]
        self.assertEqual(build.stale_postponed(self.rows[:1], fx), {})

    def test_outside_near_days(self):
        fx = [_fx("2026-12-01", "PST", "FK Zlin", "Plzen")]
        self.assertEqual(build.stale_postponed(self.rows[:1], fx), {})

    def test_no_dead_keeps_old_wording(self):
        s = build.stale_unplayed_line(self.rows, date(2026, 12, 15), {})
        self.assertNotIn("listed postponed", s)
        self.assertIn("the source may hold a postponed date: cze.1", s)


def _row(d, h, a, hg=None, ag=None):
    return {"date": d, "home": h, "away": a, "hg": hg, "ag": ag}


class StaleRoundScored(unittest.TestCase):
    """19 Dec 2026: Celtic v Hibernian (13 Dec) and Saint Johnstone v Rangers
    (12 Dec) were named on every build with no API-Football status, while the
    rest of their round was scored: postponed, not a missing result."""
    fixtures = {"sco.1": [_row("2026-12-12", "Dundee United", "St Mirren", 0, 2),
                          _row("2026-12-12", "Falkirk", "Aberdeen", 0, 0),
                          _row("2026-12-12", "Saint Johnstone", "Rangers"),
                          _row("2026-12-13", "Heart of Midlothian", "Motherwell", 3, 0),
                          _row("2026-12-13", "Celtic", "Hibernian")],
                "rou.1": [_row("2026-12-18", "Farul Constanta", "FC Arges"),
                          _row("2026-12-18", "CFR Cluj", "Corvinul"),
                          _row("2026-12-14", "Rapid", "Dinamo", 1, 1)]}
    rows = [("sco.1", "2026-12-13", "Celtic", "Hibernian"),
            ("sco.1", "2026-12-12", "Saint Johnstone", "Rangers"),
            ("rou.1", "2026-12-18", "Farul Constanta", "FC Arges")]

    def test_round_scored_marks_only_scored_rounds(self):
        got = build.stale_round_scored(self.rows, self.fixtures)
        self.assertEqual(set(got), set(self.rows[:2]))
        self.assertEqual(got[self.rows[0]], 3)   # 12 and 13 Dec scored around it

    def test_one_scored_game_is_not_enough(self):
        fx = {"sco.1": [_row("2026-12-13", "Hearts", "Motherwell", 3, 0),
                        _row("2026-12-13", "Celtic", "Hibernian")]}
        self.assertEqual(build.stale_round_scored(self.rows[:1], fx), {})

    def test_line_names_the_mark_and_counts(self):
        got = build.stale_round_scored(self.rows, self.fixtures)
        s = build.stale_unplayed_line(self.rows, date(2026, 12, 19), {}, got)
        self.assertIn("Celtic v Hibernian (round scored without it: likely postponed)", s)
        self.assertIn("2 with their round scored around them", s)
        self.assertIn("Farul Constanta v FC Arges;", s + ";")
        self.assertNotIn("FC Arges (round", s)

    def test_dead_mark_wins_over_round_mark(self):
        dead = {self.rows[0]: "PST"}
        s = build.stale_unplayed_line(self.rows[:1], date(2026, 12, 19), dead, {self.rows[0]: 3})
        self.assertIn("Celtic v Hibernian (PST at API-Football)", s)
        self.assertNotIn("round scored", s)


if __name__ == "__main__":
    unittest.main()
