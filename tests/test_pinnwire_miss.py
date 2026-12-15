"""Pinnacle (PinnWire) and The Odds API reading the board's club renames
(AS_SPELLINGS), and the Card-reachable legs Pinnacle leaves unpriced named
with the events beside them (groupings._pw_miss, pinnwire_miss_line;
5 Dec 2026). No network."""
import os, sys, tempfile, unittest
from unittest import mock
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import groupings as G


def leg(home, away, when="2026-12-05T15:00:00Z", p=0.94, pick=None):
    return {"sport": "rugby", "comp": "Premiership", "home": home, "away": away, "pick": pick or home,
            "event": f"{home} v {away}", "date": when[:10], "when": when, "pModel": p, "p": p}


def ev(home, away, starts="2026-12-05T15:00:00Z", ml=None):
    return {"home": home, "away": away, "starts": starts,
            "periods": {"num_0": {"money_line": ml if ml is not None else {"home": 1.10, "away": 7.5}}}}


def run(L, events):
    with tempfile.TemporaryDirectory() as d, mock.patch.dict(os.environ, {"PINNWIRE_KEY": "k"}):
        rep = {}; G.price_pinnwire(L, set(), rep, cache_dir=d, fetch=lambda u: {"events": events})
    return rep["pinnwire"]


class PinnWireRenames(unittest.TestCase):
    def test_board_rename_prices(self):
        l = leg("Gloucester Rugby", "Newcastle Falcons")
        r = run([l], [ev("Gloucester", "Newcastle Red Bulls")])
        self.assertEqual((l.get("odds"), r["matched"]), (1.10, 1))
        self.assertNotIn("noGame", r)

    def test_rename_on_the_picked_side(self):
        l = leg("Montpellier Herault", "La Rochelle", pick="La Rochelle", p=0.78)
        run([l], [ev("Montpellier", "Stade Rochelais", ml={"home": 2.6, "away": 1.5})])
        self.assertEqual(l.get("odds"), 1.5)


    def test_pinnacle_only_spelling_prices(self):
        # 5 Dec 07:31 UTC build: "Stade Toulousain" (board and API-Sports) is
        # Pinnacle's "Toulouse"; the 89% leg went unpriced 6h out
        l = leg("Stade Toulousain", "Racing 92", when="2026-12-05T13:30:00Z", p=0.89)
        r = run([l], [ev("Toulouse", "Racing 92", starts="2026-12-05T13:30:00Z", ml={"home": 1.25, "away": 4.2})])
        self.assertEqual((l.get("odds"), l.get("opp"), r["matched"]), (1.25, 4.2, 1))
        self.assertNotIn("noGame", r)

    def test_pinnacle_spelling_still_needs_the_kickoff(self):
        l = leg("Stade Toulousain", "Racing 92", when="2026-12-05T13:30:00Z", p=0.89)
        r = run([l], [ev("Toulouse", "Racing 92", starts="2026-12-12T13:30:00Z")])
        self.assertIsNone(l.get("odds"))
        self.assertEqual(r["noGame"][0]["why"], "kickoff")

    def test_pinnacle_spelling_is_one_way(self):
        # the Pinnacle name stands only for its own board club
        self.assertFalse(G.pw_same("Toulouse", "Racing 92"))
        self.assertTrue(G.pw_same("Toulouse", "Stade Toulousain"))
        self.assertFalse(G.pw_same("Stade Toulousain", "Racing 92"))


class PinnWireMiss(unittest.TestCase):
    def test_unmatched_card_leg_named_with_events_beside_it(self):
        l = leg("Stade Montois", "Racing 92", when="2026-12-05T20:05:00Z", p=0.89)
        r = run([l], [ev("Mont-de-Marsan", "Racing 92", starts="2026-12-05T20:05:00Z"), ev("Castres", "Lyon")])
        self.assertEqual(r["noGameN"], 1)
        m = r["noGame"][0]
        self.assertEqual((m["event"], m["why"], m["near"]), ("Stade Montois v Racing 92", "noGame", ["Mont-de-Marsan v Racing 92 05 20:05"]))
        line = G.pinnwire_miss_line(r)
        self.assertEqual(line, "  pinnwire noGame: 1 Card-reachable: Premiership: Stade Montois v Racing 92 (89%; near: Mont-de-Marsan v Racing 92 05 20:05)")

    def test_kickoff_and_no_money_line_say_so(self):
        a = leg("Sale Sharks", "Exeter Chiefs", when="2026-12-06T15:00:00Z", p=0.70)
        b = leg("Bath", "Bristol", p=0.80)
        r = run([a, b], [ev("Sale Sharks", "Exeter Chiefs", starts="2026-12-06T23:00:00Z"),
                         ev("Bath", "Bristol", ml={})])
        why = {m["event"]: m["why"] for m in r["noGame"]}
        self.assertEqual(why, {"Sale Sharks v Exeter Chiefs": "kickoff", "Bath v Bristol": "noPrice"})
        self.assertIn("kick-off differs", G.pinnwire_miss_line(r))
        self.assertIn("listed, no money line", G.pinnwire_miss_line(r))

    def test_leg_under_the_card_floor_not_named(self):
        r = run([leg("Bath", "Bristol", p=0.30)], [])
        self.assertNotIn("noGame", r)
        self.assertIsNone(G.pinnwire_miss_line(r))

    def test_far_events_not_near(self):
        l = leg("Bath", "Bristol")
        r = run([l], [ev("Bath", "Leicester Tigers", starts="2026-12-20T15:00:00Z")])
        self.assertEqual(r["noGame"][0]["near"], [])
        self.assertIn("nothing sharing a name", G.pinnwire_miss_line(r))


