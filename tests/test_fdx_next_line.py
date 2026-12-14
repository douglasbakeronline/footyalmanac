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

    def test_comma_file(self):
        f = S.fdx_next_read("Country,League,Date,Home,Away\nSwitzerland,Super League,20/12/2026,Basel,Lugano\n")
        self.assertFalse(f["tabs"])
        self.assertEqual(f["fields"][:2], ["Country", "League"])
        self.assertEqual(f["pairs"], {("Switzerland", "Super League"): 1})


# The real header, from the 14 Dec 2026 05:01 UTC build log.
REAL = ("Country,League,Date,Time,Home,Away,PSH,PSD,PSA,MaxH,MaxD,MaxA,AvgH,AvgD,AvgA,"
        "BFEH,BFED,BFEA,B365H,B365D,B365A\n"
        "Switzerland,Super League,20/12/2026,15:00,Basel,Lugano,1.8,3.8,4.2,1.9,4,4.5,"
        "1.85,3.7,4.1,1.9,3.9,4.4,1.83,3.75,4.2\n"
        "Argentina,Liga Profesional,20/12/2026,23:00,Boca,River,2,3,4,2,3,4,2,3,4,2,3,4,2,3,4\n")


class FdxUpcomingComma(unittest.TestCase):
    def test_reads_real_header(self):
        real = S._fdx_text
        S._fdx_text = lambda path, cache_dir=None: REAL
        try:
            rows = S.fdx_upcoming("ch.1")
        finally:
            S._fdx_text = real
        self.assertEqual(len(rows), 1)
        r = rows[0]
        self.assertEqual((r["date"], r["time"], r["home"], r["away"], r["hg"]),
                         ("2026-12-20", "15:00", "Basel", "Lugano", None))

    def test_tab_header_still_reads(self):
        self.assertEqual(S._fdx_delim("Country\tLeague\n"), "\t")
        self.assertEqual(S._fdx_delim("Country,League\n"), ",")
        self.assertEqual(S._fdx_delim(""), ",")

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

    def test_comma_file_counts_ours(self):
        f = S.fdx_next_read("Country,League\nSwitzerland,Super League\n")
        line = build.fdx_next_line({}, START, END, f, fdx=FDX)
        self.assertIn("1 ours", line)
        self.assertNotIn("columns:", line)

    def test_names_columns_when_missing(self):
        f = S.fdx_next_read("Nation;Comp\nSwitzerland;Super League\n")
        line = build.fdx_next_line({}, START, END, f, fdx=FDX)
        self.assertIn("columns: Nation;Comp", line)

    def test_empty_file(self):
        line = build.fdx_next_line({}, START, END, S.fdx_next_read(""), fdx=FDX)
        self.assertTrue(line.endswith("file empty or unreachable"))

    def test_not_read(self):
        self.assertTrue(build.fdx_next_line({}, START, END, None, fdx=FDX).endswith("file not read"))


if __name__ == "__main__":
    unittest.main()
