"""Upset watch (30 Nov 2026, claude/upset-watch-2026-11-30.md): the Daily
List's filter for picks the bookmakers rate 5+ points under the model. The
page's line and margin must be the ones the record was read on
(tools/market_gap.py), the Bookies mark and the star read the same
line since 24 Dec 2026, and the filter must not be able to stop the page loading."""
import os
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, os.path.join(ROOT, "tools"))
import market_gap as mg  # noqa: E402

HTML = (ROOT / "index.html").read_text(encoding="utf-8")


def body(name):
    m = re.search(r"function %s\(" % name, HTML)
    assert m, name
    i, depth = HTML.index("{", m.end()), 0
    for j in range(i, len(HTML)):
        depth += {"{": 1, "}": -1}.get(HTML[j], 0)
        if depth == 0:
            return HTML[i:j + 1]


class Page(unittest.TestCase):
    def test_line_and_margin_mirror_the_tool(self):
        m = re.search(r"const UPSET = \{gap: ([\d.]+), margin: ([\d.]+)\};", HTML)
        self.assertTrue(m)
        self.assertEqual(float(m.group(1)), mg.GAP_UPSET)
        self.assertEqual(float(m.group(2)), mg.LEDGER_MARGIN)
        self.assertEqual(mg.GAP_UPSET, mg.GAP_WARN)   # 24 Dec 2026: one line for the filter, the mark and the star

    def test_the_list_offers_it_and_labels_it(self):
        self.assertRegex(HTML, r'list: \{[^}]*show: \["all", "mismatch", "prime", "upset"[,\]]')   # 1 Dec 2026: Lopsided follows it
        self.assertIn('upset: "Upset watch"', HTML)

    def test_the_star_reads_the_mark_not_the_filter(self):
        b = body("likelyWinner")
        self.assertIn("bookMarked(g, sport)", b)
        self.assertNotIn("bookGapChip", b)
        m = body("bookMarked")
        self.assertIn("BOOK_GAP", m)
        self.assertNotIn("upset", m.lower())

    def test_the_chip_reads_the_mark_line(self):
        self.assertIn("b.gap >= BOOK_GAP", body("bookGapChip"))

    def test_the_switch_cannot_stop_the_page(self):
        # navView is a const far below; read before it exists it must answer false, not throw
        b = body("upsetOn")
        self.assertIn("try", b)
        self.assertIn("catch", b)

    def test_a_past_pick_reads_its_own_price(self):
        self.assertIn("past: true", body("pastAsPin"))
        b = body("upsetFair")
        self.assertLess(b.index("g.px"), b.index("bookFair("))


class Tool(unittest.TestCase):
    ROWS = [
        {"sport": "nba", "conf": 0.80, "result": "lost", "first": {"o": 1.60}},      # fair 0.595: 20 above
        {"sport": "nba", "conf": 0.80, "result": "won", "first": {"o": 1.30}},       # fair 0.733: 7 above
        {"sport": "nba", "conf": 0.80, "result": "won", "first": {"o": 1.20}},       # fair 0.794: under 5
    ]

    def test_upset_line_takes_the_five_to_ten_band(self):
        mark, upset = mg.warned(self.ROWS, gap=mg.GAP_DOUBT), mg.warned(self.ROWS, gap=mg.GAP_UPSET)
        self.assertEqual((mark["warn"]["n"], mark["rest"]["n"]), (1, 2))
        self.assertEqual((upset["warn"]["n"], upset["rest"]["n"]), (2, 1))
        self.assertEqual(upset["warn"]["landed"], 0.5)

    def test_default_is_still_the_mark(self):
        self.assertEqual(mg.warned(self.ROWS), mg.warned(self.ROWS, gap=mg.GAP_WARN))


if __name__ == "__main__":
    unittest.main()
