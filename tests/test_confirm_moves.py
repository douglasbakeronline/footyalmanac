"""build.confirm_moves: a timed row moves to API-Football's kick-off only when
ESPN lists the same pair at the same kick-off (3 Dec 2026, sources.AF_CONFIRM;
Toulouse v Paris Saint-Germain on the board on Saturday, played Friday)."""
import os, sys, unittest
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import build as B
import sources as S

START, END = date(2026, 12, 3), date(2026, 12, 9)


def row(h, a, d, time="17:00", hg=None):
    return {"date": d, "time": time, "round": None, "home": h, "away": a, "hg": hg, "ag": hg}


def src(h, a, d, t):
    return {"date": d, "time": t, "utc": True, "home": h, "away": a, "hg": None, "ag": None}


def board():
    # openfootball's Ligue 1: Paris time
    return [row("Toulouse FC", "Paris Saint-Germain", "2026-12-05", "17:00"),
            row("Olympique de Marseille", "OGC Nice", "2026-12-05", "21:00"),
            row("Stade Rennais FC 1901", "RC Lens", "2026-12-06", "15:00")]


AF = [src("Toulouse", "Paris Saint Germain", "2026-12-04", "19:45"),
      src("Marseille", "Nice", "2026-12-06", "19:45"),
      src("Rennes", "Lens", "2026-12-06", "14:00")]


