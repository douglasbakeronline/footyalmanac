"""API-Sports legs no game matched, named in the report and the build log
(groupings._as_miss, apisports_miss_line; 4 Dec 2026). No network."""
import os, sys, tempfile, unittest
from datetime import datetime, timezone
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

    def test_matched_leg_is_not_a_miss(self):
        r = run([leg("Castres Olympique", "Lyon", when="2026-12-05T15:00:00Z")])
        self.assertNotIn("noGame", r)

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


if __name__ == "__main__":
    unittest.main()
