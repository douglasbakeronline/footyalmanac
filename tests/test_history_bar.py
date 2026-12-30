"""Past days under today's bar, and recorded odds (26 Dec 2026)."""
import json
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import daylist as DL  # noqa: E402

BARS = {"football": 0.85, "footballShots": 0.88, "shots": ["en.1"], "tennis": {"ATP": 0.88, "WTA": 0.85},
        "sports": {"nba": 0.85, "mlb": None}}


class Bar(unittest.TestCase):
    def test_each_sport_reads_its_own_bar(self):
        self.assertEqual(DL.bar_of(BARS, "football", "en.1"), 0.88)
        self.assertEqual(DL.bar_of(BARS, "football", "af.9"), 0.85)
        self.assertEqual(DL.bar_of(BARS, "tennis", tour="wta"), 0.85)
        self.assertIsNone(DL.bar_of(BARS, "mlb"))

    def test_the_published_record_is_kept_whole(self):
        g = lambda c, won, **k: {"confidence": c, "list": True, "won": won, "ok": won, **k}
        with tempfile.TemporaryDirectory() as d:
            for name, rows in (("record-graded.json", [g(.86, True, league="en.1"), g(.86, False, league="af.9"),
                                                       dict(g(.95, True, league="af.9"), list=False)]),
                               ("tennis-record.json", [g(.9, True, tour="ATP"), dict(g(.9, False, tour="ATP"), void=True)]),
                               ("sports-graded.json", [g(.9, True, sport="mlb")])):
                with open(os.path.join(d, name), "w") as f:
                    json.dump({"graded": rows}, f)
            r = DL.bar_record(BARS, d)
        self.assertEqual((r["was"]["all"]["n"], r["was"]["all"]["won"]), (4, 3))
        self.assertNotIn("all", r["now"])          # no price on file, so none can meet today's rule

    def test_todays_rule_reads_both_chances(self):
        g = lambda i, c, lst, won=True: {"confidence": c, "list": lst, "reserve": not lst, "won": won, "league": "en.1", "home": f"H{i}",
                                         "away": f"A{i}", "pick": "h", "kickoff": "2026-12-20T15:00:00Z", "date": "2026-12-20"}
        rows = [g(1, .86, True), g(2, .86, True, False), g(3, .82, False), g(4, .79, False)]
        px = {("football", f"h{i}", f"a{i}"): [("2026-12-20T15:00:00Z", f"H{i}", o, {"o": o})] for i, o in ((1, 1.15), (2, 1.30), (3, 1.19), (4, 1.10))}
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "record-graded.json"), "w") as f: json.dump({"graded": rows}, f)
            r = DL.bar_record(BARS, d, px)
        self.assertEqual((r["now"]["all"]["n"], r["now"]["all"]["won"]), (2, 2))    # 1 and 3; 2 the bookmakers doubt, 4 the model
        self.assertEqual((r["was"]["all"]["n"], r["reserve"]["all"]["n"]), (2, 2))


class Odds(unittest.TestCase):
    def test_the_last_read_and_the_first(self):
        last = {"o": 1.24, "h": 1.22, "b": 1.25, "bb": "Bet365", "t": "2026-12-20T12:00:00Z", "n": 9}
        self.assertEqual(DL.odds_of({"first": {"o": 1.3}, "last": last}, last),
                         {"o": 1.24, "h": 1.22, "b": 1.25, "bb": "Bet365", "t": "2026-12-20T12:00:00Z", "f": 1.3})
        self.assertNotIn("f", DL.odds_of({"first": last, "last": None}, last))

    def test_odds_file_holds_the_window_only(self):
        prices = {("nba", "a", "b"): [("2026-12-20T00:00:00Z", "A", 1.2, {"o": 1.2}), ("2026-10-20T00:00:00Z", "A", 1.4, {"o": 1.4})]}
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(DL.write_odds("2026-12-26", d, prices), 1)
            with open(os.path.join(d, "days", "odds.js")) as f:
                doc = json.loads(f.read().split("=", 1)[1].rstrip(";"))
        self.assertEqual(doc, {"nba|a|b": [["2026-12-20T00:00:00Z", "A", {"o": 1.2}]]})

    def test_the_page_never_shows_an_estimate_as_recorded(self):
        with open(os.path.join(ROOT, "index.html"), encoding="utf-8") as f:
            page = f.read()
        body = page.split("function pastOdds(od){", 1)[1].split("\n}", 1)[0]
        self.assertIn("No odds recorded", body)
        self.assertNotIn("estPrices", body)


if __name__ == "__main__":
    unittest.main()