class ConfirmMoves(unittest.TestCase):
    def test_ligue1_board_names_map(self):
        # 3 Dec 2026, 07:05 UTC build: "Estac Troyes" unmatched refused fr.1 whole
        pool = ["AJ Auxerre", "AS Monaco", "Angers SCO", "ES Troyes", "FC Lorient",
                "Le Havre", "Le Mans", "Lille OSC", "OGC Nice", "Olympique Lyonnais",
                "Olympique de Marseille", "Paris", "Paris Saint-Germain",
                "RC Strasbourg Alsace", "Racing Club de Lens", "Stade Brestois 29",
                "Stade Rennais FC 1901", "Toulouse"]
        rows = [row(h, a, "2026-12-05") for h, a in zip(pool[::2], pool[1::2])]
        af = [src(n, "Toulouse", "2026-12-05", "17:00")
              for n in ("Estac Troyes", "Paris Saint Germain", "Paris FC", "Rennes",
                        "Marseille", "Lens")]
        mapping, bad = B._map_names(rows, af)
        self.assertEqual(bad, [])
        self.assertEqual(mapping["Estac Troyes"], "ES Troyes")
        self.assertEqual(mapping["Paris Saint Germain"], "Paris Saint-Germain")

    def test_scotland_odds_api_names_map(self):
        # 11 Dec 2026, 04:20 UTC build: The Odds API's "Hearts" unmatched, so
        # its event list could not stand in for ESPN on Saint Johnstone v
        # Rangers ("Odds API names unmatched: Hearts"), a core-league game
        pool = ["Aberdeen", "Celtic", "Dundee", "Dundee United", "Falkirk",
                "Heart of Midlothian", "Hibernian", "Kilmarnock", "Motherwell",
                "Rangers", "Saint Johnstone", "St. Mirren"]
        rows = [row(h, a, "2026-12-13") for h, a in zip(pool[::2], pool[1::2])]
        od = [src(h, a, "2026-12-13", "15:00") for h, a in
              (("Hearts", "Celtic"), ("St Johnstone", "Rangers"),
               ("Dundee United", "Dundee FC"), ("St Mirren", "Hibernian"),
               ("Aberdeen", "Falkirk"), ("Kilmarnock", "Motherwell"))]
        mapping, bad = B._map_names(rows, od)
        self.assertEqual(bad, [])
        self.assertEqual(mapping["Hearts"], "Heart of Midlothian")
        self.assertEqual(mapping["St Johnstone"], "Saint Johnstone")
        # Kelty Hearts stays its own club
        self.assertIsNone(S.match_team("Hearts", ["Kelty Hearts", "Falkirk"]))

    def test_austria_laliga2_board_names_map(self):
        # 3 Dec 2026, 21:31 UTC build: at.1 refused on "WSG Wattens", es.2 on
        # "Celta de Vigo II" (API-Football's spellings)
        at = ["Austria Lustenau", "Austria Wien", "FC Salzburg", "Grazer AK",
              "LASK Linz", "Rapid Wien", "SCR Altach", "SV Ried", "Sturm Graz",
              "TSV Hartberg", "WSG Tirol", "Wolfsberger"]
        es = ["Albacete", "Almería", "Burgos", "CD Sabadell", "Castellón", "Ceuta",
              "Cádiz", "Córdoba", "Eibar", "Eldense", "FC Andorra", "Girona",
              "Granada", "Las Palmas", "Leganés", "Mallorca", "RC Celta Fortuna",
              "Real Oviedo", "Real Sociedad II", "Real Valladolid", "Sporting Gijón",
              "Tenerife"]
        for pool, name, want in ((at, "WSG Wattens", "WSG Tirol"),
                                 (es, "Celta de Vigo II", "RC Celta Fortuna")):
            rows = [row(h, a, "2026-12-05") for h, a in zip(pool[::2], pool[1::2])]
            af = [src(name, "Sturm Graz" if pool is at else "Real Oviedo",
                      "2026-12-05", "17:00"),
                  src("Real Sociedad II" if pool is es else "Rapid Vienna",
                      "Burgos" if pool is es else "Hartberg", "2026-12-06", "15:00")]
            mapping, bad = B._map_names(rows, af)
            self.assertEqual(bad, [])
            self.assertEqual(mapping[name], want)
        # the first teams keep their own names
        self.assertNotEqual(S._norm("Celta de Vigo"), S._norm("RC Celta Fortuna"))
        self.assertNotEqual(S._norm("Real Sociedad II"), S._norm("RC Celta Fortuna"))

    def test_registered(self):
        for c in ("fr.1", "pt.1", "sco.1", "it.2"):
            self.assertIn(c, S.AF_CONFIRM)
        self.assertFalse(set(S.AF_CONFIRM) & (set(S.AF_UNTIMED) | set(S.AF_RETIME)))

    def test_moves_where_both_agree(self):
        rows, asked = board(), []

        def espn(days):
            asked.append(days)
            return [src("Toulouse", "Paris Saint-Germain", "2026-12-04", "19:45"),
                    src("Marseille", "Nice", "2026-12-06", "19:45"),
                    src("Rennes", "Lens", "2026-12-06", "14:00")]

        n, bad, refused = B.confirm_moves(rows, AF, espn, START, END, "fra")
        self.assertEqual((n, bad, refused), (2, [], []))
        self.assertEqual(asked, [["2026-12-04", "2026-12-06"]])
        t = rows[0]
        self.assertEqual((t["date"], t["time"], t["utc"]), ("2026-12-04", "19:45", True))
        self.assertEqual((t["timeFrom"], t["confirmedBy"], t["movedFrom"]),
                         ("apifootball", "espn", "2026-12-05 16:00"))
        self.assertEqual(rows[1]["date"], "2026-12-06")
        # Rennes v Lens: 15:00 Paris is 14:00 UTC, already right, untouched
        self.assertEqual((rows[2]["date"], rows[2]["time"]), ("2026-12-06", "15:00"))
        self.assertNotIn("utc", rows[2])

    def test_espn_with_the_board_refuses(self):
        rows = board()
        n, _, refused = B.confirm_moves(
            rows, AF, lambda days: [src("Toulouse", "Paris Saint-Germain", "2026-12-05", "16:00"),
                                    src("Marseille", "Nice", "2026-12-06", "20:00")],
            START, END, "fra")
        self.assertEqual(n, 1)          # Marseille v Nice: 15 minutes, within the slack
        self.assertEqual(rows[0]["date"], "2026-12-05")
        self.assertEqual(len(refused), 1)
        self.assertIn("ESPN 2026-12-05 16:00", refused[0])

    def test_espn_silent_or_nothing_to_check(self):
        rows = board()
        n, _, refused = B.confirm_moves(rows, AF, lambda days: [], START, END, "fra")
        self.assertEqual(n, 0)
        self.assertEqual(len(refused), 2)
        self.assertEqual(rows[0]["date"], "2026-12-05")
        called = []
        n, _, refused = B.confirm_moves([row("Stade Rennais FC 1901", "RC Lens", "2026-12-06", "15:00")],
                                        AF, lambda d: called.append(d), START, END, "fra")
        self.assertEqual((n, refused, called), (0, [], []))

    def test_time_only_disagreement_needs_espn_too(self):
        # Palermo v Benevento (25 Nov): API-Football's time was the wrong one
        rows = [row("US Palermo", "Benevento", "2026-12-05", "19:30")]
        n, _, refused = B.confirm_moves(
            rows, [src("Palermo", "Benevento", "2026-12-05", "14:00")],
            lambda d: [src("Palermo", "Benevento", "2026-12-05", "18:30")], START, END, "ita")
        self.assertEqual(n, 0)
        self.assertEqual(rows[0]["time"], "19:30")
        self.assertTrue(refused)

    def test_guards(self):
        both = lambda d: [src("Toulouse", "Paris Saint-Germain", "2026-12-04", "19:45")]
        # a name API-Football has that matches nothing: nothing moves
        rows = board()
        n, bad, _ = B.confirm_moves(rows, AF + [src("Zzyzx Rovers", "Lens", "2026-12-07", "20:00")],
                                    both, START, END, "fra")
        self.assertEqual(n, 0)
        self.assertTrue(bad)
        # the pair listed twice by API-Football, or held twice on the board
        rows = board()
        n, _, _ = B.confirm_moves(rows, AF + [src("Toulouse", "Paris Saint Germain", "2026-12-06", "19:45")],
                                  both, START, END, "fra")
        self.assertEqual(rows[0]["date"], "2026-12-05")
        rows = board() + [row("Toulouse FC", "Paris Saint-Germain", "2026-12-07")]
        B.confirm_moves(rows, AF, both, START, END, "fra")
        self.assertEqual(rows[0]["date"], "2026-12-05")
        # never to a day before the window, never a played row
        rows = [row("Toulouse FC", "Paris Saint-Germain", "2026-12-03"),
                row("Olympique de Marseille", "OGC Nice", "2026-12-05", hg=1)]
        n, _, refused = B.confirm_moves(
            rows, [src("Toulouse", "Paris Saint Germain", "2026-12-02", "19:45"),
                   src("Marseille", "Nice", "2026-12-06", "19:45")],
            both, START, END, "fra")
        self.assertEqual((n, refused), (0, []))
        self.assertEqual(rows[0]["date"], "2026-12-03")


