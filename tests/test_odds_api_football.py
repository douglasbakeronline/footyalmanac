"""The Odds API as the football fallback for Card legs (1 Dec 2026): only a
Card-reachable football leg still unpriced after every other source, starting
within CARD_UNPRICED_NEAR_H, in a league with a known soccer key, one credit a
league slate. Prices never feed a model."""
import json, os, shutil, sys, tempfile, unittest
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import groupings as G

NOW = datetime(2026, 12, 1, 11, tzinfo=timezone.utc)
SPORTS = [{"key": "soccer_england_league1", "title": "League 1", "active": True},
          {"key": "soccer_epl", "title": "EPL", "active": True},
          {"key": "basketball_nba", "title": "NBA", "active": True}]


def leg(home="Leyton Orient", away="Peterborough United", **kw):
    l = {"sport": "football", "code": "en.3", "comp": "League One", "country": "England",
         "home": home, "away": away, "pick": home, "side": "h", "event": f"{home} v {away}",
         "when": "2026-12-01T19:45:00Z", "date": "2026-12-01", "pModel": 0.61, "why": None}
    l.update(kw); return l


def event(home, away, books, when="2026-12-01T19:45:00Z"):
    return {"home_team": home, "away_team": away, "commence_time": when,
            "bookmakers": [{"title": t, "markets": [{"key": "h2h", "outcomes": [
                {"name": home, "price": p}, {"name": "Draw", "price": 3.9}, {"name": away, "price": 5.5}]}]}
                for t, p in books]}


