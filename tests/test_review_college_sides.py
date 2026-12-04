"""4 Dec 2026: the college side tripwires (sports.WARY_TRIP_N / WARY_TRIP_Z,
away picks; NEUTRAL_TRIP_FROM, neutral picks after the 28 Nov fix) are rows of
the nightly review's decisions table, read from sports-record.json `bySide`.
claude/reserve-other-sports-gap-2026-12-04.md"""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import card_review_post as C
import sports as S


def rows_named(out, text):
    return [r for r in out if r.startswith("| College") and text in r]


class CollegeSideRows(unittest.TestCase):
    def test_rows_from_by_side(self):
        def g(pick_home, neutral, ok, published):
            return {"sport": "ncaab", "home": "H", "away": "A", "pick": "H" if pick_home else "A",
                    "neutral": neutral, "ok": ok, "confidence": 0.8, "published": published}
        graded = [g(False, False, False, "2026-11-20T00:00:00Z")] * 100 + [g(True, True, True, "2026-12-01T00:00:00Z")] * 5
        out = C.decisions_section({}, {}, {}, today_="2026-12-04", sides=S.by_side(graded))
        away = rows_named(out, "College away picks off the reserve (ncaab)")
        self.assertEqual(len(away), 1)
        self.assertIn("**fired**", away[0])
        neu = rows_named(out, "College neutral picks off the reserve (ncaab)")
        self.assertEqual(len(neu), 1)
        self.assertIn("published from 2026-11-29", neu[0])
        self.assertIn("5 picks, 5 landed", neu[0])
        self.assertIn("waiting", neu[0])
        cfb = rows_named(out, "(cfb)")
        self.assertTrue(all("no picks yet" in r for r in cfb))
        self.assertTrue(any("decision(s) due or fired" in r for r in out))

    def test_no_sides_no_rows(self):
        out = C.decisions_section({}, {}, {}, today_="2026-12-04")
        self.assertEqual(rows_named(out, "College"), [])


if __name__ == "__main__":
    unittest.main()
