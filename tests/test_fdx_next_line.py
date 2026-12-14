"""The build log's "football-data next round:" line (14 Dec 2026)."""
import os
import sys
import unittest
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import build  # noqa: E402
import sources as S  # noqa: E402

FDX = {"ch.1": ("SWZ", "Switzerland", "Super League"),
       "pol.1": ("POL", "Poland", "Ekstraklasa")}
START, END = date(2026, 12, 14), date(2026, 12, 20)


class FdxNextRead(unittest.TestCase):
    def test_tab_file(self):
        text = ("Country\tLeague\tDate\tHome\tAway\n"
                "Switzerland\tSuper League\t20/12/2026\tBasel\tLugano\n"
                "Poland\tEkstraklasa\t19/12/2026\tLegia\tLech\n")
        f = S.fdx_next_read(text)
        self.assertTrue(f["tabs"])
        self.assertEqual(f["rows"], 2)
        self.assertEqual(f["pairs"][("Switzerland", "Super League")], 1)

    def test_comma_file_reads_as_one_column(self):
        f = S.fdx_next_read("Country,League,Date,Home,Away\nSwitzerland,Super League,20/12/2026,Basel,Lugano\n")
        self.assertFalse(f["tabs"])
        self.assertEqual(f["fields"], ["Country,League,Date,Home,Away"])

    def test_empty(self):
        f = S.fdx_next_read("")
        self.assertEqual((f["rows"], f["bytes"], f["tabs"]), (0, 0, False))


class FdxNextLine(unittest.TestCase):
    fixtures = {"ch.1": [{"date": "2026-12-07", "hg": 1}, {"date": "2026-12-20", "hg": None},
                         {"date": "2027-01-30", "hg": None}]}

    def test_counts_window(self):
        f = S.fdx_next_read("Country\tLeague\nSwitzerland\tSuper League\n")
        line = build.fdx_next_line(self.fixtures, START, END, f, fdx=FDX)
        self.assertIn("ch.1 1 played, 1 in window", line)
        self.assertIn("pol.1 0 played, 0 in window", line)
        self.assertIn("1 ours", line)
        self.assertNotIn("pairs:", line)

    def test_names_pairs_when_none_ours(self):
        f = S.fdx_next_read("Country\tLeague\nSwitzerland\tSuper League 2026\nArgentina\tPrimera\n")
        line = build.fdx_next_line({}, START, END, f, fdx=FDX)
        self.assertIn("0 ours", line)
        self.assertIn("Switzerland|Super League 2026 1", line)

    def test_names_columns_when_comma(self):
        f = S.fdx_next_read("Country,League\nSwitzerland,Super League\n")
        line = build.fdx_next_line({}, START, END, f, fdx=FDX)
        self.assertIn("header not tab-separated", line)
        self.assertIn("columns: Country,League", line)

    def test_empty_file(self):
        line = build.fdx_next_line({}, START, END, S.fdx_next_read(""), fdx=FDX)
        self.assertTrue(line.endswith("file empty or unreachable"))

    def test_not_read(self):
        self.assertTrue(build.fdx_next_line({}, START, END, None, fdx=FDX).endswith("file not read"))


if __name__ == "__main__":
    unittest.main()
