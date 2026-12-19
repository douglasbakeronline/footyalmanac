"""API-Sports legs no game matched, named in the report and the build log
(groupings._as_miss, apisports_miss_line; 4 Dec 2026). No network."""
import os, sys, tempfile, time, unittest
from datetime import datetime, timedelta, timezone
from unittest import mock
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import groupings as G

NOW = datetime(2026, 12, 4, 16, 0, tzinfo=timezone.utc)


def leg(home, away, when="2026-12-05T20:05:00Z", p=0.89):
    return {"sport": "rugby", "comp": "Top 14", "home": home, "away": away, "pick": home,
            "event": f"{home} v {away}", "date": "2026-12-05", "when": when, "pModel": p, "p": p}


GAMES = [
    {"id": 1, "date": "2026-12-05T20:05:00+00:00", "teams": {"home": {"name": "Toulouse"}, "away": {"name": "Racing 92"}}},
    {"id": 2, "date": "2026-12-05T15:00:00+00:00", "teams": {"home": {"name": "Castres"}, "away": {"name": "Lyon"}}},
    {"id": 3, "date": "2026-12-05T10:00:00+00:00", "teams": {"home": {"name": "Pau"}, "away": {"name": "Stade Francais"}}},
]


def fetch(url):
    if "/games?" in url: return {"response": GAMES}
    return {"response": []}


def run(L):
    with tempfile.TemporaryDirectory() as d, mock.patch.dict(os.environ, {"API_FOOTBALL_KEY": "k"}):
        rep = {}; G.price_api_sports(L, {"2026-12-05"}, rep, cache_dir=d, now=NOW, fetch=fetch)
    return rep["apiSports"]


class ApiSportsMiss(unittest.TestCase):
    def test_spelling_miss_is_named_with_the_game_beside_it(self):
        r = run([leg("Stade Toulousain", "Racing 92")])
        self.assertEqual(r["noGameN"], 1)
        m = r["noGame"][0]
        self.assertEqual((m["event"], m["why"], m["games"], m["card"]), ("Stade Toulousain v Racing 92", "noGame", 3, True))
        self.assertEqual(m["near"], ["Toulouse v Racing 92 05 20:05"])   # shares Racing 92 and the kick-off

    def test_kickoff_miss_says_so(self):
        # both names match game 3, but the board has it seven hours later
        r = run([leg("Pau", "Stade Francais Paris", when="2026-12-05T17:00:00Z")])
        self.assertEqual(r["noGame"][0]["why"], "kickoff")

    def test_matched_game_without_odds_is_no_odds_not_no_game(self):
        r = run([leg("Castres Olympique", "Lyon", when="2026-12-05T15:00:00Z")])
        self.assertEqual((r["noGame"][0]["why"], r["noGame"][0]["near"]), ("noOdds", ["Castres v Lyon"]))

    def test_card_reachable_first_and_line(self):
        r = run([leg("Gloucester Rugby", "Newcastle Falcons", when="2026-12-05T10:00:00Z", p=0.40),
                 leg("Stade Toulousain", "Racing 92", p=0.89)])
        self.assertEqual([m["event"] for m in r["noGame"]], ["Stade Toulousain v Racing 92", "Gloucester Rugby v Newcastle Falcons"])
        line = G.apisports_miss_line(r)
        self.assertTrue(line.startswith("  apiSports noGame: 2: Top 14: Stade Toulousain v Racing 92 (89%, Card-reachable, 3 games; near: Toulouse v Racing 92"))
        self.assertIn("Gloucester Rugby v Newcastle Falcons (40%, 3 games; near: Pau v Stade Francais 05 10:00)", line)

    def test_no_misses_no_line(self):
        self.assertIsNone(G.apisports_miss_line({"matched": 1}))
        self.assertIsNone(G.apisports_miss_line("no legs"))

    def test_books_only_pass_names_nothing(self):
        L = [dict(leg("Stade Toulousain", "Racing 92"), odds=1.3)]
        with tempfile.TemporaryDirectory() as d, mock.patch.dict(os.environ, {"API_FOOTBALL_KEY": "k"}):
            rep = {}; G.price_api_sports(L, {"2026-12-05"}, rep, cache_dir=d, now=NOW, fetch=fetch, books_only=True)
        self.assertNotIn("noGame", rep.get("apiSportsBooks") if isinstance(rep.get("apiSportsBooks"), dict) else {})


