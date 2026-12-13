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

    def test_refusal_names_the_disagreeing_pairs(self):
        bad = [dict(r) for r in FD]
        bad[0]["hg"] = 4                                  # 4-0 v openfootball 1-0
        bad[1]["hg"], bad[1]["ag"] = 1, 2                 # 2-1 reversed
        _, info = self.run_fill(fd_rows=bad)
        self.assertEqual(info["swapped"], 1)
        line = S.prior_fill_line("sco.1", "2025-26", info)
        self.assertIn("refused: 2 of 4 scores disagree", line)
        self.assertIn("1 of them the score reversed", line)
        self.assertIn("2025-08-02 Celtic FC v St. Mirren FC 1-0, football-data 2025-08-02 4-0", line)

    def test_refusal_keeps_at_most_four_named(self):
        bad = [dict(r, hg=r["hg"] + 7) for r in FD]
        _, info = self.run_fill(fd_rows=bad)
        self.assertEqual(len(info["differ"]), S.PRIOR_FILL_DIFFER_KEEP)

    def test_clean_fill_line_names_nothing(self):
        _, info = self.run_fill()
        self.assertNotIn("e.g.", S.prior_fill_line("sco.1", "2025-26", info))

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


    def test_fd_result_rows_keep_one_season_of_an_extra_league_file(self):
        text = ("Country,League,Season,Date,Time,Home,Away,HG,AG,Res\n"
                "Austria,Bundesliga,2024/2025,02/08/2024,19:30,Salzburg,LASK,2,0,H\n"
                "Austria,Bundesliga,2025/2026,01/08/2025,19:30,LASK,Sturm Graz,0,2,A\n"
                "Austria,Erste Liga,2025/2026,01/08/2025,18:00,Admira,Kapfenberg,1,1,D\n")
        rows = S.fd_result_rows(text, "at.1", season="2025-26", league="Bundesliga")
        self.assertEqual(rows, [{"code": "at.1", "date": "2025-08-01", "home": "LASK",
                                 "away": "Sturm Graz", "hg": 0, "ag": 2}])


class AustriaTrial(unittest.TestCase):
    """at.1 reads football-data's new/AUT.csv and, on trial, logs "would
    fill" while keeping openfootball's rows (13 Dec 2026)."""

    OF_AT = [
        ("2025-08-01", "LASK", "Sturm Graz", 0, 2),
        ("2025-08-02", "Rapid Wien", "Austria Wien", 1, 1),
        ("2025-08-09", "Sturm Graz", "Rapid Wien", 2, 1),
        ("2025-08-09", "Austria Wien", "LASK", 0, 1),
        ("2025-11-08", "Rapid Wien", "LASK", None, None),
    ]
    CSV = ("Country,League,Season,Date,Time,Home,Away,HG,AG,Res\n"
           "Austria,Bundesliga,2025/2026,01/08/2025,19:30,LASK,Sturm Graz,0,2,A\n"
           "Austria,Bundesliga,2025/2026,02/08/2025,17:00,Rapid Vienna,Austria Vienna,1,1,D\n"
           "Austria,Bundesliga,2025/2026,09/08/2025,17:00,Sturm Graz,Rapid Vienna,2,1,H\n"
           "Austria,Bundesliga,2025/2026,09/08/2025,17:00,Austria Vienna,LASK,0,1,A\n"
           "Austria,Bundesliga,2025/2026,08/11/2025,17:00,Rapid Vienna,LASK,3,0,H\n"
           "Austria,Bundesliga,2025/2026,10/05/2026,17:00,LASK,Rapid Vienna,1,2,A\n")

    def setUp(self):
        self.saved = (S._fdx_text, S.PRIOR_FILL_CHECK_MIN, dict(S._PRIOR_FILL_SEEN),
                      list(S.PRIOR_FILL_LOG), set(S.PRIOR_FILL_TRIAL))
        S._fdx_text = lambda path, cache_dir=None: self.CSV if path == "/new/AUT.csv" else ""
        S.PRIOR_FILL_CHECK_MIN = 3
        S._PRIOR_FILL_SEEN.clear()
        del S.PRIOR_FILL_LOG[:]

    def tearDown(self):
        S._fdx_text, S.PRIOR_FILL_CHECK_MIN = self.saved[0], self.saved[1]
        S._PRIOR_FILL_SEEN.clear(); S._PRIOR_FILL_SEEN.update(self.saved[2])
        S.PRIOR_FILL_LOG[:] = self.saved[3]
        S.PRIOR_FILL_TRIAL.clear(); S.PRIOR_FILL_TRIAL.update(self.saved[4])

    def fetch(self):
        played = [r for r in self.OF_AT if r[3] is not None]
        return played, S._prior_fill_fetch("at.1", "2025-26", self.OF_AT, played, None)

    def test_on_trial_logs_would_fill_and_keeps_openfootball(self):
        S.PRIOR_FILL_TRIAL.add("at.1")
        played, rows = self.fetch()
        self.assertEqual(rows, played)
        self.assertEqual(len(S.PRIOR_FILL_LOG), 1)
        self.assertIn("at.1 2025-26", S.PRIOR_FILL_LOG[0])
        self.assertIn("4 of 4 scored pairs agree", S.PRIOR_FILL_LOG[0])
        self.assertIn("would fill 1 unscored + 1 after", S.PRIOR_FILL_LOG[0])

    def test_off_trial_fills_under_openfootballs_spelling(self):
        S.PRIOR_FILL_TRIAL.discard("at.1")
        _, rows = self.fetch()
        self.assertIn(("2025-11-08", "Rapid Wien", "LASK", 3, 0), rows)
        self.assertIn(("2026-05-10", "LASK", "Rapid Wien", 1, 2), rows)
        self.assertEqual(len(rows), 6)
        self.assertIn("filled 1 unscored", S.PRIOR_FILL_LOG[0])

    def test_austria_off_trial_by_default(self):
        self.assertNotIn("at.1", S.PRIOR_FILL_TRIAL)
        _, rows = self.fetch()
        self.assertEqual(len(rows), 6)


if __name__ == "__main__":
    unittest.main()
