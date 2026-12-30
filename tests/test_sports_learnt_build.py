"""sports.build() with the learning loop's rating (9 Dec 2026): a game with a
money line is published at the learnt number, its tier and list flags follow
that number, and the row and its archived copy keep the model's own call."""
import json, os, sys, tempfile, unittest
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import sports, learn


def _history():
    """Four sides, a double round robin: "1" always wins, so it rates far above "4"."""
    games, n = [], 0
    for rnd in range(6):
        for h, a in (("1", "2"), ("3", "4"), ("1", "3"), ("2", "4"), ("1", "4"), ("2", "3")):
            n += 1
            win_home = int(h) < int(a)
            games.append({"id": f"h{n}", "when": f"2026-11-{1 + rnd:02d}T{n % 20:02d}:00Z", "feed": "x", "label": "NCAA",
                          "pool": "p", "h": h, "hn": f"Team {h}", "a": a, "an": f"Team {a}", "neutral": False,
                          "state": "post", "final": True, "hs": 80 if win_home else 60, "as": 60 if win_home else 80})
    return games


def _next(gid, h, a, line=None):
    g = {"id": gid, "when": "2026-12-10T00:00Z", "feed": "x", "label": "NCAA", "pool": "p", "h": h, "hn": f"Team {h}",
         "a": a, "an": f"Team {a}", "neutral": False, "state": "pre", "final": False, "hs": None, "as": None}
    if line: g["line"] = line
    return g


class LearntBuild(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.old = (sports.DATA_JS, sports.PRED_DIR, sports.history_for, sports.upcoming, sports.load_params,
                    learn.load, dict(sports.SPORTS))
        sports.DATA_JS = os.path.join(self.dir.name, "sports-data.js")
        sports.PRED_DIR = os.path.join(self.dir.name, "predictions-sports")
        for k in list(sports.SPORTS):
            if k != "ncaab": sports.SPORTS.pop(k)
        sports.history_for = lambda sport: _history()
        self.games = [_next("g1", "1", "4", {"mlH": -115, "mlA": -105}),     # the model loves Team 1; the line says a coin flip
                      _next("g2", "1", "3"),                                # no line: the model stands
                      _next("g3", "4", "1", {"mlH": -2400, "mlA": 1200})]   # the line turns the pick round
        sports.upcoming = lambda sport, start, days: list(self.games)
        sports.load_params = lambda: {"ncaab": {"params": {"k": 32, "hfa": 100, "regress": 0.35, "mov": 1},
                                                "cal": None, "publish": True, "listMin": 0.85,
                                                "bandsFit": [{"from": 0.85, "n": 100, "hit": 0.9}],
                                                "bandsCheck": [{"from": 0.85, "n": 100, "hit": 0.9}]}}
        self.cfg = {"rule": learn.RULE, "families": {"ncaab": {"offset": {"applied": False},
                                                               "market": {"applied": True, "w": 1.0}}}}
        learn.load = lambda path=None: self.cfg

    def tearDown(self):
        (sports.DATA_JS, sports.PRED_DIR, sports.history_for, sports.upcoming, sports.load_params,
         learn.load, saved) = self.old
        sports.SPORTS.clear(); sports.SPORTS.update(saved)
        self.dir.cleanup()

    def _rows(self):
        sports.build(date(2026, 12, 9))
        with open(sports.DATA_JS) as f: s = f.read()
        d = json.loads(s[s.index("=") + 1:].rstrip(";"))
        return {r["id"]: r for r in d["sports"]["ncaab"]["games"]}

    def test_a_lined_game_takes_the_bookmakers_number_and_its_flags_follow(self):
        r = self._rows()["g1"]
        self.assertGreater(r["model"]["confidence"], 0.85)      # the model alone had it on the list
        self.assertAlmostEqual(r["pHome"], 0.5108, places=3)
        self.assertAlmostEqual(r["confidence"], 0.5108, places=3)
        self.assertEqual((r["list"], r["reserve"], r["tier"]), (False, False, "No read"))
        self.assertEqual(r["rated"]["by"], "bookmakers")
        self.assertEqual(r["pick"], "Team 1")

    def test_no_line_the_row_is_the_models_and_carries_nothing_new(self):
        r = self._rows()["g2"]
        self.assertNotIn("model", r)
        self.assertNotIn("rated", r)
        self.assertGreater(r["confidence"], 0.6)

    def test_the_pick_turns_round_with_the_line(self):
        r = self._rows()["g3"]
        self.assertEqual(r["model"]["pick"], "Team 1")           # away, on the ratings
        self.assertEqual(r["pick"], "Team 4")                    # the line makes the home side a heavy favourite
        self.assertGreater(r["confidence"], 0.9)
        self.assertTrue(r["own"])
        self.assertEqual((r["list"], r["reserve"], r["why"]), (False, True, "unpriced"))   # no bookmaker price on file (agree.py)

    def test_the_archive_keeps_the_models_call_too(self):
        self._rows()
        files = os.listdir(sports.PRED_DIR)
        with open(os.path.join(sports.PRED_DIR, files[0])) as f: arch = {r["id"]: r for r in json.load(f)}
        self.assertIn("model", arch["g1"])
        self.assertEqual(sports.graded_row(arch["g1"])["model"], arch["g1"]["model"])
        self.assertEqual(sports.graded_row(arch["g1"])["rated"]["by"], "bookmakers")

    def test_without_a_learning_file_every_row_is_as_it_was(self):
        self.cfg = {}
        rows = self._rows()
        self.assertTrue(all("model" not in r and "rated" not in r for r in rows.values()))
        self.assertGreater(rows["g1"]["confidence"], 0.85)
        self.assertTrue(rows["g1"]["own"])


if __name__ == "__main__":
    unittest.main()
