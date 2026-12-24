"""The Daily List in two tiers (24 Dec 2026, claude/daily-list-two-tiers-2026-12-24.md):
the list proper first, the reserve apart below it, on the days ahead, the
past days and How it went. Starred stays one run."""
import pathlib
import unittest

HTML = (pathlib.Path(__file__).resolve().parents[1] / "index.html").read_text(encoding="utf-8")


def body(name):
    i = HTML.index(f"function {name}(")
    depth, j = 0, HTML.index("{", HTML.index(")", i))
    for k in range(j, len(HTML)):
        depth += {"{": 1, "}": -1}.get(HTML[k], 0)
        if depth == 0:
            return HTML[j:k + 1]
    raise AssertionError(name)


class ListTiers(unittest.TestCase):
    def test_list_comes_before_reserve_before_board(self):
        i = HTML.index("const LTIER = {")
        t = HTML[i:HTML.index("};", i)]
        self.assertLess(t.index("list:"), t.index("res:"))
        self.assertLess(t.index("res:"), t.index("board:"))

    def test_the_split_reads_the_pipelines_flags_only(self):
        b = body("dayTiers")
        self.assertIn("rows.filter(r => r.reserve)", b)
        self.assertNotIn("confidence", b)      # no bar rebuilt in the browser

    def test_days_ahead_and_past_days_are_tiered(self):
        for f in ("renderList", "listPastDay"):
            self.assertIn("dayTiers(sec, rows, date", body(f))
            self.assertNotIn("dayRows(", body(f))

    def test_starred_stays_one_run(self):
        self.assertIn("dayRows(sec, rows, date", body("renderStarred"))

    def test_how_it_went_shows_both_tiers_apart(self):
        b = body("reviewRows")
        self.assertIn('run("list", items) + run("res", resItems)', b)

    def test_each_tier_quotes_its_own_record(self):
        self.assertIn('listTierRecord(k === "res" ? "reserve" : "list")', body("tierHead"))


if __name__ == "__main__":
    unittest.main()