class RugbySpellings(unittest.TestCase):
    """4 Dec 2026: the first "apiSports noGame:" read named ESPN's Cardiff
    Blues and Pau beside API-Sports' Cardiff Rugby and Section Paloise."""

    def games(self):
        return [{"id": 5, "date": "2026-12-05T15:00:00+00:00", "teams": {"home": {"name": "Cardiff Rugby"}, "away": {"name": "Ulster"}}},
                {"id": 6, "date": "2026-12-05T20:00:00+00:00", "teams": {"home": {"name": "Section Paloise"}, "away": {"name": "Stade Francais Paris"}}},
                {"id": 7, "date": "2026-12-05T20:05:00+00:00", "teams": {"home": {"name": "Toulouse"}, "away": {"name": "Racing 92"}}}]

    def fetch(self, url):
        if "/games?" in url: return {"response": self.games()}
        if "/odds?game=7" in url: return {"response": []}            # listed, not priced yet
        return {"response": [{"bookmakers": [{"name": "Bet365", "bets": [{"name": "Home/Away", "values": [
            {"value": "Home", "odd": "1.30"}, {"value": "Away", "odd": "3.40"}]}]}]}]}

    def run_(self, L):
        with tempfile.TemporaryDirectory() as d, mock.patch.dict(os.environ, {"API_FOOTBALL_KEY": "k"}):
            rep = {}; G.price_api_sports(L, {"2026-12-05"}, rep, cache_dir=d, now=NOW, fetch=self.fetch)
        return rep["apiSports"]

    def test_cardiff_and_pau_price(self):
        L = [dict(leg("Cardiff Blues", "Ulster", when="2026-12-05T15:00:00Z"), comp="URC"),
             leg("Pau", "Stade Francais Paris", when="2026-12-05T20:00:00Z")]
        r = self.run_(L)
        self.assertEqual([l.get("odds") for l in L], [1.3, 1.3])
        self.assertEqual(r["matched"], 2)

    def test_spelling_needs_the_kickoff(self):
        L = [leg("Pau", "Stade Francais Paris", when="2026-12-06T02:00:00Z")]
        self.run_(L)
        self.assertNotIn("odds", L[0])

    def test_alias_is_exact(self):
        self.assertTrue(G.as_same("Cardiff Rugby", "Cardiff Blues"))
        self.assertFalse(G.as_same("Cardiff Rugby W", "Cardiff Blues"))
        self.assertFalse(G.as_same("Section Paloise", "Stade Toulousain"))

    def test_listed_game_with_no_price_is_named(self):
        r = self.run_([leg("Toulouse", "Racing 92")])
        self.assertEqual(r["noGame"][0]["why"], "noOdds")
        self.assertEqual(r["noGame"][0]["near"], ["Toulouse v Racing 92"])
        self.assertIn("(89%, Card-reachable, game listed, no price yet (no bookmaker lists it yet); near: Toulouse v Racing 92)", G.apisports_miss_line(r))

    def test_no_price_says_why(self):
        """5 Dec 2026: "game listed, no price yet" told apart: no bookmaker
        lists the game, or bookmakers list it under bets AS_BETS does not
        read (named, so a new bet name can be added)."""
        r = self.run_([leg("Toulouse", "Racing 92")])
        self.assertEqual(r["noGame"][0]["odds"], "noBooks")
        self.assertIn("game listed, no price yet (no bookmaker lists it yet)", G.apisports_miss_line(r))
        other = [{"bookmakers": [{"name": "Bet365", "bets": [{"name": "Handicap Result", "values": []},
                                                            {"name": "Over/Under", "values": []}]},
                                 {"name": "Unibet", "bets": [{"name": "Handicap Result", "values": []}]}]}]
        f0 = self.fetch
        self.fetch = lambda url: {"response": other} if "/odds?game=7" in url else f0(url)
        r = self.run_([leg("Toulouse", "Racing 92")])
        m = r["noGame"][0]
        self.assertEqual((m["odds"], m["bets"]), ("noBet", ["Handicap Result", "Over/Under"]))
        self.assertIn("game listed, no price yet (2 bookmaker(s), no match-winner bet; bets: Handicap Result, Over/Under)",
                      G.apisports_miss_line(r))

    def test_a_shared_name_comes_before_a_shared_hour(self):
        games = [{"id": i, "date": "2026-12-05T15:00:00+00:00", "teams": {"home": {"name": f"Club {i}"}, "away": {"name": f"Side {i}"}}}
                 for i in range(5)] + [{"id": 9, "date": "2026-12-05T15:00:00+00:00", "teams": {"home": {"name": "Montpellier"}, "away": {"name": "Stade Rochelais"}}}]
        m = G._as_miss(leg("Montpellier Herault", "La Rochelle", when="2026-12-05T15:00:00Z"), games,
                       G.parse("2026-12-05T15:00:00Z"))
        self.assertEqual(m["near"][0], "Montpellier v Stade Rochelais 05 15:00")


