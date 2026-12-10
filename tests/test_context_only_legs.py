"""10 Dec 2026: a list or reserve pick with no tested rate (a European tie, a
cup) is read by the context check and the desk, and never joins the pool.

Bournemouth v Viktoria Plzen (Europa League, 79% on the reserve) was read by
the desk on 10 Dec and never applied: legs() had dropped the row because its
band has no `accuracy`, and the check reads only what legs() returns."""
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

import groupings as G  # noqa: E402

DAY = "2026-12-10"


def game(i, acc, **kw):
    g = {"home": {"name": f"H{i}"}, "away": {"name": f"A{i}"}, "p": {"h": 0.79, "d": 0.13, "a": 0.08},
         "league": "eu.el", "kickoff": f"{DAY}T20:00:00Z", "accuracy": acc, "celtic": False, "why": "below",
         "market": {"avg": [1.26, 6.1, 9.85]}}
    g.update(kw)
    return g


class ContextOnlyLegs(unittest.TestCase):
    def run_legs(self, games, td=None, sd=None, extra=None):
        data = {"days": [{"date": DAY, "games": games}]}
        with tempfile.TemporaryDirectory() as d, mock.patch.object(G, "HERE", d), \
             mock.patch.object(G, "read_js", lambda name: {"tennis-data.js": td, "sports-data.js": sd}.get(name)):
            with open(os.path.join(d, "data.json"), "w") as f:
                json.dump(data, f)
            return G.legs({DAY}, extra=extra)

    def test_no_tested_rate_goes_to_the_check_alone(self):
        xl = []
        out = self.run_legs([game(0, None, reserve=True), game(1, {"hit": 0.8, "n": 40}, reserve=True),
                             game(2, None), game(3, {"hit": 0.8, "n": 12}, list=True)], extra=xl)
        self.assertEqual([l["pick"] for l in out], ["H1"])             # the pool is unchanged
        self.assertEqual(sorted(l["pick"] for l in xl), ["H0", "H3"])  # off the board's lists: left alone
        x = next(l for l in xl if l["pick"] == "H0")
        self.assertTrue(x["cxOnly"] and x["multOnly"])
        self.assertIsNone(x["p"])
        self.assertEqual(x["odds"], 1.26)                              # the board's average for the pick
        self.assertTrue(G.cx_desk(x))
        self.assertTrue(G.cx_wanted(x))                                # priced 1.10+, so the API may read it

    def test_without_extra_nothing_changes(self):
        out = self.run_legs([game(0, None, reserve=True), game(1, {"hit": 0.8, "n": 40}, reserve=True)])
        self.assertEqual([l["pick"] for l in out], ["H1"])

    def test_away_pick_takes_the_away_price(self):
        xl = []
        self.run_legs([game(0, None, list=True, p={"h": 0.1, "d": 0.12, "a": 0.78})], extra=xl)
        self.assertEqual((xl[0]["pick"], xl[0]["odds"]), ("A0", 9.85))

    def test_other_sports(self):
        td = {"matches": [{"date": DAY, "time": "13:00", "playerA": "P", "playerB": "Q", "pick": "P",
                           "confidence": 0.8, "accuracy": None, "reserve": True, "round": "R32"}]}
        sd = {"sports": {"nba": {"published": True, "games": [
            {"when": f"{DAY}T23:00:00Z", "home": "X", "away": "Y", "pick": "X", "confidence": 0.75,
             "accuracy": {}, "list": True, "id": 9}]}}}
        xl = []
        out = self.run_legs([], td=td, sd=sd, extra=xl)
        self.assertEqual(out, [])
        self.assertEqual(sorted((l["sport"], l["pick"]) for l in xl), [("nba", "X"), ("tennis", "P")])
        self.assertTrue(all(l["cxOnly"] for l in xl))

    def test_a_context_only_leg_is_never_a_card_leg_and_its_verdict_reaches_the_page(self):
        xl = []
        self.run_legs([game(0, None, reserve=True)], extra=xl)
        x = xl[0]
        x["context"] = {"verdict": "caution", "call": "doubt", "by": "desk", "reason": "rotation"}
        page = G.context_page([x])
        self.assertEqual(page["football|h0|a0"]["call"], "doubt")


if __name__ == "__main__":
    unittest.main()
