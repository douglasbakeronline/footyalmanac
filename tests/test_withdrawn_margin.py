"""8 Dec 2026: a withdrawn Card group keeps how far outside the rule its
pick fell (groupings.miss_of, the re-check log's `miss`, publog's `goneMiss`),
and the review reads the named hold band `hold1` (value demand missed by under
one point) on those groups alone. claude/card-withdrawn-margin-2026-12-08.md."""
import json, os, sys, tempfile, unittest
from datetime import datetime, timedelta, timezone
from unittest import mock
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import groupings as G
import publog as P
import card_review_post as C


def board(day):
    L = []
    for i in range(3):
        o = 1.30
        l = {"pick": f"P{i}", "sport": "football", "code": "en.1", "odds": o, "fair": round(1 / o * 0.95, 3),
             "pModel": 0.86 - i * 0.02, "pTested": 0.86, "hit": 0.86, "why": None, "opp": 6.0, "draw": 4.0,
             "est": False, "event": f"H{i} v A{i}", "comp": f"c{i}", "date": day, "margin": 1.0,
             "when": f"{day}T15:{i:02d}:00Z", "implied": round(1 / o, 4)}
        l["p"] = l["fair"]
        L.append(G.honest(l))
    return L


class Recheck(unittest.TestCase):
    def setUp(self):
        for k, v in (("CARD_SPAN", False), ("CARD_CORE_ONLY", False), ("CARD_MODEL_EDGE", 0.0)):
            p = mock.patch.object(G, k, v); p.start(); self.addCleanup(p.stop)

    def test_value_miss_kept_with_its_margin(self):
        day = (datetime.now(timezone.utc) + timedelta(days=2)).astimezone(G.UK).date().isoformat()
        L = board(day)
        g = G.best_card(L, set(), datetime.now(timezone.utc), "Card 2x")
        self.assertIsNotNone(g)
        held = g["legs"][0]["pick"]
        # the bookmakers now rate the pick 0.4 points above the model
        L2 = [dict(l, fair=round(l["pModel"] + 0.004, 4)) if l["pick"] == held else l for l in L]
        miss = []
        g2, why = G.recheck_card(g, L2, miss)
        self.assertIsNone(g2); self.assertTrue(why)
        (m,) = miss
        self.assertEqual((m["pick"], m["cond"]), (held, "value"))
        self.assertAlmostEqual(m["gap"], -0.4, places=2)
        self.assertEqual(C.hold_band(miss), "sub1")
        # still passing: nothing kept, and the old call shape still works
        miss = []
        self.assertIsNotNone(G.recheck_card(g, L, miss)[0]); self.assertEqual(miss, [])
        self.assertIsNotNone(G.recheck_card(g, L)[0])

    def test_off_the_board(self):
        day = (datetime.now(timezone.utc) + timedelta(days=2)).astimezone(G.UK).date().isoformat()
        L = board(day)
        g = G.best_card(L, set(), datetime.now(timezone.utc), "Card 2x")
        miss = []
        G.recheck_card(g, [l for l in L if l["pick"] != g["legs"][0]["pick"]], miss)
        self.assertEqual(miss[0]["cond"], "board")
        self.assertEqual(C.hold_band(miss), "other")


class Bands(unittest.TestCase):
    def test_hold_band(self):
        self.assertIsNone(C.hold_band([]))
        self.assertEqual(C.hold_band([{"cond": "value", "gap": -0.9}, {"cond": "value", "gap": -0.2}]), "sub1")
        self.assertEqual(C.hold_band([{"cond": "value", "gap": -1.0}]), "other")
        self.assertEqual(C.hold_band([{"cond": "value", "gap": -0.3}, {"cond": "board"}]), "other")
        self.assertEqual(C._miss_text({"pick": "X", "cond": "value", "gap": -0.43, "model": 0.646, "fair": 0.6503}),
                         "X missed the value demand by 0.4 point(s) (model 64.6% v the bookmakers' 65.0%)")


def group(picks=("A", "B", "C"), when="2026-12-09T15:00:00Z"):
    return {"name": "Card 2x", "seq": 1, "status": "new", "odds": 2.2, "stake": 2, "p": 0.45, "bookOdds": 2.2,
            "legs": [{"event": f"{p} v X", "pick": p, "sport": "football", "when": when, "odds": 1.3} for p in picks]}


