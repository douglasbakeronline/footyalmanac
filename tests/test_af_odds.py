"""API-Football prices for every fixture (22 Oct 2026): parsing, the paged
date read and its cache, and matching to board fixtures. No network."""
import os, sys, tempfile, unittest
from datetime import date, datetime, timezone
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

import odds as O
import sources as S


def item(fid, books):
    return {"fixture": {"id": fid}, "bookmakers": [
        {"name": n, "bets": [{"id": 1, "values": [{"value": "Home", "odd": h}, {"value": "Draw", "odd": d},
                                                  {"value": "Away", "odd": a}]},
                             {"id": 5, "values": [{"value": "Over 2.5", "odd": "1.9"}]}]}
        for n, (h, d, a) in books]}


class Parse(unittest.TestCase):

    def test_average_best_and_books_from_match_winner_only(self):
        rows = O.af_parse_odds([item(7, [("Bet365", ("1.50", "4.0", "6.0")), ("William Hill", ("1.60", "3.8", "5.5"))])])
        r = rows["7"]
        self.assertEqual(r["avg"], [1.55, 3.9, 5.75])
        self.assertEqual(r["max"], [1.6, 4.0, 6.0])
        self.assertEqual(r["maxBook"], ["William Hill", "Bet365", "Bet365"])
        self.assertEqual(r["books"], 2)

    def test_best_price_is_among_uk_licensed_books_only(self):
        # 25 Oct 2026 (review bug 2): 1xBet's 1.80 is not a price a UK punter can take
        rows = O.af_parse_odds([item(7, [("1xBet", ("1.80", "4.0", "6.0")), ("Bet365", ("1.50", "4.0", "6.0")),
                                         ("SkyBet", ("1.55", "3.8", "5.5")), ("Dafabet", ("1.70", "3.9", "5.8"))])])
        r = rows["7"]
        self.assertEqual(r["books"], 4)                  # the average still uses every book
        self.assertEqual(r["max"][0], 1.55)
        self.assertEqual(r["maxBook"][0], "SkyBet")      # matched regardless of spacing and case

    def test_no_uk_book_falls_back_to_the_average_with_no_book(self):
        rows = O.af_parse_odds([item(7, [("1xBet", ("1.80", "4.0", "6.0")), ("Betano", ("1.60", "3.8", "5.5"))])])
        r = rows["7"]
        self.assertEqual(r["max"], r["avg"])
        self.assertEqual(r["maxBook"], [None, None, None])

    def test_uk_book_matching(self):
        for n in ("Bet365", "bet365", "William Hill", "Paddy Power", "PaddyPower", "888Sport", "Sky Bet", "Betfair"):
            self.assertTrue(O.uk_book(n), n)
        for n in ("1xBet", "Betano", "Dafabet", "Pinnacle", "Marathonbet", None, ""):
            self.assertFalse(O.uk_book(n), n)

    def test_a_fixture_missing_a_side_is_left_out(self):
        bad = {"fixture": {"id": 8}, "bookmakers": [{"name": "A", "bets": [{"id": 1, "values": [
            {"value": "Home", "odd": "1.5"}, {"value": "Away", "odd": "6"}]}]}]}
        self.assertEqual(O.af_parse_odds([bad]), {})


