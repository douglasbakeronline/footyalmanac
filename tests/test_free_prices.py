"""The free price sources (11 Nov 2026): Betfair Exchange (delayed key),
Matchbook and SportsGameOdds, each on a reply shaped like its API's, with no
network. Each fills only unpriced legs, labels its source, and is silent
without its keys."""
import json, os, shutil, sys, tempfile, unittest
from datetime import datetime, timezone
from unittest import mock

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import free_prices as FP
import groupings as G

NOW = datetime(2026, 11, 11, 9, tzinfo=timezone.utc)


def tennis(a="Alice Tubello", b="Tatjana Maria", pick="Tatjana Maria", **kw):
    l = {"sport": "tennis", "players": [a, b], "pick": pick, "event": f"{a} v {b}",
         "when": "2026-11-11T15:00:00Z", "date": "2026-11-11", "pModel": 0.63}
    l.update(kw); return l


def nba(home="Boston Celtics", away="Brooklyn Nets", pick="Boston Celtics", **kw):
    l = {"sport": "nba", "home": home, "away": away, "pick": pick, "event": f"{home} v {away}",
         "when": "2026-11-12T00:30:00Z", "date": "2026-11-11", "pModel": 0.8}
    l.update(kw); return l


class Base(unittest.TestCase):
    def setUp(self): self.dir = tempfile.mkdtemp()
    def tearDown(self): shutil.rmtree(self.dir)


class Betfair(Base):
    ENV = {"BETFAIR_APP_KEY": "k", "BETFAIR_USERNAME": "u", "BETFAIR_PASSWORD": "p"}

    def post(self, url, data, headers):
        self.calls.append(url)
        if "identitysso" in url: return {"status": "SUCCESS", "token": "T"}
        method = data[0]["method"]
        if method.endswith("listMarketCatalogue"):
            return [{"result": [{"marketId": "1.1", "marketStartTime": "2026-11-11T15:00:00.000Z",
                                 "runners": [{"selectionId": 11, "runnerName": "Alice Tubello"},
                                             {"selectionId": 12, "runnerName": "Tatjana Maria"}]},
                                {"marketId": "1.2", "marketStartTime": "2026-11-11T18:00:00.000Z",
                                 "runners": [{"selectionId": 21, "runnerName": "Someone Else"},
                                             {"selectionId": 22, "runnerName": "Another"}]}]}]
        return [{"result": [{"marketId": "1.1", "runners": [
            {"selectionId": 11, "status": "ACTIVE", "ex": {"availableToBack": [{"price": 2.9}]}},
            {"selectionId": 12, "status": "ACTIVE", "ex": {"availableToBack": [{"price": 1.52}]}}]}]}]

    def test_fills_an_unpriced_match_from_the_back_price(self):
        self.calls = []
        a, b = tennis(), tennis("X Y", "Z W", pick="X Y", odds=1.4)
        r = {}
        with mock.patch.dict(os.environ, self.ENV):
            FP.price_betfair([a, b], {"2026-11-11"}, r, cache_dir=self.dir, post=self.post)
        self.assertEqual((a["odds"], a["opp"], a["exchange"], a["bestBook"]), (1.52, 2.9, "betfair", "Betfair Exchange"))
        self.assertEqual(b["odds"], 1.4)                                    # a priced leg is left alone
        self.assertEqual(r["betfair"]["matched"], 1)
        # prices asked only for the market a wanted leg could match
        self.assertEqual(len(self.calls), 3)

    def test_silent_without_keys(self):
        r = {}
        with mock.patch.dict(os.environ, {}, clear=True):
            FP.price_betfair([tennis()], {"2026-11-11"}, r, cache_dir=self.dir, post=lambda *a: 1 / 0)
        self.assertEqual(r["betfair"], "no key")

    def test_a_failed_login_is_reported_not_raised(self):
        r = {}
        with mock.patch.dict(os.environ, self.ENV):
            FP.price_betfair([tennis()], {"2026-11-11"}, r, cache_dir=self.dir,
                             post=lambda u, d, h: {"status": "FAIL", "error": "INVALID_USERNAME_OR_PASSWORD"})
        self.assertIn("INVALID_USERNAME_OR_PASSWORD", r["betfair"]["error"])