class Publog(unittest.TestCase):
    def test_gone_keeps_why_and_margin(self):
        cov = {"card", "daily", "list", "model", "group"}
        doc = {"day": "2026-12-09", "items": {}}
        og1 = {"rules": {"card": {"rule": 14}}, "days": [{"date": "2026-12-09", "groups": [group()]}]}
        items, _ = P.from_groupings(og1)
        P.merge(doc, items["2026-12-09"], cov, "t1", reasons=P.withdrawals(og1).get("2026-12-09"))
        entry = {"at": "c2", "name": "Card 2x", "picks": ["C", "A", "B"], "why": ["A: the model (64%) sees no value at the bookmakers' 65%"],
                 "miss": [{"pick": "A", "cond": "value", "gap": -0.4}]}
        stale = dict(entry, at="c1", why=["old"])          # an earlier build's entry is not this withdrawal
        og2 = {"days": [{"date": "2026-12-09", "checked": "c2", "groups": [], "log": [stale, entry]}]}
        P.merge(doc, {}, cov, "t2", reasons=P.withdrawals(og2).get("2026-12-09"))
        (e,) = doc["items"].values()
        self.assertEqual(e["gone"], "t2")
        self.assertEqual(e["goneWhy"], entry["why"]); self.assertEqual(e["goneMiss"], entry["miss"])
        # no matching entry: gone with no reasons
        doc2 = {"day": "2026-12-09", "items": {}}
        P.merge(doc2, items["2026-12-09"], cov, "t1")
        P.merge(doc2, {}, cov, "t2", reasons={})
        (e2,) = doc2["items"].values()
        self.assertEqual(e2["gone"], "t2"); self.assertNotIn("goneMiss", e2)


class Review(unittest.TestCase):
    def _pub(self, t, items):
        os.makedirs(os.path.join(t, "published"))
        with open(os.path.join(t, "published", "2026-12-09.json"), "w") as f:
            json.dump({"day": "2026-12-09", "items": items}, f)

    def test_named_banded_and_tallied(self):
        g = group()
        items = {
            "card|a": {"kind": "card", "source": "build", "firstSeen": "2026-12-08T09:00:00Z", "builds": 3,
                       "start": "2026-12-09T15:00:00Z", "gone": "2026-12-08T20:00:00Z", "last": g,
                       "goneMiss": [{"pick": "A", "cond": "value", "gap": -0.43, "model": 0.646, "fair": 0.6503}]},
            "card|b": {"kind": "card", "source": "build", "firstSeen": "2026-12-08T09:00:00Z", "builds": 3,
                       "start": "2026-12-09T15:00:00Z", "gone": "2026-12-08T21:00:00Z", "last": group(("D", "E", "F")),
                       "goneMiss": [{"pick": "D", "cond": "value", "gap": -3.2, "model": 0.61, "fair": 0.642}]}}
        rows = [{"pick": p, "start": "2026-12-09T15:00:00Z", "result": "won"} for p in "ABCDEF"]
        with tempfile.TemporaryDirectory() as t:
            self._pub(t, items)
            w = C.withdrawn_card_groups(t, ["2026-12-09"], now="2026-12-10T09:00:00Z")
            self.assertEqual(sorted(x["band"] for x in w), ["other", "sub1"])
            self.assertIn("A missed the value demand by 0.4 point(s)", next(x["why"] for x in w if x["band"] == "sub1"))
            tally = C.withdrawn_tally(t, today_="2026-12-10", now="2026-12-10T09:00:00Z", ledger=rows)
        self.assertEqual((tally["groups"], tally["margined"]), (2, 2))
        self.assertEqual((tally["sub1"]["groups"], tally["sub1"]["settled"], tally["sub1"]["won"]), (1, 1, 1))
        out = "\n".join(C.decisions_section({}, {}, today_="2026-12-10", withdrawn=tally))
        self.assertIn("| Hold band `hold1` (value demand missed by under 1 point) |", out)
        self.assertIn("2 withdrawal(s) with a margin, 1 under 1 point; 1 of 1 won v 0.45 expected", out)
        due = dict(tally, sub1=dict(tally["sub1"], settled=10, won=6, expected=5.0))
        self.assertIn("**due**", "\n".join(C.decisions_section({}, {}, today_="2026-12-10", withdrawn=due)))


if __name__ == "__main__":
    unittest.main()