if __name__ == "__main__":
    unittest.main()


class UnboardedAfterConfirm(unittest.TestCase):
    """3 Dec 2026, 11:05 UTC build: pt.1 and sco.1 (AF_RESCHEDULE and
    AF_CONFIRM) warned "no row on the board" for Hibernian v Rangers before
    confirm_moves moved it. unboarded now runs after confirm_moves for every
    AF_CONFIRM league."""

    def test_which_leagues_wait(self):
        for c in ("pt.1", "sco.1", "fr.1", "it.2"):
            self.assertTrue(B.unboarded_after_confirm(c), c)
        for c in ("es.1", "en.1", "it.1", "tr.1", "br.1"):
            self.assertFalse(B.unboarded_after_confirm(c), c)

    def test_moved_row_is_on_the_board(self):
        rows = [row("Hibernian", "Rangers", "2026-12-05", "15:00")]
        af = [src("Hibernian", "Rangers", "2026-12-07", "12:00")]
        espn = lambda days: [src("Hibernian", "Rangers", "2026-12-07", "12:00")]
        self.assertEqual(B.unboarded(rows, af, START),
                         ["Hibernian v Rangers 2026-12-07 (board 2026-12-05)"])
        n, bad, _ = B.confirm_moves(rows, af, espn, START, END, "sco")
        self.assertEqual((n, bad), (1, []))
        self.assertEqual(B.unboarded(rows, af, START), [])


