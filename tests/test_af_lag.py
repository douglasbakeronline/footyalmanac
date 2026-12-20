"""The Czech First League scored from API-Football (sources.AF_LAG,
sources.af_lag_pick, build.fill_lagging source=, 18 Nov 2026): openfootball's
Czech 2026-27 file stopped scoring after 20 Sep and ESPN's cze.1 slug answers
nothing, so the table was flagged under Celtic's Law from 14 Nov. See
claude/czech-results-api-football-2026-11-18.md."""
import os, sys, unittest
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import build as B
import sources as S

# openfootball's spellings for the 2026-27 Czech First League
OPENFOOTBALL = ["1.FC Slovácko", "Artis Brno", "Baník Ostrava", "Bohemians 1905",
                "FC Fastav Zlín", "FK Jablonec", "FK Mlada Boleslav", "FK Pardubice",
                "FK Teplice", "Hradec Kralove", "Sigma Olomouc", "Slavia Praha",
                "Slovan Liberec", "Sparta Praha", "Viktoria Plzeň", "Zbrojovka Brno"]


def af(fid, when, home, away, hg, ag, season=2026, country="Czech-Republic", st="FT"):
    return {"league": {"id": 345, "season": season, "country": country},
            "fixture": {"id": fid, "date": when, "status": {"short": st}},
            "teams": {"home": {"name": home}, "away": {"name": away}},
            "score": {"fulltime": {"home": hg, "away": ag}}}


class CzechNames(unittest.TestCase):
    def test_czech_letters_fold(self):
        self.assertEqual(S.match_team("Viktoria Plzen", OPENFOOTBALL), "Viktoria Plzeň")
        self.assertEqual(S.match_team("Plzen", OPENFOOTBALL), "Viktoria Plzeň")

    def test_short_spellings_match_one_club_each(self):
        short = ["Slavia Praha", "Sparta Praha", "Plzen", "Banik Ostrava", "Sigma Olomouc",
                 "Mlada Boleslav", "Slovan Liberec", "Bohemians 1905", "Hradec Kralove",
                 "Jablonec", "Teplice", "Pardubice", "Zlin", "Slovacko", "Zbrojovka Brno",
                 "Artis Brno"]
        got = [S.match_team(n, OPENFOOTBALL) for n in short]
        self.assertNotIn(None, got)
        self.assertEqual(len(set(got)), len(short))

    def test_brno_clubs_kept_apart(self):
        self.assertEqual(S.match_team("Artis Brno", OPENFOOTBALL), "Artis Brno")
        self.assertEqual(S.match_team("Zbrojovka Brno", OPENFOOTBALL), "Zbrojovka Brno")


class Pick(unittest.TestCase):
    def test_played_rows_of_the_season_only(self):
        src = [af(1, "2026-10-18T15:00:00+00:00", "Slavia Praha", "Plzen", 2, 0),
               af(2, "2026-11-29T15:00:00+00:00", "Teplice", "Zlin", None, None, st="NS"),
               af(3, "2025-10-18T15:00:00+00:00", "Teplice", "Zlin", 1, 1, season=2025)]
        rows, why = S.af_lag_pick("cze.1", "2026-27", src)
        self.assertIsNone(why)
        self.assertEqual([(r["date"], r["home"], r["away"], r["hg"], r["ag"]) for r in rows],
                         [("2026-10-18", "Slavia Praha", "Plzen", 2, 0)])

    def test_wrong_country_uses_nothing(self):
        src = [af(1, "2026-10-18T15:00:00+00:00", "A", "B", 2, 0, country="Slovakia"),
               af(2, "2026-10-19T15:00:00+00:00", "C", "D", 1, 0)]
        rows, why = S.af_lag_pick("cze.1", "2026-27", src)
        self.assertEqual(rows, [])
        self.assertIn("Slovakia", why)

    def test_rows_without_country_judged_by_the_rest(self):
        src = [af(1, "2026-10-18T15:00:00+00:00", "A", "B", 2, 0, country=None),
               af(2, "2026-10-19T15:00:00+00:00", "C", "D", 1, 0)]
        rows, why = S.af_lag_pick("cze.1", "2026-27", src)
        self.assertIsNone(why)
        self.assertEqual(len(rows), 2)

    def test_no_key_reads_nothing(self):
        old = os.environ.pop("API_FOOTBALL_KEY", None)
        try:
            self.assertEqual(S.af_lag_results("cze.1", "2026-27"), ([], None))
        finally:
            if old is not None:
                os.environ["API_FOOTBALL_KEY"] = old


class Fill(unittest.TestCase):
    def test_fills_under_openfootball_spelling_marked_apifootball(self):
        rows = [{"date": "2026-10-18", "home": "Slavia Praha", "away": "Viktoria Plzeň",
                 "hg": None, "ag": None, "time": None, "round": None}]
        res, _ = S.af_lag_pick("cze.1", "2026-27",
                               [af(1, "2026-10-18T15:00:00+00:00", "Slavia Praha", "Plzen", 2, 0)])
        n, bad, un = B.fill_lagging(rows, res, date(2026, 11, 18), source="apifootball")
        self.assertEqual((n, bad, un), (1, [], 0))
        self.assertEqual((rows[0]["hg"], rows[0]["ag"], rows[0]["filledFrom"]),
                         (2, 0, "apifootball"))
        self.assertEqual(rows[0]["away"], "Viktoria Plzeň")