class OddsApiRenames(unittest.TestCase):
    def test_odds_api_reads_board_rename(self):
        from datetime import datetime, timezone
        l = leg("Gloucester Rugby", "Newcastle Falcons")
        sports = [{"key": "rugbyunion_premiership", "title": "Premiership Rugby", "active": True}]
        slate = [{"home_team": "Gloucester", "away_team": "Newcastle Red Bulls", "commence_time": "2026-12-05T15:00:00Z",
                  "bookmakers": [{"title": "William Hill", "markets": [{"key": "h2h", "outcomes": [
                      {"name": "Gloucester", "price": 1.12}, {"name": "Newcastle Red Bulls", "price": 6.5}]}]}]}]
        def fetch(url): return (slate, 400) if "/odds?" in url else (sports, None)
        with tempfile.TemporaryDirectory() as d, mock.patch.dict(os.environ, {"ODDS_API_KEY": "k"}):
            rep = {}; G.price_odds_api([l], set(), rep, cache_dir=d, now=datetime(2026, 12, 4, 23, 0, tzinfo=timezone.utc), fetch=fetch)
        self.assertEqual((l.get("odds"), l.get("opp")), (1.12, 6.5))


if __name__ == "__main__":
    unittest.main()


class PinnWireWhy(unittest.TestCase):
    """7 Dec 2026: every leg Pinnacle leaves unpriced counted by sport and
    reason, its events by sport, and the shape of an event listed with no
    money line (groupings.pinnwire_why_line)."""

    def ncaab(self, home, away, when="2026-12-08T00:00:00Z"):
        return dict(leg(home, away, when=when, p=0.70), sport="ncaab", comp="NCAA")

    def test_every_sport_counted_not_only_card_legs(self):
        a = self.ncaab("Iowa Hawkeyes", "Indiana Hoosiers")
        b = self.ncaab("Duke Blue Devils", "Army Black Knights")
        c = leg("Bath", "Bristol", p=0.80)
        evs = [dict(ev("Iowa", "Indiana", starts="2026-12-08T00:00:00Z", ml={}), sport_name="Basketball"),
               dict(ev("Castres", "Lyon"), sport_name="Rugby Union")]
        r = run([a, b, c], evs)
        self.assertEqual(r["missBy"], {"ncaab": {"noPrice": 1, "noGame": 1}, "rugby": {"noGame": 1}})
        self.assertEqual(r["eventSports"], {"Basketball": 1, "Rugby Union": 1})
        self.assertEqual(r["noPriceShape"]["money_line"], [])
        line = G.pinnwire_why_line(r)
        self.assertTrue(line.startswith("  pinnwire misses: ncaab "))
        self.assertIn("no money line 1", line)
        self.assertIn("rugby not listed 1", line)
        self.assertIn("events by sport: Basketball 1, Rugby Union 1", line)
        self.assertIn('"num_0":["money_line"]', line)

    def test_changed_shape_named(self):
        a = self.ncaab("Iowa Hawkeyes", "Indiana Hoosiers")
        r = run([a], [{"home": "Iowa", "away": "Indiana", "starts": "2026-12-08T00:00:00Z",
                       "periods": {"0": {"moneyline": {"home": 1.4}}}}])
        self.assertEqual(r["noPriceShape"], {"event": ["away", "home", "periods", "starts"],
                                             "periods": ["0"], "num_0": [], "money_line": "NoneType"})
        self.assertIn("no sport field", G.pinnwire_why_line(r))

    def test_nothing_missed_no_line(self):
        l = leg("Gloucester Rugby", "Newcastle Falcons")
        r = run([l], [ev("Gloucester", "Newcastle Red Bulls")])
        self.assertNotIn("missBy", r)
        self.assertIsNone(G.pinnwire_why_line(r))
        self.assertIsNone(G.pinnwire_why_line("no key"))


