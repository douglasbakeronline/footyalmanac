"""Mismatch (24 Dec 2026, claude/mismatch-filter-2026-12-24.md): the rule the
five seasons were read on, its record, and the Daily List button."""
import os, pathlib, sys, unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import groupings as G, prime_seasons as P, score as S

HTML = (ROOT / "index.html").read_text(encoding="utf-8")


def game(avg=(1.23, 6.0, 9.7), p=(0.72, 0.17, 0.11), league="en.3", **kw):
    inv = [1 / x for x in avg]; s = sum(inv)
    return {"league": league, "p": dict(zip("hda", p)), "unrated": False, "celtic": True,
            "market": {"avg": list(avg), "best": [x + 0.02 for x in avg], "p": [x / s for x in inv]}, **kw}


class Rule(unittest.TestCase):
    def test_marks(self):
        m = G.mismatch_flag(game())
        self.assertEqual((m["side"], m["odds"], m["best"], m["opp"]), ("h", 1.23, 1.25, 9.7))   # a Celtic's Law game too: the replay had no such cut
        self.assertEqual(G.mismatch_flag(game((9.7, 6.0, 1.23), (0.11, 0.17, 0.72)))["side"], "a")
        self.assertTrue(G.mismatch_flag(game((1.10, 8, 9.0)))); self.assertTrue(G.mismatch_flag(game((1.40, 4, 9.0))))

    def test_refuses(self):
        for g in (game((1.09, 8, 20)), game((1.41, 4, 9)), game((1.23, 6, 8.99)), game(league="af.311"), game(unrated=True),
                  game(p=(0.3, 0.4, 0.3)), game(p=(0.2, 0.2, 0.6)), dict(game(), market=None)):
            self.assertIsNone(G.mismatch_flag(g))

    def test_it_is_the_replayed_cut(self):
        self.assertEqual((G.MISMATCH_ODDS, G.MISMATCH_OPP), (P.PRICE, P.OPP_MIN))
        self.assertIn("const MISMATCH = {lo: 1.10, hi: 1.40, opp: 9};", HTML)


class Record(unittest.TestCase):
    def row(self, res, live=True):
        g = game(); m = G.mismatch_flag(g)
        a = "h" if res[0] > res[1] else "a" if res[1] > res[0] else "d"
        return {"date": "2026-12-26", "home": "A", "away": "B", "actual": a, "result": res, "mismatch": S.edge_of({**g, **({"mismatch": m} if live else {})}, G.mismatch_flag, "mismatch")}

    def test_tally(self):
        r = S.mismatch_record([self.row((3, 0)), self.row((1, 0), live=False), self.row((1, 1)), {"mismatch": None}])
        self.assertEqual((r["all"]["n"], r["all"]["won"], r["by2"], r["live"]["n"]), (3, 2, 1, 2))
        self.assertEqual(S.mismatch_record([])["all"], {"n": 0})

    def test_a_published_none_is_not_replayed(self):
        self.assertIsNone(S.edge_of(dict(game(), mismatch=None), G.mismatch_flag, "mismatch"))


class Page(unittest.TestCase):
    def test_button_and_counts(self):
        self.assertIn('mismatch: "Mismatch"', HTML); self.assertIn('{k: "mismatch", keep: true', HTML)
        self.assertIn(".flat().filter(edgeOk).length", HTML)      # Edge does not count a Mismatch-only board game


if __name__ == "__main__":
    unittest.main()
