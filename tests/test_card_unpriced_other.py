"""Card-reachable legs of the other sports left unpriced (groupings.card_unpriced_other,
3 Dec 2026), and the price summary's ESPN line. No network. Standard library only."""
import os, sys, unittest
from datetime import datetime, timedelta, timezone
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import groupings as G

NOW = datetime(2026, 12, 4, 12, 0, tzinfo=timezone.utc)


def leg(sport, p, hours, **kw):
    w = (NOW + timedelta(hours=hours)).strftime("%Y-%m-%dT%H:%M:%SZ")
    l = {"sport": sport, "pModel": p, "when": w, "date": w[:10], "home": "Home " + sport, "away": "Away", "pick": "Home " + sport,
         "comp": "Top 14" if sport == "rugby" else "Quito Open"}
    l.update(kw); return l


class CardUnpricedOther(unittest.TestCase):
    def test_reach_reads_each_sports_floor(self):
        self.assertTrue(G.card_reach_other(leg("rugby", 0.62, 5)))
        self.assertFalse(G.card_reach_other(leg("rugby", 0.58, 5)))
        self.assertFalse(G.card_reach_other(leg("tennis", G.CARD_SPORT_MIN["tennis"] - 0.01, 5)))
        self.assertTrue(G.card_reach_other(leg("tennis", G.CARD_SPORT_MIN["tennis"], 5)))
        self.assertFalse(G.card_reach_other(leg("ncaab", 0.9, 5)))      # off the Card
        self.assertFalse(G.card_reach_other(leg("football", 0.9, 5)))   # card_reach's job

    def test_counts_unpriced_unstarted_reachable_legs(self):
        L = [leg("rugby", 0.9, 5, ukChecked=True), leg("rugby", 0.7, 50), leg("tennis", 0.8, 2),
             leg("tennis", 0.8, -1),                # started
             leg("nba", 0.8, 3, odds=1.25),         # priced
             leg("ncaab", 0.9, 3), leg("rugby", 0.5, 3)]
        r = G.card_unpriced_other(L, NOW)
        self.assertEqual(r["cardUnpriced"], 3)
        self.assertEqual(r["near"], 2)
        self.assertEqual(r["bySport"], {"rugby": 2, "tennis": 1})
        self.assertEqual([m["sport"] for m in r["legs"]], ["tennis", "rugby", "rugby"])   # by start
        self.assertTrue(r["legs"][1]["uk"]); self.assertFalse(r["legs"][0]["uk"])
        self.assertEqual(r["legs"][1]["hours"], 5.0)
        self.assertEqual(len(G.card_unpriced_other(L, NOW, keep=1)["legs"]), 1)

    def test_tennis_players_name_the_event(self):
        l = leg("tennis", 0.8, 2, players=["Laura Pigossi", "Tatjana Maria"])
        self.assertEqual(G.card_unpriced_other([l], NOW)["legs"][0]["event"], "Laura Pigossi v Tatjana Maria")


class PriceSourceLine(unittest.TestCase):
    def test_espn_per_sport_report_prints_counts(self):
        r = {"nba": {"matched": 9, "legs": 10}, "ncaab": {"matched": 40, "legs": 53}}
        self.assertEqual(G.price_source_line("espn", r), "espn: nba 9/10, ncaab 40/53")

    def test_flat_report_and_events(self):
        self.assertEqual(G.price_source_line("pinnwire", {"calls": 0, "events": 0, "legs": 165, "matched": 0}),
                         "pinnwire: matched 0, legs 165, calls 0, events 0")
        self.assertEqual(G.price_source_line("matchbook", "no key"), "matchbook: no key")
        self.assertIsNone(G.price_source_line("x", None))


if __name__ == "__main__":
    unittest.main()
