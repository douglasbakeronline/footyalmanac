"""24 Dec 2026: the row marks the record backs, and no others
(claude/flags-that-work-2026-12-24.md). The page, the email and the tools keep
one Bookies line; the opposition mark's constants match the tool that grades
it. No network."""
import os, re, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]
import mailer as M
import market_gap as MG
import star_record as SR

with open(os.path.join(ROOT, "index.html"), encoding="utf-8") as f:
    HTML = f.read()


def body(name):
    m = re.search(r"function %s\(" % name, HTML)
    assert m, name
    i, depth = HTML.index("{", m.end()), 0
    for j in range(i, len(HTML)):
        depth += {"{": 1, "}": -1}.get(HTML[j], 0)
        if depth == 0:
            return HTML[i:j + 1]


class Line(unittest.TestCase):
    def test_one_bookies_line(self):
        gap = float(re.search(r"const BOOK_GAP = ([\d.]+);", HTML).group(1))
        doubt = float(re.search(r"const BOOK_DOUBT = ([\d.]+);", HTML).group(1))
        self.assertEqual((gap, gap, gap), (M.BOOK_GAP, MG.GAP_WARN, SR.GAP_NOW))
        self.assertEqual(doubt, MG.GAP_DOUBT)

    def test_the_star_is_graded_by_the_line_of_its_day(self):
        self.assertEqual((SR.gap_on("2026-12-23"), SR.gap_on("2026-12-24")), (0.10, 0.05))


class Row(unittest.TestCase):
    def test_the_marks_that_did_not_work_are_gone(self):
        for gone in ("cautionMark", "cxChip(", "cxNote(", "sideWaryChip", "trailWaryChip", ">Under 80<", 'class="val"', ">flagged</span>"):
            self.assertNotIn(gone, HTML)
        self.assertIn('t === "caution") return ""', body("collegeTierChip"))

    def test_the_star_ignores_the_context_check(self):
        self.assertNotIn("cx", body("likelyWinner"))

    def test_celtics_law_stays_in_the_open_row(self):
        self.assertIn("Celtic's Law</span>", body("detail"))


class Opposition(unittest.TestCase):
    def row(self, avg, fair, conf=0.7):
        return {"confidence": conf, "p": {"h": conf, "d": .2, "a": .1}, "market": {"avg": avg, "p": [fair, .2, .1]}}

    def test_constants_match_the_page(self):
        m = re.search(r"OPP_MARK = \{conf: ([\d.]+), long: ([\d.]+), short: ([\d.]+)\}", HTML)
        self.assertEqual([float(x) for x in m.groups()], [SR.OPP["conf"], SR.OPP["long"], SR.OPP["short"]])

    def test_bands(self):
        self.assertEqual(SR.opp_mark(self.row([1.2, 6, 9.0], .8)), "long")
        self.assertIsNone(SR.opp_mark(self.row([1.4, 4, 7.0], .6)))
        self.assertEqual(SR.opp_mark(self.row([1.7, 4, 4.5], .55)), "short")
        self.assertIsNone(SR.opp_mark(self.row([1.7, 4, 4.5], .68)))      # no Bookies gap: lands as rated
        self.assertIsNone(SR.opp_mark(self.row([1.2, 6, 9.0], .5, conf=.59)))
        self.assertIsNone(SR.opp_mark({"confidence": .7, "p": {"h": .7, "d": .2, "a": .1}, "market": None}))


if __name__ == "__main__":
    unittest.main()