class ConfirmCodes(unittest.TestCase):
    """5 Dec 2026, 11:05 UTC build: de.2 and fr.2 take their window from ESPN
    (openfootball has no 2026-27 file), so Friday's clubs with no game later in
    the window refused both whole ("club names unmatched: Dynamo Dresden;
    Energie Cottbus; VfL Osnabrück"). ESPN is already their board, so
    confirm_moves leaves them out."""

    def test_espn_board_leagues_skipped(self):
        fixtures = {c: [] for c in ("fr.1", "de.1", "de.2", "fr.2", "es.2", "it.2",
                                    "pt.1", "en.1")}
        checked, skipped = B.confirm_codes(fixtures, {"de.2", "fr.2", "es.2", "it.2", "en.3"})
        self.assertEqual(skipped, ["de.2", "es.2", "fr.2", "it.2"])
        self.assertIn("fr.1", checked)
        self.assertIn("pt.1", checked)
        self.assertNotIn("en.1", checked + skipped)    # AF_RETIME: fill_untimed's
        self.assertTrue(set(checked) <= set(S.AF_CONFIRM))

    def test_no_gaps_reads_every_confirm_league_on_the_board(self):
        fixtures = {c: [] for c in S.AF_CONFIRM}
        checked, skipped = B.confirm_codes(fixtures, [])
        self.assertEqual(skipped, [])
        self.assertEqual(checked, sorted(c for c in S.AF_CONFIRM
                                         if c not in S.AF_UNTIMED and c not in S.AF_RETIME))

    def test_window_only_rows_refuse_friday_clubs(self):
        # the failure itself: rows hold the window only, API-Football reads
        # from the day before, so a Friday club with no later game is unmatched
        rows = [row("Hertha Berlin", "VfL Bochum", "2026-12-05", "13:00")]
        af = [src("Dynamo Dresden", "Energie Cottbus", "2026-12-04", "17:30"),
              src("Hertha Berlin", "VfL Bochum", "2026-12-07", "12:00")]
        espn = lambda days: [src("Hertha Berlin", "VfL Bochum", "2026-12-05", "12:00")]
        n, bad, _ = B.confirm_moves(rows, af, espn, START, END, "deu")
        self.assertEqual(n, 0)
        self.assertTrue(bad)


class BroughtIntoTheWindow(unittest.TestCase):
    """6 Dec 2026, 22:55 UTC build of 5 Dec: Académico de Viseu v FC Arouca,
    moved two days earlier by the TV picks (API-Football 11 Dec, openfootball
    still 13 Dec). The board row sat past the window's last day, so
    confirm_moves never read it and the game was off the board ("no row on the
    board"). A row up to `close` days past the end now moves when the agreed
    listing falls inside the window."""

    START, END = date(2026, 12, 5), date(2026, 12, 11)

    def test_moves_into_the_window(self):
        rows = [row("Académico de Viseu", "FC Arouca", "2026-12-13", "18:00")]
        af = [src("Academico Viseu", "Arouca", "2026-12-11", "19:45")]
        espn = lambda d: [src("Académico de Viseu", "Arouca", "2026-12-11", "19:45")]
        self.assertEqual(B.unboarded(rows, af, self.START, self.END),
                         ["Académico de Viseu v FC Arouca 2026-12-11 (board 2026-12-13)"])
        n, bad, refused = B.confirm_moves(rows, af, espn, self.START, self.END, "por")
        self.assertEqual((n, bad, refused), (1, [], []))
        self.assertEqual((rows[0]["date"], rows[0]["time"]), ("2026-12-11", "19:45"))
        self.assertEqual(B.unboarded(rows, af, self.START, self.END), [])

    def test_past_the_window_stays(self):
        # both dates past the end: not on the board yet by design, nothing asked
        called = []
        rows = [row("Académico de Viseu", "FC Arouca", "2026-12-14", "18:00")]
        af = [src("Academico Viseu", "Arouca", "2026-12-12", "19:45")]
        n, _, refused = B.confirm_moves(rows, af, lambda d: called.append(d) or [],
                                        self.START, self.END, "por")
        self.assertEqual((n, refused, called), (0, [], []))
        self.assertEqual(rows[0]["date"], "2026-12-14")


