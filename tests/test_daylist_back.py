"""The days behind (3 Dec 2026, Douglas: "I want to be able to search previous
days of all sports ... with every sport tab"): daylist.back_days keeps every
started game of each of the last n UK days with its result from the full
graded files, back_index tallies them by sport for the day ribbon, and
write_back writes one days/<day>.js a day, which index.html's loadDay fetches."""
import json, os, tempfile, unittest
from datetime import datetime, timezone
from pathlib import Path
import daylist

ROOT = Path(__file__).resolve().parent.parent


def game(gid, when, home, away, sport="nba", **kw):
    return dict({"id": gid, "sport": sport, "label": sport.upper(), "when": when, "home": home, "away": away,
                 "pick": home, "pHome": 0.7, "confidence": 0.7, "tier": "Strong",
                 "published": "2026-11-01T10:00:00Z"}, **kw)


def site(here):
    """Three NBA days and one football fixture, graded only in the full files."""
    os.makedirs(os.path.join(here, "predictions-sports"))
    os.makedirs(os.path.join(here, "predictions"))
    days = {"2026-11-02": [game("1", "2026-11-02T19:00Z", "Spurs", "Clippers")],
            "2026-11-10": [game("2", "2026-11-10T19:00Z", "Heat", "Nets"), game("3", "2026-11-10T20:00Z", "Bulls", "Jazz")],
            "2026-11-20": [game("4", "2026-11-20T19:00Z", "Lakers", "Suns"), game("5", "2026-11-21T19:00Z", "Kings", "Magic")]}
    for d, gs in days.items():
        json.dump(gs, open(os.path.join(here, "predictions-sports", d + ".json"), "w"))
    fb = {"league": "en.1", "date": "2026-11-10", "home": "Arsenal", "away": "Fulham", "kickoff": "2026-11-10T15:00:00Z",
          "p": {"h": 0.7, "d": 0.2, "a": 0.1}, "confidence": 0.7, "published": "2026-11-09T10:00:00Z"}
    json.dump([fb], open(os.path.join(here, "predictions", "2026-11-09.json"), "w"))
    json.dump({"graded": [{"league": "en.1", "date": "2026-11-10", "home": "Arsenal", "away": "Fulham",
                            "result": [2, 0], "won": True, "ok": True}]},
              open(os.path.join(here, "record-graded.json"), "w"))
    json.dump({"graded": [dict(days["2026-11-02"][0], score=[110, 100], ok=True, winner="Spurs"),
                          dict(days["2026-11-10"][0], score=[90, 99], ok=False, winner="Nets"),
                          dict(days["2026-11-10"][1], score=None, void=True, reason="not played")]},
              open(os.path.join(here, "sports-graded.json"), "w"))


NOW = datetime(2026, 11, 21, 1, 0, tzinfo=timezone.utc)


class BackDays(unittest.TestCase):
    def build(self, here, n=28):
        site(here)
        return daylist.back_days("2026-11-21", NOW, here, n=n, prices={})

    def test_each_day_its_started_games_with_results_from_the_full_files(self):
        with tempfile.TemporaryDirectory() as here:
            back = self.build(here)
        self.assertEqual(sorted(back), ["2026-11-02", "2026-11-10", "2026-11-20"])
        got = {(r["home"], r["day"], r["status"]) for rows in back.values() for r in rows}
        self.assertIn(("Spurs", "2026-11-02", "won"), got)       # 19 days back: past the page record's 14
        self.assertIn(("Heat", "2026-11-10", "lost"), got)
        self.assertIn(("Bulls", "2026-11-10", "void"), got)      # a void pick, only in sports-graded.json
        self.assertIn(("Arsenal", "2026-11-10", "won"), got)     # football from record-graded.json
        self.assertIn(("Lakers", "2026-11-20", "started"), got)  # played, not graded yet
        self.assertNotIn("Kings", {r["home"] for rows in back.values() for r in rows})   # today's game is not a day behind

    def test_reach_is_n_days(self):
        with tempfile.TemporaryDirectory() as here:
            back = self.build(here, n=14)
        self.assertEqual(sorted(back), ["2026-11-10", "2026-11-20"])

    def test_index_tallies_by_sport(self):
        with tempfile.TemporaryDirectory() as here:
            idx = daylist.back_index(self.build(here))
        self.assertEqual(idx["2026-11-10"], {"football": [1, 1, 0], "nba": [2, 0, 1]})
        self.assertEqual(idx["2026-11-20"], {"nba": [1, 0, 0]})

    def test_one_file_a_day_and_stale_files_cleared(self):
        with tempfile.TemporaryDirectory() as here:
            back = self.build(here)
            os.makedirs(os.path.join(here, "days"))
            open(os.path.join(here, "days", "2026-09-01.js"), "w").write("old")
            daylist.write_back(back, here)
            self.assertEqual(sorted(os.listdir(os.path.join(here, "days"))),
                             ["2026-11-02.js", "2026-11-10.js", "2026-11-20.js"])
            text = open(os.path.join(here, "days", "2026-11-10.js")).read()
        self.assertTrue(text.startswith('(window.__DAYS__=window.__DAYS__||{})["2026-11-10"]=['))
        rows = json.loads(text[text.index("=[") + 1:-1])
        self.assertEqual({r["home"] for r in rows}, {"Heat", "Bulls", "Arsenal"})

    def test_without_the_full_files_the_page_records_still_grade(self):
        with tempfile.TemporaryDirectory() as here:
            site(here)
            os.remove(os.path.join(here, "sports-graded.json"))
            json.dump({"days": [{"date": "2026-11-10", "games": [game("2", "2026-11-10T19:00Z", "Heat", "Nets", score=[90, 99], ok=False)]}]},
                      open(os.path.join(here, "sports-record.json"), "w"))
            back = daylist.back_days("2026-11-21", NOW, here, prices={})
        self.assertEqual({r["home"]: r["status"] for r in back["2026-11-10"] if r["sport"] == "nba"},
                         {"Heat": "lost", "Bulls": "started"})


class Page(unittest.TestCase):
    """The page and the build agree on where a day's file is and what it sets."""
    def test_the_page_fetches_what_the_build_writes(self):
        html = (ROOT / "index.html").read_text(encoding="utf-8")
        self.assertIn('s.src = "days/" + d + ".js"', html)
        self.assertIn("window.__DAYS__", html)
        self.assertIn("cp -r days _site/", (ROOT / ".github" / "workflows" / "deploy.yml").read_text())

    def test_day_files_are_not_committed(self):
        self.assertIn("\ndays/\n", (ROOT / ".gitignore").read_text())


if __name__ == "__main__":
    unittest.main()