class DateRead(unittest.TestCase):

    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.p1 = mock.patch.object(S, "AF_CACHE_DIR", self.dir); self.p1.start()
        os.environ["API_FOOTBALL_KEY"] = "test"
        self.calls = []

    def tearDown(self):
        self.p1.stop(); os.environ.pop("API_FOOTBALL_KEY", None)

    def fake(self, pages):
        def get(path):
            self.calls.append(path)
            n = int(path.rsplit("page=", 1)[1])
            S.AF_PAGING[path] = {"current": n, "total": len(pages)}
            return pages[n - 1]
        return get

    def test_reads_every_page_then_serves_the_cache(self):
        pages = [[item(1, [("A", ("1.5", "4", "6"))])], [item(2, [("A", ("2.0", "3.4", "3.6"))])]]
        d, now = date(2026, 10, 24), datetime(2026, 10, 22, 12, tzinfo=timezone.utc).timestamp()
        with mock.patch.object(S, "_af_get", self.fake(pages)):
            rows = O.af_odds_day(d, now=now)
            self.assertEqual(set(rows), {"1", "2"})
            self.assertEqual(len(self.calls), 2)
            O.af_odds_day(d, now=now + 60)
            self.assertEqual(len(self.calls), 2)             # cached
            O.af_odds_day(d, now=now + O.AF_ODDS_TTL_FAR + 1)
            self.assertEqual(len(self.calls), 4)             # aged out, read again

    def test_an_empty_answer_keeps_the_last_copy(self):
        d, now = date(2026, 10, 24), datetime(2026, 10, 22, 12, tzinfo=timezone.utc).timestamp()
        with mock.patch.object(S, "_af_get", self.fake([[item(1, [("A", ("1.5", "4", "6"))])]])):
            O.af_odds_day(d, now=now)
        with mock.patch.object(S, "_af_get", self.fake([[]])):
            rows = O.af_odds_day(d, now=now + O.AF_ODDS_TTL_FAR + 1)
        self.assertEqual(set(rows), {"1"})

    def _spent_get(self, flag):
        """_af_get as it behaves once the run is spent or stood down: no
        request, no count, an empty answer (2 Dec 2026)."""
        def get(path):
            self.calls.append(path)
            return []
        return mock.patch.multiple(S, _af_get=get, _AF_SPENT=[flag == "spent"],
                                   _AF_RESERVED=[flag == "reserve"])

    def test_spent_run_logs_not_asked_rather_than_a_call(self):
        # 2 Dec 2026: "nothing returned (1 calls)" read as API-Football answering
        # empty, when no request had been made at all.
        d, now, log = date(2026, 12, 5), datetime(2026, 12, 2, 11, tzinfo=timezone.utc).timestamp(), []
        with self._spent_get("spent"):
            self.assertEqual(O.af_odds_day(d, now=now, log=log), {})
        self.assertEqual(log, ["API-Football odds 2026-12-05: not asked, the day's allowance is used up; "
                               "no copy on file"])

    def test_reserve_run_logs_not_asked_for_the_card(self):
        d, now, log = date(2026, 12, 5), datetime(2026, 12, 2, 11, tzinfo=timezone.utc).timestamp(), []
        with self._spent_get("reserve"):
            O.af_odds_day(d, now=now, log=log)
        self.assertEqual(log, ["API-Football odds 2026-12-05: not asked, the last calls are kept for the "
                               "Card's prices; no copy on file"])

    def test_a_real_empty_answer_still_counts_its_calls(self):
        d, now, log = date(2026, 12, 5), datetime(2026, 12, 2, 11, tzinfo=timezone.utc).timestamp(), []
        with mock.patch.multiple(S, _AF_SPENT=[False], _AF_RESERVED=[False]), \
                mock.patch.object(S, "_af_get", self.fake([[]])):
            O.af_odds_day(d, now=now, log=log)
        self.assertEqual(log, ["API-Football odds 2026-12-05: nothing returned (1 calls), no copy on file"])

    def test_no_key_no_calls(self):
        os.environ.pop("API_FOOTBALL_KEY")
        with mock.patch.object(S, "_af_get", self.fake([[]])):
            self.assertEqual(O.af_odds_day(date(2026, 10, 24)), {})
        self.assertEqual(self.calls, [])


class Matching(unittest.TestCase):
    T = datetime(2026, 10, 24, 14, tzinfo=timezone.utc)
    IDX = [("11", T, "Hamilton Academical", "East Fife"),
           ("12", T, "Bodo/Glimt", "Valerenga"),
           ("13", T.replace(hour=19), "Hamilton Wanderers", "East Fife Reserves")]

    def test_names_and_kickoff(self):
        out = O.match_af([("a", self.T, "2026-10-24", "Hamilton Academical", "East Fife"),
                          ("b", self.T, "2026-10-24", "Bodø/Glimt", "Vålerenga")], self.IDX)
        self.assertEqual(out, {"a": "11", "b": "12"})

    def test_kickoff_too_far_apart_is_not_matched(self):
        out = O.match_af([("a", self.T.replace(hour=18), "2026-10-24", "Hamilton Academical", "East Fife")],
                         self.IDX[:1])
        self.assertEqual(out, {})

    def test_wrong_teams_not_matched(self):
        out = O.match_af([("a", self.T, "2026-10-24", "Celtic", "Rangers")], self.IDX)
        self.assertEqual(out, {})


if __name__ == "__main__":
    unittest.main()