class BetfairBlocked(Base):
    """6 Dec 2026: Betfair's login answered HTTP 403 (a location block on
    GitHub's runners) on every build from 11 Nov; a 403 pauses the source for
    BF_PAUSE_H instead of one refused login a build, as SportsGameOdds' 429
    does (5 Dec 2026)."""
    ENV = Betfair.ENV

    def refuse(self, url, data, headers):
        self.urls.append(url)
        raise RuntimeError("HTTP 403 Forbidden: <!DOCTYPE html>")

    def test_a_403_login_pauses(self):
        self.urls, r = [], {}
        with mock.patch.dict(os.environ, self.ENV):
            FP.price_betfair([tennis()], {"2026-11-11"}, r, cache_dir=self.dir, post=self.refuse, now=NOW)
        self.assertEqual(len(self.urls), 1)
        led = json.load(open(os.path.join(self.dir, "betfair-ledger.json")))
        self.assertEqual(led["pausedUntil"], "2026-11-12T09:00:00Z")
        self.assertEqual(r["betfair"]["paused"], "2026-11-12T09:00:00Z")
        self.assertIn("HTTP 403", r["betfair"]["error"])
        self.assertTrue(G.price_source_line("betfair", r["betfair"]).endswith("paused until 2026-11-12T09:00:00Z"))

    def test_no_login_while_paused_then_logs_in_again(self):
        with open(os.path.join(self.dir, "betfair-ledger.json"), "w") as f:
            json.dump({"pausedUntil": "2026-11-11T12:00:00Z"}, f)
        self.urls, r = [], {}
        with mock.patch.dict(os.environ, self.ENV):
            FP.price_betfair([tennis()], {"2026-11-11"}, r, cache_dir=self.dir, post=self.refuse, now=NOW)
        self.assertEqual(self.urls, [])
        self.assertEqual(r["betfair"]["paused"], "2026-11-11T12:00:00Z")
        self.assertNotIn("error", r["betfair"])
        later, r, a = datetime(2026, 11, 11, 13, tzinfo=timezone.utc), {}, tennis()
        ok = Betfair(); ok.calls = []
        with mock.patch.dict(os.environ, self.ENV):
            FP.price_betfair([a], {"2026-11-11"}, r, cache_dir=self.dir, post=ok.post, now=later)
        self.assertEqual(r["betfair"]["matched"], 1)
        self.assertNotIn("pausedUntil", json.load(open(os.path.join(self.dir, "betfair-ledger.json"))))

    def test_a_refused_password_does_not_pause(self):
        r = {}
        with mock.patch.dict(os.environ, self.ENV):
            FP.price_betfair([tennis()], {"2026-11-11"}, r, cache_dir=self.dir, now=NOW,
                             post=lambda u, d, h: {"status": "FAIL", "error": "INVALID_USERNAME_OR_PASSWORD"})
        self.assertNotIn("paused", r["betfair"])
        self.assertFalse(os.path.exists(os.path.join(self.dir, "betfair-ledger.json"))
                         and json.load(open(os.path.join(self.dir, "betfair-ledger.json"))).get("pausedUntil"))


class Matchbook(Base):
    def http(self, url, data=None, headers=None, method=None):
        if "security/session" in url: return {"session-token": "S"}
        if "lookups/sports" in url: return {"sports": [{"id": 9, "name": "Tennis"}]}
        return {"events": [{"start": "2026-11-11T15:00:00.000Z", "markets": [{"market-type": "money_line", "runners": [
            {"name": "Alice Tubello", "prices": [{"side": "back", "odds": 2.84}, {"side": "lay", "odds": 2.96}]},
            {"name": "Tatjana Maria", "prices": [{"side": "back", "odds": 1.53}]}]}]}]}

    def test_fills_from_the_back_side(self):
        a, r = tennis(), {}
        with mock.patch.dict(os.environ, {"MATCHBOOK_USERNAME": "u", "MATCHBOOK_PASSWORD": "p"}):
            FP.price_matchbook([a], {"2026-11-11"}, r, cache_dir=self.dir, http=self.http)
        self.assertEqual((a["odds"], a["opp"], a["exchange"]), (1.53, 2.84, "matchbook"))


class SportsGameOdds(Base):
    def reply(self, url):
        self.urls.append(url)
        return {"success": True, "data": [{
            "status": {"startsAt": "2026-11-12T00:30:00Z"},
            "teams": {"home": {"names": {"long": "Boston Celtics"}}, "away": {"names": {"long": "Brooklyn Nets"}}},
            "odds": {"points-home-game-ml-home": {"byBookmaker": {"draftkings": {"odds": "-400", "available": True},
                                                                   "williamhill": {"odds": "-380", "available": True}}},
                     "points-away-game-ml-away": {"byBookmaker": {"draftkings": {"odds": "+310"}}}}}]}

    def test_average_of_its_books_and_hill_kept_apart(self):
        self.urls = []
        a, r = nba(), {}
        with mock.patch.dict(os.environ, {"SGO_API_KEY": "k"}):
            FP.price_sgo([a], {"2026-11-11"}, r, cache_dir=self.dir, fetch=self.reply, now=NOW)
        self.assertAlmostEqual(a["odds"], round((1.25 + 1 + 100 / 380) / 2, 2))
        self.assertEqual(a["sgoBooks"], {"draftkings": 1.25, "williamhill": 1.26})
        self.assertNotIn("bookOdds", a)                 # not the UK Hill until shown to be
        self.assertEqual(a["opp"], 4.1)
        self.assertIn("leagueID=NBA", self.urls[0])
        self.assertEqual(r["sgo"]["monthObjects"], 1)

    def test_stops_at_the_monthly_allowance(self):
        with open(os.path.join(self.dir, "sgo-ledger.json"), "w") as f:
            json.dump({"month": "2026-11", "objects": FP.SGO_MONTH}, f)
        self.urls, r = [], {}
        with mock.patch.dict(os.environ, {"SGO_API_KEY": "k"}):
            FP.price_sgo([nba()], {"2026-11-11"}, r, cache_dir=self.dir, fetch=self.reply, now=NOW)
        self.assertEqual(self.urls, []); self.assertEqual(r["sgoSkipped"], ["NBA"])


