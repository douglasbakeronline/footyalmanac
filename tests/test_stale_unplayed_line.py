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


if __name__ == "__main__":
    unittest.main()
