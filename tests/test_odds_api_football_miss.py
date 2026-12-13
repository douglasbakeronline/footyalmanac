"""A Card leg The Odds API's football slate left unpriced is named with why
(12 Dec 2026, groupings._oaf_miss): the 12 Dec 16:05 UTC build bought
soccer_spl for Celtic v Hibernian (74%, 23h out) and printed only "matched 0"."""
import os, sys, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import groupings as G
import test_odds_api_football as F
from test_odds_api_football import NOW, event, leg


class MissNamed(unittest.TestCase):
    setUp, tearDown = F.FootballFallback.setUp, F.FootballFallback.tearDown
    fetch, run_ = F.FootballFallback.fetch, F.FootballFallback.run_

    def miss(self, l):
        r = self.run_([l]); return r["oddsApiFootball"].get("noGame") or [], r

    def test_not_listed(self):
        self.events = [event("Barnsley", "Reading", [("Bet365", 1.9)])]
        ms, r = self.miss(leg())
        self.assertEqual([m["why"] for m in ms], ["notListed"])
        self.assertEqual(ms[0]["key"], "soccer_england_league1")
        self.assertEqual(ms[0]["events"], 1)
        self.assertEqual(ms[0]["near"], ["Barnsley v Reading 01 19:45"])   # same start, no shared name
        line = G.oaf_miss_line(r["oddsApiFootball"])
        self.assertIn("Odds API football noGame: League One (England): Leyton Orient v Peterborough United (61%", line)

    def test_one_name_is_a_spelling_lead(self):
        self.events = [event("Leyton Orient", "Posh", [("Bet365", 1.9)])]
        ms, _ = self.miss(leg())
        self.assertEqual(ms[0]["why"], "oneName")
        self.assertEqual(ms[0]["near"], ["Leyton Orient v Posh 01 19:45"])

    def test_club_on_another_day_is_not_a_spelling(self):
        # 13 Dec 2026: Celtic v Hibernian read "oneName" beside Hibernian v St
        # Johnstone on the 19th, the club's next fixture, not a spelling
        self.events = [event("Peterborough United", "Barnsley", [("Bet365", 1.9)], when="2026-12-06T15:00:00Z")]
        ms, r = self.miss(leg())
        self.assertEqual(ms[0]["why"], "notListed")
        self.assertEqual(ms[0]["near"], ["Peterborough United v Barnsley 06 15:00"])   # still named

    def test_one_name_inside_the_window_still_counts(self):
        self.events = [event("Peterborough United", "Barnsley", [("Bet365", 1.9)], when="2026-12-06T15:00:00Z"),
                       event("Leyton Orient", "Posh", [("Bet365", 1.9)], when="2026-12-01T22:00:00Z")]
        ms, _ = self.miss(leg())
        self.assertEqual(ms[0]["why"], "oneName")

    def test_untimed_leg_reads_the_day_window(self):
        far = [event("Leyton Orient", "Posh", [("Bet365", 1.9)], when="2026-12-09T15:00:00Z")]
        near = [event("Leyton Orient", "Posh", [("Bet365", 1.9)], when="2026-12-03T15:00:00Z")]
        l = leg(when=None)
        self.assertEqual(G._oaf_miss(l, far, None, "k", False)["why"], "notListed")
        self.assertEqual(G._oaf_miss(l, near, None, "k", False)["why"], "oneName")

    def test_kickoff(self):
        self.events = [event("Leyton Orient", "Peterborough United", [("Bet365", 1.66)], when="2026-12-05T15:00:00Z")]
        ms, _ = self.miss(leg())
        self.assertEqual(ms[0]["why"], "kickoff")

    def test_matched_with_no_price_for_the_pick(self):
        self.events = [{"home_team": "Leyton Orient", "away_team": "Peterborough United",
                        "commence_time": "2026-12-01T19:45:00Z", "bookmakers": []}]
        l = leg(); ms, _ = self.miss(l)
        self.assertEqual(ms[0]["why"], "noPrice"); self.assertNotIn("odds", l)

    def test_priced_leg_is_not_named(self):
        ms, r = self.miss(leg())
        self.assertEqual(ms, []); self.assertIsNone(G.oaf_miss_line(r["oddsApiFootball"]))

    def test_only_on_the_football_pass(self):
        self.events = []
        r = {}
        G.price_odds_api([leg(sport="rugby", players=None)], {"2026-12-01"}, r, cache_dir=self.dir, fetch=self.fetch, now=NOW)
        self.assertNotIn("noGame", r.get("oddsApi") if isinstance(r.get("oddsApi"), dict) else {})

    def test_line_is_none_without_misses(self):
        self.assertIsNone(G.oaf_miss_line("no legs")); self.assertIsNone(G.oaf_miss_line({"matched": 0}))


if __name__ == "__main__":
    unittest.main()
