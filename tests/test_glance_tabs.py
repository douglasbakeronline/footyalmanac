"""At a glance on every sport tab, and one set of confidence filters
(24 Dec 2026, claude/glance-every-sport-2026-12-24.md)."""
import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
HTML = (ROOT / "index.html").read_text(encoding="utf-8")


def body(name):
    i = HTML.index(f"function {name}(")
    depth, j = 0, HTML.index("{", HTML.index(")", i))
    for k in range(j, len(HTML)):
        depth += {"{": 1, "}": -1}.get(HTML[k], 0)
        if depth == 0:
            return HTML[j:k + 1]
    raise AssertionError(name)


class Bands(unittest.TestCase):
    def test_the_four_filters_in_order(self):
        i = HTML.index("const BANDS = [")
        self.assertEqual(re.findall(r'label: "([^"]+)"', HTML[i:HTML.index("];", i)]),
                         ["All", "70%+", "80%+", "90%+"])

    def test_no_page_offers_its_own_set(self):
        i = HTML.index("const FVIEWS = {")
        self.assertNotIn("bands:", HTML[i:HTML.index("\n};", i)])
        self.assertIn("BANDS.map(b => fbBtn(", body("filterBar"))

    def test_an_old_band_still_reads(self):
        i = HTML.index("const BAND_WAS = {")
        was = dict(re.findall(r'"(\w+)": "(\w+)"', HTML[i:HTML.index("};", i)]))
        self.assertEqual(set(was), {"85", "80", "70", "60up", "60", "lo"})
        self.assertLessEqual(set(was.values()), {"all", "70up", "80up", "90"})


class Tabs(unittest.TestCase):
    def test_every_sport_tab_draws_the_clock(self):
        for f in ("render", "renderTennis", "renderSport"):
            self.assertIn("tabGlance(", body(f), f)
            self.assertIn("glanceSync(true)", body(f), f)

    def test_the_clock_takes_the_tabs_filtered_games(self):
        b = body("tabGlance")
        self.assertIn("R3.pt", b)      # started games after the filters
        self.assertIn("R3.pd", b)
        self.assertNotIn("ptAll", b)   # never the unfiltered ones
        self.assertNotIn("pdAll", b)

    def test_found_by_what_shows_not_by_an_id(self):
        # hidden tabs keep their clock in the page, so an id would find the wrong one
        self.assertNotIn('id="glance"', HTML)
        self.assertNotIn("#glance", HTML)

    def test_a_day_with_nothing_keeps_its_clock_for_the_swipe(self):
        self.assertNotIn("return null", body("glanceDay"))


if __name__ == "__main__":
    unittest.main()