class SgoConsensus(Base):
    def test_consensus_when_no_book_is_listed(self):
        r = {}
        reply = lambda u: {"data": [{"status": {"startsAt": "2026-11-12T00:30:00Z"},
            "teams": {"home": {"names": {"long": "Boston Celtics"}}, "away": {"names": {"long": "Brooklyn Nets"}}},
            "odds": {"points-home-game-ml-home": {"bookOdds": "-400", "bookOddsAvailable": True},
                     "points-away-game-ml-away": {"bookOdds": "+310", "bookOddsAvailable": True}}}]}
        a = nba()
        with mock.patch.dict(os.environ, {"SGO_API_KEY": "k"}):
            FP.price_sgo([a], {"2026-11-11"}, r, cache_dir=self.dir, fetch=reply, now=NOW)
        self.assertEqual((a["odds"], a["opp"], a["bestBook"]), (1.25, 4.1, "SportsGameOdds consensus"))
        self.assertEqual(r["sgo"]["matched"], 1)


class SgoDiagnostics(Base):
    def test_a_miss_leaves_a_sample_in_the_report(self):
        r = {}
        reply = lambda u: {"data": [{"teams": {"home": {"names": {"long": "Other Team"}}, "away": {"names": {"long": "Someone"}}},
                                      "status": {"startsAt": "2026-11-12T00:30:00Z"}, "odds": {}}]}
        with mock.patch.dict(os.environ, {"SGO_API_KEY": "k"}):
            FP.price_sgo([nba()], {"2026-11-11"}, r, cache_dir=self.dir, fetch=reply, now=NOW)
        self.assertEqual(r["sgo"]["matched"], 0)
        s = r["sgo"]["sample"]["NBA"]
        self.assertEqual(s["events"], 1); self.assertIn("Other Team", s["teams"]); self.assertEqual(s["leg"][0], ["Boston Celtics", "Brooklyn Nets"])


class SgoRateLimit(Base):
    """5 Dec 2026: SportsGameOdds answered every build with HTTP 429 from
    1 Dec; a refusal pauses the source for SGO_PAUSE_H instead of two failed
    calls a build, and the log says so."""
    def refuse(self, url):
        self.urls.append(url)
        raise RuntimeError('HTTP 429 Too Many Requests: {"success":false,"error":"Rate limit exceeded"}')

    def test_a_429_pauses_and_stops_the_other_leagues(self):
        self.urls, r = [], {}
        legs = [nba(), nba(home="Duke Blue Devils", away="Kansas Jayhawks", pick="Duke Blue Devils", sport="ncaab")]
        with mock.patch.dict(os.environ, {"SGO_API_KEY": "k"}):
            FP.price_sgo(legs, {"2026-11-11"}, r, cache_dir=self.dir, fetch=self.refuse, now=NOW)
        self.assertEqual(len(self.urls), 1)
        led = json.load(open(os.path.join(self.dir, "sgo-ledger.json")))
        self.assertEqual(led["pausedUntil"], "2026-11-12T09:00:00Z")
        self.assertEqual(r["sgo"]["paused"], "2026-11-12T09:00:00Z")
        self.assertEqual(len([e for e in r["errors"] if "429" in e]), 1)
        self.assertTrue(G.price_source_line("sgo", r["sgo"]).endswith("paused until 2026-11-12T09:00:00Z"))

    def test_no_call_while_paused_then_calls_again(self):
        with open(os.path.join(self.dir, "sgo-ledger.json"), "w") as f:
            json.dump({"month": "2026-11", "objects": 100, "pausedUntil": "2026-11-11T12:00:00Z"}, f)
        self.urls, r = [], {}
        with mock.patch.dict(os.environ, {"SGO_API_KEY": "k"}):
            FP.price_sgo([nba()], {"2026-11-11"}, r, cache_dir=self.dir, fetch=SportsGameOdds.reply.__get__(self), now=NOW)
        self.assertEqual(self.urls, [])
        self.assertEqual(r["sgo"]["paused"], "2026-11-11T12:00:00Z")
        self.assertNotIn("errors", r)
        # 6 Dec 2026: no call was made, so no stale sample of the cache is dumped
        self.assertNotIn("sample", r["sgo"])
        later, r = datetime(2026, 11, 11, 13, tzinfo=timezone.utc), {}
        a = nba()
        with mock.patch.dict(os.environ, {"SGO_API_KEY": "k"}):
            FP.price_sgo([a], {"2026-11-11"}, r, cache_dir=self.dir, fetch=SportsGameOdds.reply.__get__(self), now=later)
        self.assertEqual(len(self.urls), 1); self.assertEqual(r["sgo"]["matched"], 1)
        self.assertNotIn("pausedUntil", json.load(open(os.path.join(self.dir, "sgo-ledger.json"))))

    def test_a_pause_survives_the_month_turning(self):
        with open(os.path.join(self.dir, "sgo-ledger.json"), "w") as f:
            json.dump({"month": "2026-10", "objects": 100, "pausedUntil": "2026-11-11T12:00:00Z"}, f)
        self.urls, r = [], {}
        with mock.patch.dict(os.environ, {"SGO_API_KEY": "k"}):
            FP.price_sgo([nba()], {"2026-11-11"}, r, cache_dir=self.dir, fetch=SportsGameOdds.reply.__get__(self), now=NOW)
        self.assertEqual(self.urls, [])