class BroughtForwardConfirmed(unittest.TestCase):
    """7 Dec 2026, 03:24 UTC build: "nl.1: API-Football fixture(s) with no row
    on the board: FC Twente '65 v Sparta Rotterdam 2026-12-13 (board
    2027-02-06)". A game brought forward by weeks in an AF_CONFIRM league
    (openfootball's Eredivisie, a core, Card-reachable league) was never read:
    confirm_moves looked only at rows within `close` days of the window. A row
    dated past that whose pair the file holds once moves to API-Football's one
    listing of the pair, in the window, only when ESPN lists the same kick-off
    (`broughtForward`, `confirmedBy`). Split leagues are left out, as their
    post-split meetings are not in the file."""

    START, END = date(2026, 12, 7), date(2026, 12, 13)

    def rows(self):
        return [row("FC Twente '65", "Sparta Rotterdam", "2027-02-06", "20:00"),
                row("AFC Ajax", "PSV", "2026-12-13", "14:30")]

    AF = [src("Twente", "Sparta Rotterdam", "2026-12-13", "13:15"),
          src("Ajax", "PSV Eindhoven", "2026-12-13", "13:30")]

    def test_moves_when_espn_agrees(self):
        rows, asked = self.rows(), []

        def espn(days):
            asked.append(days)
            return [src("FC Twente", "Sparta Rotterdam", "2026-12-13", "13:15")]

        self.assertEqual(B.unboarded(rows, self.AF, self.START, self.END),
                         ["FC Twente '65 v Sparta Rotterdam 2026-12-13 (board 2027-02-06)"])
        n, bad, refused = B.confirm_moves(rows, self.AF, espn, self.START, self.END, "nld")
        self.assertEqual((n, bad, refused), (1, [], []))
        self.assertEqual(asked, [["2026-12-13"]])
        t = rows[0]
        self.assertEqual((t["date"], t["time"], t["utc"]), ("2026-12-13", "13:15", True))
        self.assertEqual((t["timeFrom"], t["confirmedBy"], t["rescheduledFrom"]),
                         ("apifootball", "espn", "2027-02-06"))
        self.assertTrue(t["broughtForward"])
        self.assertEqual(B.unboarded(rows, self.AF, self.START, self.END), [])

    def test_espn_silent_refuses(self):
        rows = self.rows()
        n, _, refused = B.confirm_moves(rows, self.AF, lambda d: [], self.START, self.END, "nld")
        self.assertEqual(n, 0)
        self.assertEqual(rows[0]["date"], "2027-02-06")
        self.assertEqual(len(refused), 1)
        self.assertIn("board 2027-02-06", refused[0])
        self.assertIn("ESPN not listed", refused[0])

    def test_guards(self):
        espn = lambda d: [src("FC Twente", "Sparta Rotterdam", "2026-12-13", "13:15")]
        # the pair held twice in the file (a split league's repeat, or a second row)
        rows = self.rows() + [row("FC Twente '65", "Sparta Rotterdam", "2027-04-10")]
        n, _, _ = B.confirm_moves(rows, self.AF, espn, self.START, self.END, "nld")
        self.assertEqual(n, 0)
        # the pair already played this season
        rows = self.rows() + [row("FC Twente '65", "Sparta Rotterdam", "2026-09-01", hg=2)]
        n, _, _ = B.confirm_moves(rows, self.AF, espn, self.START, self.END, "nld")
        self.assertEqual(n, 0)
        # API-Football lists the pair twice
        rows = self.rows()
        af = self.AF + [src("Twente", "Sparta Rotterdam", "2026-12-08", "19:00")]
        n, _, _ = B.confirm_moves(rows, af, espn, self.START, self.END, "nld")
        self.assertEqual(rows[0]["date"], "2027-02-06")
        # a split league: never brought forward
        rows = self.rows()
        n, _, refused = B.confirm_moves(rows, self.AF, espn, self.START, self.END, "nld",
                                        split=True)
        self.assertEqual((n, refused), (0, []))
        # the listing past the window's end: not on the board yet by design
        rows = self.rows()
        af = [src("Twente", "Sparta Rotterdam", "2026-12-15", "13:15"),
              src("Ajax", "PSV Eindhoven", "2026-12-13", "13:30")]
        n, _, refused = B.confirm_moves(rows, af, espn, self.START, self.END, "nld")
        self.assertEqual((n, refused), (0, []))
        # a listing with no time
        rows = self.rows()
        af = [dict(self.AF[0], time=None), self.AF[1]]
        n, _, refused = B.confirm_moves(rows, af, espn, self.START, self.END, "nld")
        self.assertEqual((n, refused), (0, []))


