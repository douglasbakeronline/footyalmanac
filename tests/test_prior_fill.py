"""sources.prior_fill: a finished season openfootball stopped scoring part
way, filled from football-data.co.uk's results under openfootball's own
spelling, all or nothing (12 Dec 2026)."""
import os, sys, unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import sources as S

TODAY = "2026-12-12"


def of(d, h, a, hg=None, ag=None):
    return (d, h, a, hg, ag)


def fd(d, h, a, hg, ag):
    return {"code": "sco.1", "date": d, "home": h, "away": a, "hg": hg, "ag": ag}


OF = [
    of("2025-08-02", "Celtic FC", "St. Mirren FC", 1, 0),
    of("2025-08-02", "Heart of Midlothian", "Aberdeen FC", 2, 1),
    of("2025-08-09", "Aberdeen FC", "Celtic FC", 0, 2),
    of("2025-08-09", "St. Mirren FC", "Heart of Midlothian", 1, 1),
    of("2025-11-08", "Celtic FC", "Heart of Midlothian"),          # unscored
    of("2025-11-08", "Aberdeen FC", "St. Mirren FC"),               # unscored
]
FD = [
    fd("2025-08-02", "Celtic", "St Mirren", 1, 0),
    fd("2025-08-02", "Hearts", "Aberdeen", 2, 1),
    fd("2025-08-09", "Aberdeen", "Celtic", 0, 2),
    fd("2025-08-09", "St Mirren", "Hearts", 1, 1),
    fd("2025-11-08", "Celtic", "Hearts", 3, 1),
    fd("2025-11-09", "Aberdeen", "St Mirren", 0, 0),                # a day late
    fd("2026-05-16", "Hearts", "Celtic", 2, 2),                     # after the split
]


class PriorFill(unittest.TestCase):
    def run_fill(self, of_rows=OF, fd_rows=FD, check_min=4):
        return S.prior_fill("sco.1", of_rows, fd_rows, TODAY, check_min=check_min)

    def test_fills_unscored_and_appends_later_rounds(self):
        rows, info = self.run_fill()
        self.assertIsNone(info.get("refused"))
        self.assertEqual(info["checked"], 4)
        self.assertEqual(info["agree"], 4)
        self.assertEqual(info["filled"], 2)
        self.assertEqual(info["appended"], 1)
        self.assertIn(("2025-11-08", "Celtic FC", "Heart of Midlothian", 3, 1), rows)
        self.assertIn(("2025-11-09", "Aberdeen FC", "St. Mirren FC", 0, 0), rows)
        self.assertIn(("2026-05-16", "Heart of Midlothian", "Celtic FC", 2, 2), rows)
        self.assertEqual(len(rows), 7)
        # openfootball's spelling only: no football-data name reaches a row
        names = {r[1] for r in rows} | {r[2] for r in rows}
        self.assertEqual(names, {"Celtic FC", "St. Mirren FC", "Heart of Midlothian", "Aberdeen FC"})

    def test_refused_when_scores_disagree(self):
        bad = [dict(r) for r in FD]
        bad[0]["hg"], bad[1]["hg"] = 4, 5
        rows, info = self.run_fill(fd_rows=bad)
        self.assertIn("disagree", info["refused"])
        self.assertEqual(len(rows), 4)                     # openfootball's played rows only

    def test_refused_on_a_name_it_cannot_map(self):
        extra = FD + [fd("2026-05-20", "Kilmarnock", "Celtic", 1, 3)]
        rows, info = self.run_fill(fd_rows=extra)
        self.assertIn("Kilmarnock", info["refused"])
        self.assertEqual(len(rows), 4)

    def test_refused_on_too_few_to_check(self):
        rows, info = self.run_fill(check_min=20)
        self.assertIn("too few", info["refused"])
        self.assertEqual(len(rows), 4)

    def test_nothing_to_do_on_a_complete_file(self):
        done = [r for r in OF if r[3] is not None]
        rows, info = self.run_fill(of_rows=done, fd_rows=FD[:4])
        self.assertIsNone(info)
        self.assertEqual(rows, done)

    def test_a_result_off_by_days_is_not_counted_twice(self):
        # football-data dates a played game 3 days from openfootball's date
        moved = [dict(r) for r in FD]
        moved[2]["date"] = "2025-08-12"
        rows, info = self.run_fill(fd_rows=moved, check_min=3)
        self.assertIsNone(info.get("refused"))
        self.assertEqual(sum(1 for r in rows if r[1] == "Aberdeen FC" and r[2] == "Celtic FC"), 1)

    def test_a_scored_copy_on_another_date_is_kept_once_whatever_its_score(self):
        moved = [dict(r) for r in FD] + [fd("2025-08-13", "Aberdeen", "Celtic", 1, 2)]
        moved[2]["date"] = "2025-08-13"
        moved = moved[:2] + moved[3:]
        rows, info = self.run_fill(fd_rows=moved, check_min=3)
        self.assertIsNone(info.get("refused"))
        self.assertEqual([r for r in rows if r[1] == "Aberdeen FC" and r[2] == "Celtic FC"],
                         [("2025-08-09", "Aberdeen FC", "Celtic FC", 0, 2)])
        self.assertEqual(info["skipped"], 1)

    def test_fd_result_rows_parse_goals(self):
        text = ("Div,Date,Time,HomeTeam,AwayTeam,FTHG,FTAG,FTR\n"
                "SC0,02/08/2025,12:30,Celtic,St Mirren,1,0,H\n"
                "SC0,03/08/2025,15:00,Hearts,Aberdeen,,,\n")
        rows = S.fd_result_rows(text, "sco.1")
        self.assertEqual(rows, [{"code": "sco.1", "date": "2025-08-02", "home": "Celtic",
                                 "away": "St Mirren", "hg": 1, "ag": 0}])


if __name__ == "__main__":
    unittest.main()