class CarryLastPrice(unittest.TestCase):
    """4 Dec 2026: an empty odds answer for a game priced earlier keeps the
    last priced copy (up to ODDS_CARRY_MAX), stamped with its own read time."""

    def fetcher(self, odds):
        def f(url):
            if "/games?" in url: return {"response": [GAMES[1]]}
            return {"response": odds}
        return f

    PRICED = [{"bookmakers": [{"name": "Bet365", "bets": [{"name": "Home/Away", "values": [
        {"value": "Home", "odd": "1.40"}, {"value": "Away", "odd": "2.90"}]}]}]}]

    def go(self, d, odds, age):
        for f in os.listdir(d):
            t = time.time() - age
            os.utime(os.path.join(d, f), (t, t))
        L = [leg("Castres Olympique", "Lyon", when="2026-12-05T15:00:00Z")]
        with mock.patch.dict(os.environ, {"API_FOOTBALL_KEY": "k"}):
            rep = {}; G.price_api_sports(L, {"2026-12-05"}, rep, cache_dir=d, now=NOW, fetch=self.fetcher(odds))
        return L[0], rep["apiSports"]

    def test_empty_answer_keeps_the_last_price(self):
        with tempfile.TemporaryDirectory() as d:
            self.go(d, self.PRICED, 0)
            l, r = self.go(d, [], 5 * 3600)              # past the odds TTL (far game: AS_ODDS_TTL_FAR): asked again, empty
            self.assertEqual((l.get("odds"), r.get("carried")), (1.4, 1))
            self.assertLess(l["pricedAt"], G.iso(datetime.now(timezone.utc) - timedelta(hours=2)))
            self.assertIn("carried 1", G.price_source_line("apiSports", r))

    def test_no_carry_past_the_limit(self):
        with tempfile.TemporaryDirectory() as d:
            self.go(d, self.PRICED, 0)
            l, r = self.go(d, [], G.ODDS_CARRY_MAX + 3600)
            self.assertNotIn("odds", l)
            self.assertNotIn("carried", r)

    def test_fresh_price_replaces_the_old(self):
        with tempfile.TemporaryDirectory() as d:
            self.go(d, self.PRICED, 0)
            new = [{"bookmakers": [{"name": "Bet365", "bets": [{"name": "Home/Away", "values": [
                {"value": "Home", "odd": "1.50"}, {"value": "Away", "odd": "2.60"}]}]}]}]
            l, _ = self.go(d, new, 5 * 3600)
            self.assertEqual(l["odds"], 1.5)

    def test_new_spellings(self):
        self.assertTrue(G.as_same("Newcastle Red Bulls", "Newcastle Falcons"))
        self.assertTrue(G.as_same("Stade Rochelais", "La Rochelle"))
        # 11 Dec 2026: The Odds API's and Pinnacle's "Hearts" (as_same and
        # pw_same price Card-reachable Scottish legs through it)
        self.assertTrue(G.as_same("Hearts", "Heart of Midlothian"))
        self.assertTrue(G.as_same("Hearts", "Heart Of Midlothian"))
        # 11 Dec 2026 (afternoon): API-Sports' Bayonne, and nothing else of Basque name
        self.assertTrue(G.as_same("Aviron Bayonnais", "Bayonne"))
        self.assertFalse(G.as_same("Aviron Bayonnais", "Ulster"))
        self.assertFalse(G.as_same("Bayonne", "Biarritz Olympique"))
        self.assertTrue(G.pw_same("Hearts", "Heart of Midlothian"))
        self.assertFalse(G.as_same("Hibernian", "Heart of Midlothian"))
        self.assertFalse(G.as_same("Newcastle Red Bulls", "Gloucester Rugby"))