class BoardPrice(unittest.TestCase):
    def test_exchange_marked_on_the_board(self):
        P = G.board_prices([dict(tennis(), odds=1.52, exchange="betfair", bestBook="Betfair Exchange")])
        self.assertEqual(P["tennis|alice tubello|tatjana maria"]["x"], "betfair")


class SgoDayShare(Base):
    """20 Dec 2026: the even daily share of SGO_MONTH was read against one
    build's spend, so every build that found its cache older than SGO_TTL
    spent a full share (NBA 33 objects, then college basketball 100): the
    December allowance was gone by 19 Dec and the Card's NBA legs for 21 and
    22 Dec had no price. The share is now a (UTC) day's, kept in the ledger, a
    call asks for no more objects than the day has left, and a sport the
    Card takes is asked first."""
    def reply(self, url):
        self.urls.append(url)
        n = int(url.split("limit=")[1].split("&")[0])
        return {"data": [{"status": {"startsAt": "2026-11-12T00:30:00Z"}, "teams": {}, "odds": {}}] * min(n, 30)}

    def go(self, legs, now=NOW):
        r = {}
        with mock.patch.dict(os.environ, {"SGO_API_KEY": "k"}):
            FP.price_sgo(legs, {"2026-11-11"}, r, cache_dir=self.dir, fetch=self.reply, now=now)
        return r

    def ledger(self): return json.load(open(os.path.join(self.dir, "sgo-ledger.json")))

    def test_a_card_sport_is_asked_first(self):
        self.urls = []
        college = [dict(nba(home=f"A{i}", away=f"B{i}", pick=f"A{i}"), sport="ncaab", list=True) for i in range(5)]
        self.go(college + [nba()])
        self.assertIn("leagueID=NBA", self.urls[0])

    def test_the_share_is_the_day_s_not_the_build_s(self):
        self.urls = []
        share = FP.SGO_MONTH / 20       # 11 Nov: 20 days left in November
        day = {"month": "2026-11", "objects": 500, "days": {"2026-11-11": int(share)}}
        with open(os.path.join(self.dir, "sgo-ledger.json"), "w") as f: json.dump(day, f)
        r = self.go([nba()])
        self.assertEqual(self.urls, []); self.assertEqual(r["sgoSkipped"], ["NBA"])

    def test_a_call_asks_for_what_the_day_has_left(self):
        self.urls = []
        with open(os.path.join(self.dir, "sgo-ledger.json"), "w") as f:
            json.dump({"month": "2026-11", "objects": 400, "days": {"2026-11-11": 90}}, f)
        self.go([nba()])
        # (2400 - (400 - 90)) / 20 days = 104.5 for the day, 90 spent
        self.assertIn("limit=14&", self.urls[0])
        L = self.ledger()
        self.assertEqual((L["objects"], L["days"]["2026-11-11"]), (414, 104))

    def test_a_new_day_starts_its_own_share(self):
        self.urls = []
        with open(os.path.join(self.dir, "sgo-ledger.json"), "w") as f:
            json.dump({"month": "2026-11", "objects": 400, "days": {"2026-11-10": 300}}, f)
        self.go([nba()])
        self.assertIn("limit=100&", self.urls[0])
        self.assertEqual(sorted(self.ledger()["days"]), ["2026-11-11"])


if __name__ == "__main__":
    unittest.main()