class FootballDataLeagues(unittest.TestCase):
    """20 Dec 2026: Poland, Switzerland and Romania (sources.FDX) filled from
    the day pool while football-data.co.uk's results lag a day or three."""
    SWISS = ["Basel", "Grasshoppers", "Lausanne", "Lugano", "Luzern", "Servette", "Sion",
             "St. Gallen", "Thun", "Vaduz", "Young Boys", "Zurich"]

    def test_in_af_lag_with_their_ids(self):
        self.assertEqual({c: S.AF_LAG[c] for c in ("pol.1", "ch.1", "rou.1")},
                         {"pol.1": 106, "ch.1": 207, "rou.1": 283})
        self.assertEqual(S.AF_LAG["cze.1"], 345)
        for c in ("pol.1", "ch.1", "rou.1"):
            self.assertIn(c, S.FDX)

    def test_swiss_spellings_match_one_club_each(self):
        af_names = ["FC Basel 1893", "Grasshoppers", "Lausanne", "FC Lugano", "FC Luzern",
                    "Servette FC", "FC Sion", "FC ST. Gallen", "FC Thun", "FC Vaduz",
                    "BSC Young Boys", "FC Zurich"]
        got = [S.match_team(n, self.SWISS) for n in af_names]
        self.assertNotIn(None, got)
        self.assertEqual(len(set(got)), len(af_names))

    def test_swiss_result_fills_the_unplayed_row(self):
        def ch(fid, when, home, away, hg, ag):
            f = af(fid, when, home, away, hg, ag, country="Switzerland")
            f["league"]["id"] = 207
            return f
        rows = [{"date": "2026-12-19", "home": "Grasshoppers", "away": "Luzern",
                 "hg": None, "ag": None, "time": "17:00", "round": None},
                {"date": "2026-09-20", "home": "Grasshoppers", "away": "Luzern",
                 "hg": 1, "ag": 1, "time": "15:30", "round": None}]
        res, why = S.af_lag_pick("ch.1", "2026-27",
                                 [ch(1, "2026-12-19T17:00:00+00:00", "Grasshoppers", "FC Luzern", 0, 2)])
        self.assertIsNone(why)
        n, bad, un = B.fill_lagging(rows, res, date(2026, 12, 20), source="apifootball")
        self.assertEqual((n, bad, un), (1, [], 0))
        self.assertEqual((rows[0]["hg"], rows[0]["ag"], rows[0]["filledFrom"]), (0, 2, "apifootball"))
        self.assertEqual((rows[1]["hg"], rows[1]["ag"]), (1, 1))

    # football-data's Liga I spellings on the 20 Dec board
    ROMANIA = ["CFR Cluj", "Corvinul", "Csikszereda M. Ciuc", "Dinamo Bucuresti", "FC Arges",
               "FC Botosani", "FC Rapid Bucuresti", "FC Voluntari", "FCSB", "Farul Constanta",
               "Otelul", "Petrolul", "Sepsi Sf. Gheorghe", "U. Cluj", "UTA Arad", "Univ. Craiova"]

    def test_romanian_spellings_match_one_club_each(self):
        """20 Dec 2026: the first CI read refused rou.1 on Oţelul (t with a
        cedilla, U+0163), Sepsi OSK Sfantu Gheorghe, Universitatea Cluj and
        Universitatea Craiova."""
        af_names = ["O\u0163elul", "Sepsi OSK Sfantu Gheorghe", "Universitatea Cluj",
                    "Universitatea Craiova", "CFR 1907 Cluj", "Csikszereda", "Uta Arad", "FCSB",
                    "Rapid", "Dinamo Bucuresti", "Farul Constan\u021ba", "Petrolul Ploiesti",
                    "Arges Pitesti", "FC Botosani", "Corvinul Hunedoara", "FC Voluntari"]
        got = [S.match_team(n, self.ROMANIA) for n in af_names]
        self.assertNotIn(None, got)
        self.assertEqual(len(set(got)), len(af_names))
        self.assertEqual(S.match_team("O\u0163elul", self.ROMANIA), "Otelul")
        self.assertEqual(S.match_team("Universitatea Cluj", self.ROMANIA), "U. Cluj")
        self.assertEqual(S.match_team("CFR 1907 Cluj", self.ROMANIA), "CFR Cluj")
        # the other Craiova club is never taken for Univ. Craiova
        self.assertIsNone(S.match_team("FC U Craiova 1948", self.ROMANIA))

    def test_both_romanian_t_forms_fold(self):
        self.assertEqual(S._base("O\u0163elul"), S._base("O\u021belul"))
        self.assertEqual(S._base("O\u0163elul"), "otelul")

    def test_a_romanian_id_answering_another_country_uses_nothing(self):
        f = af(1, "2026-12-19T17:00:00+00:00", "A", "B", 1, 0, country="Moldova")
        f["league"]["id"] = 283
        self.assertEqual(S.af_lag_pick("rou.1", "2026-27", [f])[0], [])


if __name__ == "__main__":
    unittest.main()