class AllowanceSpent(unittest.TestCase):
    """4 Dec 2026 (evening): the rugby product's AS_DAY allowance was spent by
    the 19:41 UTC build, so every games call was skipped, read as "0 games",
    and all eleven 5 Dec rugby legs went back to estimates although their
    last priced copies were on disk. A spent allowance or a failed call now
    serves the last cached copy up to ODDS_CARRY_MAX old; Card-reachable legs
    spend the allowance first; a game 12h+ away re-reads its odds every
    AS_ODDS_TTL_FAR."""

    PRICED = CarryLastPrice.PRICED

    def fetcher(self, calls):
        def f(url):
            calls.append(url)
            if "/games?" in url: return {"response": GAMES}
            return {"response": self.PRICED}
        return f

    def age(self, d, secs):
        t = time.time() - secs
        for f in os.listdir(d):
            if f.startswith("apisports2-"): os.utime(os.path.join(d, f), (t, t))

    def go(self, d, L, calls, cap=None, now=NOW):
        with mock.patch.dict(os.environ, {"API_FOOTBALL_KEY": "k"}), \
             mock.patch.object(G, "AS_DAY", G.AS_DAY if cap is None else cap):
            rep = {}; G.price_api_sports(L, {"2026-12-05"}, rep, cache_dir=d, now=now, fetch=self.fetcher(calls))
        return rep["apiSports"]

    def castres(self):
        return leg("Castres Olympique", "Lyon", when="2026-12-05T15:00:00Z")

    def test_spent_allowance_serves_the_last_copy(self):
        with tempfile.TemporaryDirectory() as d:
            self.go(d, [self.castres()], [])
            self.age(d, 6 * 3600)                       # past both TTLs
            L, calls = [self.castres()], []
            r = self.go(d, L, calls, cap=0)
            self.assertEqual(calls, [])
            self.assertEqual(L[0].get("odds"), 1.4)
            self.assertGreaterEqual(r["skipped"], 1)
            self.assertEqual(r["carried"], 2)           # the games list and the odds
            self.assertIn("skipped", G.price_source_line("apiSports", r))

    def test_no_copy_past_the_carry_limit(self):
        with tempfile.TemporaryDirectory() as d:
            self.go(d, [self.castres()], [])
            self.age(d, G.ODDS_CARRY_MAX + 3600)
            L = [self.castres()]
            r = self.go(d, L, [], cap=0)
            self.assertNotIn("odds", L[0])
            self.assertEqual(r["noGame"][0]["why"], "notRead")
            self.assertIn("day not read", G.apisports_miss_line(r))

    def test_failed_call_serves_the_last_copy(self):
        with tempfile.TemporaryDirectory() as d:
            self.go(d, [self.castres()], [])
            self.age(d, 6 * 3600)
            L = [self.castres()]
            with mock.patch.dict(os.environ, {"API_FOOTBALL_KEY": "k"}):
                rep = {}; G.price_api_sports(L, {"2026-12-05"}, rep, cache_dir=d, now=NOW, fetch=lambda u: 1 / 0)
            self.assertEqual(L[0].get("odds"), 1.4)

    def test_card_reachable_legs_spend_first(self):
        with tempfile.TemporaryDirectory() as d:
            weak = leg("Pau", "Stade Francais", when="2026-12-05T10:00:00Z", p=0.40)   # earlier, not Card-reachable
            strong = leg("Toulouse", "Racing 92", when="2026-12-05T20:05:00Z", p=0.89)
            calls = []
            self.go(d, [weak, strong], calls, cap=2)       # one games call, one odds call
            self.assertEqual(strong.get("odds"), 1.4)
            self.assertNotIn("odds", weak)
            self.assertIn("game=1", calls[-1])

    def test_far_game_odds_kept_longer(self):
        with tempfile.TemporaryDirectory() as d:
            self.go(d, [self.castres()], [])            # 23h before the start
            self.age(d, 2 * 3600)                       # past AS_ODDS_TTL, inside the far TTL
            calls = []
            self.go(d, [self.castres()], calls)
            self.assertFalse([u for u in calls if "/odds?" in u])
            near = datetime(2026, 12, 5, 9, 0, tzinfo=timezone.utc)   # 6h out
            calls = []
            self.go(d, [self.castres()], calls, now=near)
            self.assertTrue([u for u in calls if "/odds?" in u])


