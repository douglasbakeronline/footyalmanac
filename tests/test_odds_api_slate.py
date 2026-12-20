"""What an Odds API slate held for the legs it left unpriced (20 Dec 2026):
groupings.odds_api_slate, odds_api_slate_line, a leg's ukSlate and the
"Card unpriced, other sports" wording. No network. Standard library only."""
import os, sys, tempfile, unittest
from datetime import datetime, timezone
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import groupings as G

NOW = datetime(2026, 12, 20, 1, 0, tzinfo=timezone.utc)
SPORTS = [{"key": "basketball_nba", "title": "NBA", "active": True}]


def ev(h, a, when, price=None):
    e = {"home_team": h, "away_team": a, "commence_time": when, "bookmakers": []}
    if price:
        e["bookmakers"] = [{"title": "William Hill", "markets": [{"key": "h2h", "outcomes": [
            {"name": h, "price": price}, {"name": a, "price": 3.0}]}]}]
    return e


SLATE = [ev("Dallas Mavericks", "Chicago Bulls", "2026-12-20T01:30:00Z", 1.5),
         ev("Toronto Raptors", "Houston Rockets", "2026-12-20T20:30:00Z")]


def nba(h, a, when):
    return {"sport": "nba", "home": h, "away": a, "pick": h, "when": when, "date": when[:10],
            "pModel": 0.7, "comp": "NBA"}


class Slate(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(); os.environ["ODDS_API_KEY"] = "test"

    def tearDown(self):
        os.environ.pop("ODDS_API_KEY", None)

    def fetch(self, url):
        if "/odds?" not in url: return SPORTS, None
        return SLATE, 400

    def run_(self, L):
        r = {}
        G.price_odds_api(L, {"2026-12-20"}, r, cache_dir=self.dir, fetch=self.fetch, now=NOW)
        return r["oddsApi"]

    def test_slate_summary(self):
        s = G.odds_api_slate(SLATE)
        self.assertEqual((s["games"], s["priced"]), (2, 1))
        self.assertEqual(s["pricedTo"], "2026-12-20T01:30:00Z")
        self.assertEqual(G.odds_api_slate([]), {"games": 0, "priced": 0})

    def test_each_leg_says_how_it_stood(self):
        a = nba("Dallas Mavericks", "Chicago Bulls", "2026-12-20T01:30:00Z")
        b = nba("Toronto Raptors", "Houston Rockets", "2026-12-20T20:30:00Z")
        c = nba("Miami Heat", "Sacramento Kings", "2026-12-20T23:00:00Z")
        rep = self.run_([a, b, c])
        self.assertEqual(a["odds"], 1.5); self.assertEqual(a["ukSlate"], "listed")
        self.assertEqual(b["ukSlate"], "noPrice"); self.assertNotIn("odds", b)
        self.assertEqual(c["ukSlate"], "notListed")
        self.assertEqual(rep["slates"]["basketball_nba"]["priced"], 1)
        line = G.odds_api_slate_line(rep)
        self.assertIn("basketball_nba 1 of 2 priced to 12-20 01:30", line)

    def test_card_unpriced_names_the_slate_standing(self):
        b = nba("Toronto Raptors", "Houston Rockets", "2026-12-20T20:30:00Z")
        self.run_([b])
        m = G.card_unpriced_other([b], NOW)["legs"][0]
        self.assertTrue(m["uk"]); self.assertEqual(m["ukSlate"], "noPrice")
        self.assertEqual(G.UK_SLATE_WORDS[m["ukSlate"]], ": listed, no price yet")

    def test_line_is_none_without_slates(self):
        self.assertIsNone(G.odds_api_slate_line("no key"))
        self.assertIsNone(G.odds_api_slate_line({"calls": 0}))


if __name__ == "__main__":
    unittest.main()
