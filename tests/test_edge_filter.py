"""The Daily List's Edge filter (19 Dec 2026, claude/edge-filter-2026-12-19.md):
an on/off Show option beside Lopsided that reads the build's Edge flag and
reaches past the list and reserve to flagged games on the board."""
import pathlib
import re
import unittest

HTML = (pathlib.Path(__file__).resolve().parents[1] / "index.html").read_text(encoding="utf-8")


def body(name):
    i = HTML.index(f"function {name}(")
    depth, j = 0, HTML.index("{", i)
    for k in range(j, len(HTML)):
        depth += {"{": 1, "}": -1}.get(HTML[k], 0)
        if depth == 0:
            return HTML[j:k + 1]
    raise AssertionError(name)


class EdgeFilter(unittest.TestCase):
    def test_the_list_offers_it(self):
        self.assertRegex(HTML, r'list: \{[^}]*show: \[[^\]]*"edge"\]')
        self.assertIn('edge: "Edge"', HTML)
        self.assertIn('{k: "edge", keep: true', HTML)

    def test_it_reads_the_flag_and_nothing_else(self):
        b = body("edgeOk")
        self.assertIn(".edge", b)
        self.assertNotIn("confidence", b)      # a price rule: no confidence bar rebuilt in the browser
        self.assertIn('"football"', b)

    def test_board_games_come_only_through_edge_day(self):
        b = body("listCollect")
        self.assertIn("edgeDay", b)
        self.assertRegex(b, r"\(g\.edge \|\| g\.mismatch\) && add\(edgeDay")
        self.assertRegex(b, r"return \{byDay, resDay, offDay, edgeDay\}")

    def test_board_rows_are_marked(self):
        self.assertIn("if(r.board)", body("dayRows"))
        self.assertRegex(HTML, r">Board</span>")


if __name__ == "__main__":
    unittest.main()