class FootballFallback(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(); self.calls = []
        os.environ["ODDS_API_KEY"] = "test"
        self.events = [event("Leyton Orient", "Peterborough United", [("William Hill", 1.62), ("Bet365", 1.66)])]

    def tearDown(self):
        shutil.rmtree(self.dir); os.environ.pop("ODDS_API_KEY", None)

    def fetch(self, url):
        self.calls.append(url)
        if "/odds?" not in url: return SPORTS, None
        return (self.events if "soccer_england_league1" in url else []), 300

    def run_(self, L):
        r = {}
        G.price_odds_api(L, {"2026-12-01"}, r, cache_dir=self.dir, fetch=self.fetch, now=NOW, football=True)
        return r

    def test_prices_a_near_card_leg_with_opposition_and_draw(self):
        l = leg(); r = self.run_([l])
        self.assertEqual(l["odds"], 1.64)
        self.assertEqual(l["bookOdds"], {"William Hill": 1.62, "Bet365": 1.66})
        self.assertEqual((l["opp"], l["draw"]), (5.5, 3.9))
        self.assertTrue(l["src"].startswith("The Odds API"))
        self.assertEqual(r["oddsApiFootball"]["matched"], 1)
        self.assertEqual(sum("/odds?" in u for u in self.calls), 1)

    def test_leaves_legs_it_should_not_spend_on(self):
        far = leg("Stevenage", "Wigan Athletic", when="2026-12-03T19:45:00Z", date="2026-12-03")   # 56h out
        started = leg("Barnsley", "Reading", when="2026-12-01T10:00:00Z")
        weak = leg("Burton Albion", "Exeter City", pModel=0.55)                                   # under CARD_FAIR_MIN
        wider = leg("Some FC", "Other FC", code="af.999")                                         # not a core league
        blind = leg("Wycombe", "Bolton", why="promoted")                                          # a blind spot
        priced = leg("Mansfield", "Port Vale", odds=1.7)
        r = self.run_([far, started, weak, wider, blind, priced])
        self.assertEqual(r["oddsApiFootball"], "no legs")
        self.assertFalse(any("/odds?" in u for u in self.calls))
        self.assertTrue(all("ukChecked" not in x for x in (far, started, weak, wider, blind)))

    def test_league_with_no_key_costs_nothing(self):
        l = leg("Buxton", "Oxford City", code="en.6n")
        r = self.run_([l])
        self.assertEqual(sum("/odds?" in u for u in self.calls), 0)
        self.assertNotIn("odds", l)
        self.assertEqual(r["oddsApiFootball"]["noKey"], ["football League One (England)"])

    def test_wrong_kickoff_is_not_matched(self):
        self.events = [event("Leyton Orient", "Peterborough United", [("Bet365", 1.66)], when="2026-12-05T15:00:00Z")]
        l = leg(); self.run_([l])
        self.assertNotIn("odds", l)
        self.assertTrue(l["ukChecked"])

    def test_respects_the_day_cap(self):
        with open(os.path.join(self.dir, "oddsapi-ledger.json"), "w") as f:
            json.dump({"month": "2026-12", "used": 15, "days": {"2026-12-01": G.ODDS_API_DAY}, "left": 400}, f)
        l = leg(); r = self.run_([l])
        self.assertEqual(r["oddsApiFootball"]["skipped"], ["soccer_england_league1"])
        self.assertNotIn("odds", l)

    def test_every_key_is_a_core_league(self):
        for code, key in G.ODDS_API_FOOTBALL.items():
            self.assertTrue(G.core_league(code), code)
            self.assertTrue(key.startswith("soccer_"), key)

    def test_default_pass_still_skips_football(self):
        l = leg(); r = {}
        G.price_odds_api([l], {"2026-12-01"}, r, cache_dir=self.dir, fetch=self.fetch, now=NOW)
        self.assertEqual(r["oddsApi"], "no legs")
        self.assertNotIn("odds", l)

    # 1 Dec 2026 (evening): a La Liga, Süper Lig or Brazil leg has no kick-off
    # once API-Football's cached day files run out (the lapse), so it was never
    # asked for and the Card refused it for want of a start time
    def test_untimed_leg_near_its_date_is_priced_and_timed(self):
        self.events = [event("Leyton Orient", "Peterborough United", [("Bet365", 1.66)], when="2026-12-02T20:00:00Z")]
        l = leg(when=None, date="2026-12-02"); r = self.run_([l])
        self.assertEqual(l["odds"], 1.66)
        self.assertEqual((l["when"], l["whenSrc"]), ("2026-12-02T20:00:00Z", "The Odds API"))
        self.assertEqual(r["oddsApiFootball"]["timed"], ["Leyton Orient v Peterborough United"])

    def test_untimed_leg_far_from_today_is_not_asked(self):
        l = leg(when=None, date="2026-12-06"); r = self.run_([l])
        self.assertEqual(r["oddsApiFootball"], "no legs")
        self.assertFalse(any("/odds?" in u for u in self.calls))

    def test_untimed_leg_matches_only_near_its_board_date(self):
        self.events = [event("Leyton Orient", "Peterborough United", [("Bet365", 1.66)], when="2026-12-08T20:00:00Z")]
        l = leg(when=None, date="2026-12-02"); self.run_([l])
        self.assertNotIn("odds", l); self.assertNotIn("when", {k for k, v in l.items() if v})

    def test_untimed_leg_already_under_way_is_left(self):
        self.events = [event("Leyton Orient", "Peterborough United", [("Bet365", 1.66)], when="2026-12-01T10:30:00Z")]
        l = leg(when=None, date="2026-12-01"); self.run_([l])
        self.assertNotIn("odds", l); self.assertIsNone(l["when"])

    def test_untimed_leg_priced_elsewhere_takes_only_the_kickoff(self):
        self.events = [event("Leyton Orient", "Peterborough United", [("Bet365", 1.66)], when="2026-12-02T20:00:00Z")]
        l = leg(when=None, date="2026-12-02", odds=1.70, src="football-data.co.uk"); r = self.run_([l])
        self.assertEqual((l["odds"], l["src"]), (1.70, "football-data.co.uk"))
        self.assertEqual((l["when"], l["whenSrc"]), ("2026-12-02T20:00:00Z", "The Odds API"))
        self.assertEqual(r["oddsApiFootball"]["matched"], 0)

    def test_a_timed_leg_keeps_its_own_kickoff(self):
        l = leg(); self.run_([l])
        self.assertEqual(l["when"], "2026-12-01T19:45:00Z"); self.assertNotIn("whenSrc", l)

    # 1 Dec 2026 (night): 70 of the 109 core leagues had no key, so a lapse
    # left their Card legs bare (Always Ready v Blooming, Bolivia, 65%). An
    # unmapped league now tries an unmapped soccer key named for its country.
    def country_sports(self, *keys):
        global SPORTS
        self._sports = SPORTS
        SPORTS = SPORTS + [{"key": k, "title": k, "active": True} for k in keys]

    def tearDown_sports(self):
        global SPORTS
        SPORTS = self._sports

    def test_unmapped_league_tries_its_countrys_unmapped_key(self):
        self.country_sports("soccer_bolivia_primera", "soccer_peru_primera_division")
        try:
            self.events = [event("Always Ready", "Blooming", [("Bet365", 1.55)])]
            orig = self.fetch
            # 10 Dec 2026: a country key is a guess, read first from its free event list
            self.fetch = lambda url: (self.calls.append(url),
                                      (self.events if "soccer_bolivia_primera" in url else [], 300) if "/events?" in url
                                      else (SPORTS, None) if "/odds?" not in url
                                      else (self.events if "soccer_bolivia_primera" in url else [], 300))[1]
            l = leg("Always Ready", "Blooming", code="bo.1", comp="División Profesional", country="Bolivia")
            r = self.run_([l])
            self.assertEqual(l["odds"], 1.55)
            odds_calls = [u for u in self.calls if "/odds?" in u]
            self.assertEqual(len(odds_calls), 1); self.assertIn("soccer_bolivia_primera", odds_calls[0])
            self.assertEqual(r["oddsApiFootball"]["countryKeys"], ["bo.1 soccer_bolivia_primera"])
            self.assertEqual(sum("/events?" in u for u in self.calls), 1)   # read free before the credit
            self.fetch = orig
        finally:
            self.tearDown_sports()

    def test_country_key_never_a_mapped_league_cup_or_outright(self):
        act = [{"key": k, "active": True} for k in
               ("soccer_netherlands_eredivisie", "soccer_netherlands_knvb_cup", "soccer_england_efl_cup",
                "soccer_fa_cup", "soccer_czech_republic_first_league", "soccer_uefa_champs_league_women")]
        act.append({"key": "soccer_netherlands_eerste_divisie_winner", "active": True, "has_outrights": True})
        self.assertEqual(G._odds_keys(leg(code="nl.2", country="Netherlands"), act), [])
        self.assertEqual(G._odds_keys(leg(code="en.6n", country="England"), act), [])
        self.assertEqual(G._odds_keys(leg(code="cze.1", country="Czechia"), act), ["soccer_czech_republic_first_league"])
        self.assertEqual(G._odds_keys(leg(code="en.w1", country="England"), act), [])

    def test_mapped_league_does_not_widen(self):
        act = [{"key": "soccer_england_league1", "active": True}, {"key": "soccer_england_national_league", "active": True}]
        self.assertEqual(G._odds_keys(leg(), act), ["soccer_england_league1"])
        self.assertEqual(G._odds_keys(leg(code="en.5", country="England"), act), ["soccer_england_national_league"])

    def test_unmapped_soccer_keys_are_listed(self):
        self.country_sports("soccer_bolivia_primera")
        try:
            r = self.run_([leg()])
            self.assertEqual(r["oddsApiFootball"]["soccerKeys"], ["soccer_bolivia_primera"])
        finally:
            self.tearDown_sports()


if __name__ == "__main__":
    unittest.main()