class PinnWireSameTime(unittest.TestCase):
    """7 Dec 2026 (evening): a leg Pinnacle does not list by name is read
    against the events starting at the same time, whatever their names
    (`noGameAt`): the 17:08 UTC build left 80 college basketball legs "not
    listed" with 139 basketball events on the feed, so the line says whether
    those games are there under other names, past the feed's last start, or
    absent."""

    def ncaab(self, home, away, when):
        return dict(leg(home, away, when=when, p=0.70), sport="ncaab", comp="NCAA")

    def test_same_time_events_and_leagues_named(self):
        a = self.ncaab("Iowa Hawkeyes", "Indiana Hoosiers", "2026-12-08T00:00:00Z")
        evs = [dict(ev("Iowa St", "Indiana U", starts="2026-12-08T00:05:00Z"), league_name="NCAA"),
               dict(ev("Ajax", "PSV", starts="2026-12-08T00:00:00Z"), league_name="Eredivisie"),
               dict(ev("Kent", "Akron", starts="2026-12-08T03:00:00Z"), league_name="NCAA")]
        r = run([a], evs)
        at = r["noGameAt"]
        self.assertEqual(at["leagues"], {"NCAA": 1, "Eredivisie": 1})
        self.assertEqual(at["after"], 0)
        self.assertEqual(at["lastStart"], "2026-12-08T03:00")
        self.assertEqual(at["sample"][0]["event"], "Iowa Hawkeyes v Indiana Hoosiers")
        self.assertIn("Iowa St v Indiana U [NCAA]", at["sample"][0]["same"])
        line = G.pinnwire_why_line(r)
        self.assertIn("not listed, same start: NCAA 1, Eredivisie 1", line)
        self.assertIn("Iowa Hawkeyes v Indiana Hoosiers 08 00:00 = Iowa St v Indiana U [NCAA]", line)

    def test_legs_past_the_feeds_last_start_counted(self):
        a = self.ncaab("Iowa Hawkeyes", "Indiana Hoosiers", "2026-12-10T00:00:00Z")
        r = run([a], [dict(ev("Kent", "Akron", starts="2026-12-08T03:00:00Z"), league_name="NCAA")])
        at = r["noGameAt"]
        self.assertEqual((at["after"], at["leagues"]), (1, {}))
        self.assertIn("1 after the feed's last start 2026-12-08T03:00", G.pinnwire_why_line(r))

    def test_no_not_listed_no_field(self):
        l = leg("Bath", "Bristol", p=0.80)
        r = run([l], [ev("Bath", "Bristol", ml={})])
        self.assertNotIn("noGameAt", r)


class PinnWireCompetitionRead(unittest.TestCase):
    """8 Dec 2026: a Card-reachable leg Pinnacle lists under no name of its
    own is read against its competition's events on the feed (`inComp`), so
    the log tells a spelling from a tournament the feed does not carry; and
    the same-time sample takes one leg of each sport first."""

    def tennis(self, when="2026-12-09T13:00:00Z", p=0.76):
        return {"sport": "tennis", "comp": "Next Gen ATP Finals Group Stage", "players": ["Rei Sakamoto", "Moise Kouame"],
                "pick": "Rei Sakamoto", "event": "Rei Sakamoto v Moise Kouame", "date": when[:10], "when": when, "pModel": p, "p": p}

    def test_competition_on_the_feed_under_other_names(self):
        l = self.tennis()
        evs = [dict(ev("Sakamoto R", "Kouame M", starts="2026-12-09T13:00:00Z"), league_name="ATP Next Gen Finals - Jeddah"),
               dict(ev("Fonseca J", "Tien L", starts="2026-12-09T17:00:00Z"), league_name="ATP Next Gen Finals - Jeddah"),
               dict(ev("A Player", "B Player", starts="2026-12-09T13:00:00Z"), league_name="ITF Men Hamilton - R1")]
        r = run([l], evs)
        m = r["noGame"][0]
        self.assertEqual(m["near"], [])
        self.assertEqual(m["inCompN"], 2)
        self.assertEqual(m["inComp"][0], "Sakamoto R v Kouame M [ATP Next Gen Finals - Jeddah]")
        self.assertIn("nothing sharing a name; its competition: Sakamoto R v Kouame M [ATP Next Gen Finals - Jeddah], "
                      "Fonseca J v Tien L [ATP Next Gen Finals - Jeddah])", G.pinnwire_miss_line(r))

    def test_competition_not_on_the_feed(self):
        l = self.tennis()
        r = run([l], [dict(ev("A Player", "B Player", starts="2026-12-09T13:00:00Z"), league_name="ITF Men Hamilton - R1")])
        self.assertEqual((r["noGame"][0]["inComp"], r["noGame"][0]["inCompN"]), ([], 0))
        self.assertIn("nothing sharing a name; competition not on the feed)", G.pinnwire_miss_line(r))

    def test_generic_words_do_not_match(self):
        # "Group Stage", "ATP", "Finals" alone are not the competition
        self.assertEqual(G._pw_in_comp("ATP Finals Group Stage", [dict(ev("X", "Y"), league_name="WTA Finals Group Stage")], None), ([], 0))

    def test_far_events_left_out(self):
        l = self.tennis()
        r = run([l], [dict(ev("Sakamoto R", "Kouame M", starts="2026-12-20T13:00:00Z"), league_name="ATP Next Gen Finals")])
        self.assertEqual(r["noGame"][0]["inCompN"], 0)

    def test_leg_with_a_near_name_gets_no_competition_read(self):
        l = leg("Stade Montois", "Racing 92", when="2026-12-05T20:00:00Z", p=0.89)
        r = run([l], [dict(ev("Mont-de-Marsan", "Racing 92", starts="2026-12-05T20:05:00Z"), league_name="Pro D2")])
        self.assertNotIn("inComp", r["noGame"][0])

    def test_same_time_sample_takes_each_sport_first(self):
        evs = [dict(ev("Kent", "Akron", starts="2026-12-09T03:00:00Z"), league_name="NCAA")]
        L = [dict(leg(f"Home {i}", f"Away {i}", when=f"2026-12-08T2{i}:00:00Z", p=0.70), sport="ncaab", comp="NCAA") for i in range(5)]
        L.append(self.tennis(when="2026-12-09T01:00:00Z"))
        at = run(L, evs)["noGameAt"]
        self.assertEqual([m["sport"] for m in at["sample"]], ["ncaab", "tennis", "ncaab", "ncaab"])
        self.assertIn("; tennis Rei Sakamoto v Moise Kouame 09 01:00 = nothing", G.pinnwire_why_line(run(L, evs)))