class EspnBeside(unittest.TestCase):
    """10 Dec 2026: "ESPN not listed" now says what ESPN does list for either
    club, so a game on another day, the reverse fixture or a wrong name map
    shows in the build log (FC Twente '65 v Sparta Rotterdam, Saint Johnstone
    v Rangers refused every build with nothing more to go on)."""

    START, END = date(2026, 12, 7), date(2026, 12, 13)

    def rows(self):
        return [row("FC Twente '65", "Sparta Rotterdam", "2027-02-06", "20:00"),
                row("AFC Ajax", "PSV", "2026-12-13", "14:30")]

    AF = [src("Twente", "Sparta Rotterdam", "2026-12-13", "13:15")]

    def test_names_what_espn_has(self):
        espn = lambda d: [src("Sparta Rotterdam", "FC Twente", "2026-12-14", "19:00"),
                          src("Ajax", "PSV Eindhoven", "2026-12-13", "13:30")]
        n, bad, refused = B.confirm_moves(self.rows(), self.AF, espn, self.START, self.END, "nld")
        self.assertEqual((n, bad), (0, []))
        self.assertEqual(len(refused), 1)
        self.assertIn("ESPN not listed (ESPN has: Sparta Rotterdam v FC Twente '65 "
                      "2026-12-14 19:00)", refused[0])
        self.assertNotIn("Ajax", refused[0])

    def test_neither_club(self):
        espn = lambda d: [src("Ajax", "PSV Eindhoven", "2026-12-13", "13:30")]
        _, _, refused = B.confirm_moves(self.rows(), self.AF, espn, self.START, self.END, "nld")
        self.assertIn("ESPN not listed (ESPN lists neither club in its 1 game(s) read)",
                      refused[0])

    def test_helper_caps_and_unmapped(self):
        pair = ("A", "B")
        espn = [src("A", f"X{i}", "2026-12-1%d" % i, "12:00") for i in range(6)]
        out = B._espn_beside(pair, espn, {})
        self.assertEqual(out.count(" v "), 4)


