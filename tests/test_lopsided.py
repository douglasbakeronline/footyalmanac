"""Lopsided (1 Dec 2026, claude/lopsided-filter-2026-12-01.md): the filter for
the football picks the Card's rule takes with the opposition at 5.0 or longer,
the rule with the best five-season replay on file (m7opp5). The flag is the
Card's own leg rule under pinned constants, so it cannot move when the live
rule does; the page only reads the flag."""
import os
import re
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import groupings as G  # noqa: E402

HTML = (ROOT / "index.html").read_text(encoding="utf-8")


def leg(odds=1.40, model=0.70, fair=0.66, opp=7.0, sport="football", code="en.1", **kw):
    return {"pick": "A", "sport": sport, "code": code, "event": "A v B", "home": "A", "away": "B", "odds": odds, "fair": fair,
            "pModel": model, "pTested": model, "hit": model, "why": None, "opp": opp, "draw": 4.5, "est": False, "p": fair, **kw}


def body(name):
    m = re.search(r"function %s\(" % name, HTML)
    assert m, name
    i, depth = HTML.index("{", m.end()), 0
    for j in range(i, len(HTML)):
        depth += {"{": 1, "}": -1}.get(HTML[j], 0)
        if depth == 0:
            return HTML[i:j + 1]


class Flag(unittest.TestCase):
    def test_the_rule(self):
        self.assertTrue(G.lopsided(leg()))
        self.assertTrue(G.lopsided(leg(opp=5.0)))                       # the floor is in
        self.assertFalse(G.lopsided(leg(opp=4.99)))                     # the opposition too short
        self.assertFalse(G.lopsided(leg(opp=None)))                     # no opposition price: not known to pass
        self.assertFalse(G.lopsided(leg(model=0.64, fair=0.66)))        # the model under the bookmakers
        self.assertFalse(G.lopsided(leg(model=0.59, fair=0.55)))        # under 60%
        self.assertFalse(G.lopsided(leg(odds=1.14, fair=0.69, model=0.72)))   # outside the price band
        self.assertFalse(G.lopsided(leg(odds=1.91, fair=0.50, model=0.61)))
        self.assertFalse(G.lopsided(leg(code="af.406")))                # a wider league
        self.assertFalse(G.lopsided(leg(why="celtic")))                 # the Daily List excludes it
        self.assertFalse(G.lopsided(leg(est=True)))                     # an estimate is not a price
        self.assertFalse(G.lopsided(leg(sport="nba", opp=None)))        # football only

    def test_pinned_whatever_the_live_rule_is(self):
        # rule 13's constants (no value demand, wider leagues) must not loosen the flag
        with mock.patch.object(G, "CARD_MODEL_EDGE", None), mock.patch.object(G, "CARD_CORE_ONLY", False), \
                mock.patch.object(G, "CARD_MODEL_OPP_MIN", {}):
            self.assertFalse(G.lopsided(leg(model=0.64, fair=0.66)))
            self.assertFalse(G.lopsided(leg(code="af.406")))
            self.assertFalse(G.lopsided(leg(opp=3.0)))
            self.assertTrue(G.lopsided(leg()))

    def test_the_live_constants_are_put_back(self):
        before = (G.CARD_MODEL_EDGE, G.CARD_CORE_ONLY, dict(G.CARD_MODEL_OPP_MIN))
        G.lopsided(leg()); G.lopsided(leg(opp=1.0))
        self.assertEqual((G.CARD_MODEL_EDGE, G.CARD_CORE_ONLY, dict(G.CARD_MODEL_OPP_MIN)), before)

    def test_the_patch_is_the_replayed_variant(self):
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        import card_replay as R
        self.assertEqual(G.LOPSIDED_PATCH["CARD_MODEL_OPP_MIN"], R.VARIANTS["m7opp5"]["CARD_MODEL_OPP_MIN"])
        self.assertEqual(G.LOPSIDED_PATCH["CARD_MODEL_EDGE"], 0.0)
        self.assertTrue(G.LOPSIDED_PATCH["CARD_CORE_ONLY"])

    def test_the_board_carries_it(self):
        P = G.board_prices([leg(), leg(opp=3.0, home="C", away="D", event="C v D"), leg(sport="nba", home="E", away="F", event="E v F")])
        self.assertEqual(P["football|a|b"].get("lop"), 1)
        self.assertNotIn("lop", P["football|c|d"])
        self.assertNotIn("lop", P["nba|e|f"])

    def test_a_started_game_keeps_it_from_its_first_real_price(self):
        row = leg(est=True)                                   # first archived as the model's estimate
        for k in ("odds", "fair", "opp", "draw", "p"): row.pop(k)
        row["priced"] = {"odds": 1.40, "fair": 0.66, "opp": 7.0, "draw": 4.5, "p": 0.66}
        self.assertTrue(G.lopsided(G._pool_priced(row)))
        self.assertFalse(G.lopsided(G._pool_priced(dict(row, priced={**row["priced"], "opp": 3.0}))))
        bare = leg(est=True); bare.pop("opp")
        self.assertFalse(G.lopsided(G._pool_priced(bare)))    # an estimate with no real price yet


class Page(unittest.TestCase):
    def test_the_numbers_on_the_page_are_the_rules(self):
        m = re.search(r"const LOPSIDED = \{opp: ([\d.]+), lo: ([\d.]+), hi: ([\d.]+), conf: (\d+)\};", HTML)
        self.assertTrue(m)
        self.assertEqual(float(m.group(1)), G.LOPSIDED_PATCH["CARD_MODEL_OPP_MIN"]["football"])
        self.assertEqual((float(m.group(2)), float(m.group(3))), G.CARD_ODDS)
        self.assertEqual(int(m.group(4)), round(G.CARD_FAIR_MIN * 100))

    def test_both_pages_offer_it_and_label_it(self):
        self.assertRegex(HTML, r'list: \{[^}]*show: \["all", "mismatch", "prime", "upset", "lopsided"(, "edge")?\]')
        self.assertRegex(HTML, r'fixtures: \{show: \["all", "read", "list", "reserve", "edge", "lopsided"\]')
        self.assertIn('lopsided: "Lopsided"', HTML)

    def test_the_page_reads_the_flag_and_nothing_else(self):
        b = body("lopsidedOk")
        self.assertIn(".lop", b)
        self.assertNotIn("confidence", b)          # the rule is the build's, not rebuilt in the browser
        self.assertIn('"football"', b)

    def test_the_list_shows_them_whatever_the_band(self):
        m = re.search(r"const keepIt = it => ([^;]+);", HTML)
        self.assertTrue(m)
        self.assertIn("lopOn ? lopsidedOk(it)", m.group(1))

    def test_it_runs_only_hoisted_code(self):
        # the list's counts run while the page loads: a const read before it is defined stops the page
        b = body("lopsidedOk")
        self.assertIn("window.__GROUPINGS__", b)
        self.assertNotIn("LOPSIDED.", b)


if __name__ == "__main__":
    unittest.main()