class PinnWireSameTimeOrder(unittest.TestCase):
    """15 Dec 2026: the same-start sample names the closest-looking events
    first, not the first three in feed order (three ice hockey games had sat
    beside an NBA Card leg and a college leg on the 11:05 UTC build)."""

    def test_like_named_game_before_feed_order(self):
        l = dict(leg("UConn Huskies", "Delaware State Hornets", when="2026-12-16T00:00:00Z", p=0.95), sport="ncaab", comp="NCAA")
        at = "2026-12-16T00:00:00Z"
        evs = [dict(ev("Toronto Marlies", "Laval Rocket", starts=at), league_name="USA - American Hockey League"),
               dict(ev("Columbus Blue Jackets", "Carolina Hurricanes", starts=at), league_name="NHL"),
               dict(ev("New Jersey Devils", "New York Rangers", starts=at), league_name="NHL"),
               dict(ev("Kent State", "Akron", starts="2026-12-16T00:10:00Z"), league_name="NCAA"),
               dict(ev("Connecticut", "Delaware St", starts=at), league_name="NCAA")]
        same = run([l], evs)["noGameAt"]["sample"][0]["same"]
        self.assertEqual(same[0], "Connecticut v Delaware St [NCAA]")
        # then the competition's own league, before the hockey
        self.assertEqual(same[1], "Kent State v Akron [NCAA]")

    def test_league_of_the_competition_before_others(self):
        l = dict(leg("Boston Celtics", "Washington Wizards", when="2026-12-17T00:00:00Z", p=0.88), sport="nba", comp="NBA")
        at = "2026-12-17T00:00:00Z"
        evs = [dict(ev("Chicoutimi Sagueneens", "Quebec Remparts", starts=at), league_name="Canada - QMJHL"),
               dict(ev("Charlotte Hornets", "Miami Heat", starts=at), league_name="NBA")]
        same = run([l], evs)["noGameAt"]["sample"][0]["same"]
        self.assertEqual(same[0], "Charlotte Hornets v Miami Heat [NBA]")

    def test_common_words_do_not_count(self):
        self.assertEqual(G._pw_like({"home": "Kent State", "away": "Ohio State"}, ["Iowa State", "Penn State"], "NCAA", None, None)[0], 0)


class PinnWireCollegeSpelling(unittest.TestCase):
    def test_umkc_prices_kansas_city(self):
        # 8 Dec 2026 11:05 UTC build: "UMKC v Denver [NCAA]" at the board's 23:30 start
        l = dict(leg("Kansas City Roos", "Denver Pioneers", when="2026-12-08T23:30:00Z", p=0.775, pick="Denver Pioneers"),
                 sport="ncaab", comp="NCAA")
        r = run([l], [dict(ev("UMKC", "Denver", starts="2026-12-08T23:30:00Z", ml={"home": 3.1, "away": 1.38}), league_name="NCAA")])
        self.assertEqual((l.get("odds"), l.get("opp"), r["matched"]), (1.38, 3.1, 1))
        self.assertFalse(G.pw_same("UMKC", "Denver Pioneers"))