class OddsApiWhereEspnSilent(unittest.TestCase):
    """11 Dec 2026: ESPN listed neither club of FC Twente '65 v Sparta
    Rotterdam (brought forward to 13 Dec) or Saint Johnstone v Rangers (moved
    to 13 Dec) on every build from 7 Dec, so two core-league, Card-reachable
    games stayed off the board or on the wrong day. Where ESPN lists neither
    club, The Odds API's free event list stands in for ESPN on the same terms;
    ESPN listing either club otherwise still refuses."""

    START, END = date(2026, 12, 7), date(2026, 12, 13)

    def rows(self):
        return [row("FC Twente '65", "Sparta Rotterdam", "2027-02-06", "20:00"),
                row("AFC Ajax", "PSV", "2026-12-13", "14:30")]

    AF = [src("Twente", "Sparta Rotterdam", "2026-12-13", "13:15"),
          src("Ajax", "PSV Eindhoven", "2026-12-13", "13:30")]
    ESPN = staticmethod(lambda d: [src("Ajax", "PSV Eindhoven", "2026-12-13", "13:30")])

    def test_moves_on_the_odds_api(self):
        rows, asked = self.rows(), []

        def odds():
            asked.append(1)
            return [src("Twente Enschede", "Sparta Rotterdam", "2026-12-13", "13:15"),
                    src("Ajax", "PSV Eindhoven", "2026-12-13", "13:30")], ""

        n, bad, refused = B.confirm_moves(rows, self.AF, self.ESPN, self.START, self.END, "nld",
                                          second_for=odds)
        self.assertEqual((n, bad, refused), (1, [], []))
        self.assertEqual(asked, [1])
        t = rows[0]
        self.assertEqual((t["date"], t["time"], t["confirmedBy"]), ("2026-12-13", "13:15", "oddsapi"))
        self.assertTrue(t["broughtForward"])
        self.assertEqual(B.unboarded(rows, self.AF, self.START, self.END), [])

    def test_odds_api_disagrees_or_silent(self):
        for od, says in (([src("Twente", "Sparta Rotterdam", "2026-12-13", "15:00")], "Odds API 2026-12-13 15:00"),
                         ([src("Ajax", "PSV Eindhoven", "2026-12-13", "13:30")], "Odds API not listed"),
                         ([], "Odds API not read (no events)")):
            rows = self.rows()
            n, _, refused = B.confirm_moves(rows, self.AF, self.ESPN, self.START, self.END, "nld",
                                            second_for=lambda od=od: (od, ""))
            self.assertEqual(n, 0)
            self.assertEqual(rows[0]["date"], "2027-02-06")
            self.assertIn("ESPN not listed (ESPN lists neither club", refused[0])
            self.assertIn(says, refused[0])

    def test_unread_names_why(self):
        rows = self.rows()
        n, _, refused = B.confirm_moves(rows, self.AF, self.ESPN, self.START, self.END, "nld",
                                        second_for=lambda: (None, "no ODDS_API_KEY"))
        self.assertEqual(n, 0)
        self.assertIn("Odds API not read (no ODDS_API_KEY)", refused[0])

    def test_unmatched_odds_names_move_nothing(self):
        rows = self.rows()
        od = [src("Twente", "Sparta Rotterdam", "2026-12-13", "13:15"),
              src("Qwxzy Nowhere", "Ajax", "2026-12-20", "13:30")]
        n, _, refused = B.confirm_moves(rows, self.AF, self.ESPN, self.START, self.END, "nld",
                                        second_for=lambda: (od, ""))
        self.assertEqual(n, 0)
        self.assertIn("Odds API names unmatched", refused[0])

    def test_espn_with_either_club_still_refuses(self):
        rows, asked = self.rows(), []

        def odds():
            asked.append(1)
            return [src("Twente", "Sparta Rotterdam", "2026-12-13", "13:15")], ""

        espn = lambda d: [src("Sparta Rotterdam", "FC Twente", "2026-12-14", "19:00")]
        n, _, refused = B.confirm_moves(rows, self.AF, espn, self.START, self.END, "nld",
                                        second_for=odds)
        self.assertEqual(n, 0)
        self.assertEqual(asked, [])
        self.assertIn("ESPN has: Sparta Rotterdam v FC Twente '65", refused[0])

    def test_not_asked_when_espn_agrees(self):
        rows, asked = self.rows(), []
        espn = lambda d: [src("FC Twente", "Sparta Rotterdam", "2026-12-13", "13:15")]
        n, _, _ = B.confirm_moves(rows, self.AF, espn, self.START, self.END, "nld",
                                  second_for=lambda: asked.append(1) or ([], ""))
        self.assertEqual(n, 1)
        self.assertEqual(asked, [])
        self.assertEqual(rows[0]["confirmedBy"], "espn")


class OddsApiEvents(unittest.TestCase):
    def test_rows_cache_and_no_key(self):
        import tempfile
        old = os.environ.pop("ODDS_API_KEY", None)
        try:
            self.assertEqual(B.odds_api_events("nl.1"), (None, "no ODDS_API_KEY"))
            os.environ["ODDS_API_KEY"] = "k"
            self.assertEqual(B.odds_api_events("zz.9")[0], None)
            calls = []

            def fetch(url):
                calls.append(url)
                return [{"commence_time": "2026-12-13T13:15:00Z", "home_team": "Twente Enschede",
                         "away_team": "Sparta Rotterdam"}, {"commence_time": None}], 400

            with tempfile.TemporaryDirectory() as d:
                rows, why = B.odds_api_events("nl.1", cache_dir=d, fetch=fetch)
                self.assertEqual(why, "")
                self.assertEqual(rows, [{"date": "2026-12-13", "time": "13:15", "utc": True,
                                         "home": "Twente Enschede", "away": "Sparta Rotterdam",
                                         "hg": None, "ag": None}])
                self.assertIn("soccer_netherlands_eredivisie/events?apiKey=k", calls[0])
                B.odds_api_events("nl.1", cache_dir=d, fetch=fetch)
                self.assertEqual(len(calls), 1)        # cached
                bad = lambda url: (_ for _ in ()).throw(OSError("down"))
            with tempfile.TemporaryDirectory() as d:
                self.assertEqual(B.odds_api_events("nl.1", cache_dir=d, fetch=bad), (None, "error OSError"))
        finally:
            os.environ.pop("ODDS_API_KEY", None)
            if old is not None:
                os.environ["ODDS_API_KEY"] = old
