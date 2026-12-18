"""Pinnacle's miss reads kept to the leg's own sport (groupings._pw_sport_ids,
_pw_of_sport; 17 Dec 2026): the 11:39 UTC build named football Premierships
as the rugby Premiership's competition and Aberdeen v Celtic beside Boston
Celtics. No network."""
import os, sys, tempfile, unittest
from unittest import mock
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import groupings as G


def leg(sport, comp, home, away, when="2026-12-18T19:45:00Z", odds=None, p=0.81):
    l = {"sport": sport, "comp": comp, "home": home, "away": away, "pick": home,
         "event": f"{home} v {away}", "date": when[:10], "when": when, "pModel": p, "p": p}
    if odds: l["odds"] = odds
    return l


def ev(home, away, sid, league, starts="2026-12-18T19:45:00Z"):
    return {"home": home, "away": away, "starts": starts, "sport_id": sid, "league_name": league,
            "periods": {"num_0": {"money_line": {"home": 1.5, "away": 2.6}}}}


def run(L, events):
    with tempfile.TemporaryDirectory() as d, mock.patch.dict(os.environ, {"PINNWIRE_KEY": "k"}), \
            mock.patch.object(G, "card_reach_other", lambda l: True):
        rep = {}; G.price_pinnwire(L, set(), rep, cache_dir=d, fetch=lambda u: {"events": events})
    return rep["pinnwire"]


FEED = [
    ev("Dundee United", "Kilmarnock", 1, "Scotland - Premiership"),
    ev("Coleraine", "Bangor", 1, "Northern Ireland - Premiership"),
    ev("Aberdeen", "Celtic", 1, "Scotland - Premiership", starts="2026-12-19T12:00:00Z"),
    ev("Indiana Pacers", "Portland Trail Blazers", 3, "NBA"),
    ev("Philadelphia 76ers", "Dallas Mavericks", 3, "NBA"),
]


class SportIds(unittest.TestCase):
    def test_ids_read_from_board_games_either_order(self):
        L = [leg("football", "Premiership", "Kilmarnock", "Dundee United", odds=2.0),
             leg("nba", "NBA", "Indiana Pacers", "Portland Trail Blazers", odds=1.4),
             leg("rugby", "Premiership", "Newcastle Falcons", "Bath Rugby")]
        self.assertEqual(G._pw_sport_ids(L, FEED), {"football": "1", "nba": "3"})

    def test_ids_read_through_another_spelling_at_the_same_start(self):
        # 18 Dec 2026: Pinnacle's "Newcastle Red Bulls v Bath" is the board's
        # Newcastle Falcons v Bath Rugby (AS_SPELLINGS, same_any)
        feed = FEED + [ev("Newcastle Red Bulls", "Bath", 5, "Gallagher Premiership")]
        L = [leg("rugby", "Premiership", "Newcastle Falcons", "Bath Rugby")]
        self.assertEqual(G._pw_sport_ids(L, feed), {"rugby": "5"})

    def test_another_spelling_needs_the_start(self):
        # the same names a day away are another game, not this one
        feed = FEED + [ev("Newcastle Red Bulls", "Bath", 5, "Gallagher Premiership",
                          starts="2026-12-19T19:45:00Z")]
        L = [leg("rugby", "Premiership", "Newcastle Falcons", "Bath Rugby")]
        self.assertEqual(G._pw_sport_ids(L, feed), {})

    def test_urc_near_leaves_out_other_sports_once_rugby_is_read(self):
        feed = FEED + [ev("Newcastle Red Bulls", "Bath", 5, "Gallagher Premiership"),
                       ev("London Lions", "Manchester Basketball", 3, "British - SLB"),
                       ev("Stormers", "Lions", 5, "URC", starts="2026-12-20T15:00:00Z")]
        L = [leg("nba", "NBA", "Indiana Pacers", "Portland Trail Blazers", odds=1.4),
             leg("rugby", "Premiership", "Newcastle Falcons", "Bath Rugby"),
             leg("rugby", "URC", "Sharks", "Lions", when="2026-12-18T20:00:00Z")]
        m = next(x for x in run(L, feed)["noGame"] if x["event"] == "Sharks v Lions")
        self.assertEqual(m["near"], ["Stormers v Lions 20 15:00"])

    def test_rugby_competition_leaves_out_football(self):
        L = [leg("football", "Premiership", "Dundee United", "Kilmarnock", odds=2.0),
             leg("rugby", "Premiership", "Newcastle Falcons", "Bath Rugby")]
        r = run(L, FEED)
        m = r["noGame"][0]
        self.assertEqual((m["event"], m.get("inComp"), m.get("inCompN")), ("Newcastle Falcons v Bath Rugby", [], 0))
        self.assertEqual(r["sportIds"], {"football": "1"})

    def test_nba_near_leaves_out_football_and_keeps_its_league(self):
        L = [leg("football", "Premiership", "Dundee United", "Kilmarnock", odds=2.0),
             leg("nba", "NBA", "Indiana Pacers", "Portland Trail Blazers", odds=1.4),
             leg("nba", "NBA", "Boston Celtics", "Utah Jazz", when="2026-12-19T00:30:00Z")]
        m = run(L, FEED)["noGame"][0]
        self.assertEqual(m["near"], [])
        self.assertEqual(m["inCompN"], 2)

    def test_no_ids_read_changes_nothing(self):
        # nothing on the board matches the feed: every event may be named, as before
        L = [leg("rugby", "Premiership", "Newcastle Falcons", "Bath Rugby")]
        m = run(L, FEED)["noGame"][0]
        self.assertEqual(m["inCompN"], 3)

    def test_event_without_sport_field_kept(self):
        self.assertTrue(G._pw_of_sport({"home": "a"}, "rugby", {"football": "1"}))
        self.assertFalse(G._pw_of_sport({"sport_id": 1}, "rugby", {"football": "1"}))
        self.assertTrue(G._pw_of_sport({"sport_id": 7}, "rugby", {"football": "1"}))
        self.assertTrue(G._pw_of_sport({"sport_id": 1}, "rugby", {}))

    def test_line_names_the_ids(self):
        line = G.pinnwire_why_line({"missBy": {"rugby": {"noGame": 1}}, "eventSports": {"1": 684, "3": 234},
                                    "sportIds": {"football": "1", "nba": "3"}})
        self.assertIn("events by sport: 1 684, 3 234 (read as football 1, nba 3)", line)


if __name__ == "__main__":
    unittest.main()