if __name__ == "__main__":
    unittest.main()


class CopyAge(unittest.TestCase):
    """19 Dec 2026: on 18 Dec every build from 20:28 UTC skipped its
    API-Sports calls (the day's AS_DAY spent) and printed "no bookmaker lists
    it yet" for Card-reachable Top 14 and Premiership games off copies read
    hours before. A miss read from a copy this build did not fetch now says
    when that copy was read and whether the allowance kept it unread, and the
    "prices:" line names each product's calls against AS_DAY."""

    def fetch(self, url):
        if "/games?" in url:
            return {"response": [{"id": 7, "date": "2026-12-05T20:05:00+00:00",
                                  "teams": {"home": {"name": "Toulouse"}, "away": {"name": "Racing 92"}}}]}
        return {"response": []}                       # listed, no bookmaker yet

    def go(self, d, cap=None):
        with mock.patch.dict(os.environ, {"API_FOOTBALL_KEY": "k"}), \
             mock.patch.object(G, "AS_DAY", G.AS_DAY if cap is None else cap):
            rep = {}; G.price_api_sports([leg("Toulouse", "Racing 92")], {"2026-12-05"}, rep,
                                         cache_dir=d, now=NOW, fetch=self.fetch)
        return rep["apiSports"]

    def test_fresh_read_adds_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            r = self.go(d)
        m = r["noGame"][0]
        self.assertNotIn("readAt", m)
        self.assertIn("(no bookmaker lists it yet); near:", G.apisports_miss_line(r))
        self.assertIn("used rugby 2 of", G.price_source_line("apiSports", r))

    def test_spent_allowance_names_the_copy_time(self):
        with tempfile.TemporaryDirectory() as d:
            self.go(d)
            t = time.time() - 5 * 3600                 # past the far TTL
            for f in os.listdir(d):
                if f.startswith("apisports2-"): os.utime(os.path.join(d, f), (t, t))
            r = self.go(d, cap=0)
        m = r["noGame"][0]
        self.assertTrue(m["spent"])
        stamp = datetime.fromtimestamp(t, timezone.utc).strftime("%d %H:%M")
        self.assertIn(f"(no bookmaker lists it yet), copy read {stamp} UTC, allowance spent; near:",
                      G.apisports_miss_line(r))

    def test_cached_copy_names_its_time_without_spent(self):
        with tempfile.TemporaryDirectory() as d:
            self.go(d)
            r = self.go(d)                             # inside the TTL: served from disk
        m = r["noGame"][0]
        self.assertIn("readAt", m)
        self.assertFalse(m["spent"])
        self.assertNotIn("allowance spent", G.apisports_miss_line(r))
