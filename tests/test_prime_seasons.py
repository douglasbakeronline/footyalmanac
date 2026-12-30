"""tools/prime_seasons.py (1 Dec 2026): Prime's football rule on football-data
seasons. The price band reads the model's pick (never the draw), both ends
in; the cuts; the level-stake return at the average and the best price; the
pre-registered gate."""
import json, os, sys, tempfile, unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, "tools"))
import prime_seasons as P


def row(avg, result, mx=None, date="2025-09-01", home="A", away="B"):
    return {"code": "en.1", "date": date, "time": None, "home": home, "away": away, "avg": avg, "max": mx, "close": None, "result": result}


def leg(model=0.82, fair=0.78, price=1.25, best=None, won=True, opp=10.0, date="2025-09-01"):
    return {"date": date, "model": model, "fair": fair, "price": price, "best": best or price, "won": won, "opp": opp}


class Legs(unittest.TestCase):
    def test_band_reads_the_models_pick(self):
        pairs = [((0.82, 0.12, 0.06), row([1.25, 6.0, 11.0], 0, [1.28, 6.5, 12.0])),     # home pick in the band
                 ((0.10, 0.15, 0.75), row([9.0, 5.5, 1.33], 1)),                         # away pick, drew: a loss
                 ((0.82, 0.12, 0.06), row([1.09, 9.0, 21.0], 0)),                        # under the band
                 ((0.60, 0.25, 0.15), row([1.41, 4.5, 7.5], 0)),                         # over it
                 ((0.30, 0.40, 0.30), row([1.30, 5.0, 9.0], 0))]                         # the model picks the draw
        L = P.prime_legs(pairs)
        self.assertEqual([(l["side"], l["price"], l["won"]) for l in L], [("h", 1.25, True), ("a", 1.33, False)])
        self.assertEqual(L[0]["best"], 1.28); self.assertEqual(L[0]["opp"], 11.0)
        self.assertEqual(L[1]["opp"], 9.0)                                               # the home side's price for an away pick

    def test_both_ends_in(self):
        self.assertTrue(P.in_band(1.10)); self.assertTrue(P.in_band(1.40))
        self.assertFalse(P.in_band(1.09)); self.assertFalse(P.in_band(1.41)); self.assertFalse(P.in_band(None))

    def test_the_page_and_the_tool_agree(self):
        with open(os.path.join(HERE, "index.html"), encoding="utf-8") as f: page = f.read()
        self.assertIn("const PRIME = {conf: 80, lo: 1.10, hi: 1.40", page)
        self.assertEqual(P.PRICE, (1.10, 1.40)); self.assertEqual(P.MODEL_MIN, 0.795)


class Cuts(unittest.TestCase):
    def test_cuts(self):
        L = [leg(0.82, 0.78, opp=10.0), leg(0.80, 0.70, opp=6.0), leg(0.77, 0.76, opp=12.0), leg(0.60, 0.72, opp=7.0)]
        n = {k: v["n"] for k, v in P.cuts_of(L).items()}
        self.assertEqual(n, {"band": 4, "prime": 2, "primeOpp9": 1, "primeNear": 1, "opp9": 2, "model75": 1, "agree80": 0, "doubt80": 2, "agree75": 2})

    def test_return_at_average_and_best(self):
        L = [leg(price=1.20, best=1.25, won=True), leg(price=1.30, best=1.30, won=False), leg(price=1.40, best=1.50, won=True, date="2025-09-02")]
        s = P.summary(L)
        self.assertEqual((s["n"], s["won"]), (3, 2))
        self.assertAlmostEqual(s["roi"], round((1.20 + 1.40) / 3 - 1, 4))
        self.assertAlmostEqual(s["roiBest"], round((1.25 + 1.50) / 3 - 1, 4))
        self.assertEqual(P.summary([]), {"n": 0})

    def test_p_loss_resamples_days(self):
        win = [leg(price=1.2, won=True, date=f"2025-09-{d:02d}") for d in range(1, 11)]
        self.assertEqual(P.p_loss(win, "price", n=200), 0.0)                             # every day a winner
        self.assertEqual(P.p_loss([leg(won=False)], "price", n=200), 1.0)
        self.assertIsNone(P.p_loss([], "price"))


class Gate(unittest.TestCase):
    def cut(self, n, roi, p):
        return {"n": n, "roiBest": roi, "pLossBest": p}

    def per(self, rois, n=60):
        return {f"s{i}": {k: self.cut(n, r, 0.2) for k in P.CUTS} for i, r in enumerate(rois)}

    def test_holds(self):
        v = P.verdict(self.per([0.03, 0.02, 0.04, -0.01, 0.05]), {k: self.cut(300, 0.03, 0.05) for k in P.CUTS})
        self.assertTrue(v["prime"]["holds"]); self.assertEqual((v["prime"]["seasonsAhead"], v["prime"]["seasonsRead"]), (4, 5))

    def test_each_condition_alone_fails(self):
        good = {k: self.cut(300, 0.03, 0.05) for k in P.CUTS}
        four = self.per([0.03, 0.02, 0.04, -0.01, 0.05])
        self.assertFalse(P.verdict(four, {k: self.cut(249, 0.03, 0.05) for k in P.CUTS})["prime"]["holds"])     # too few legs
        self.assertFalse(P.verdict(four, {k: self.cut(300, -0.01, 0.05) for k in P.CUTS})["prime"]["holds"])    # no return
        self.assertFalse(P.verdict(four, {k: self.cut(300, 0.03, 0.11) for k in P.CUTS})["prime"]["holds"])     # too likely luck
        self.assertFalse(P.verdict(self.per([0.03, 0.02, -0.04, -0.01, 0.05]), good)["prime"]["holds"])         # three seasons of five
        self.assertFalse(P.verdict(self.per([0.03, 0.02, 0.04, 0.01, 0.05], n=19), good)["prime"]["holds"])     # no season with enough legs


class History(unittest.TestCase):
    def test_from_history_keeps_the_band(self):
        d = {"seasons": {"fit": {"season": "2025-26", "legs": [leg(price=1.15), leg(price=1.55), leg(price=1.40)]},
                         "check": {"season": "2026-27", "legs": [leg(price=1.20)]}, "x": {"season": "2022-23", "error": "none"}}}
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f: json.dump(d, f)
        try:
            got = P.from_history(f.name)
        finally:
            os.unlink(f.name)
        self.assertEqual({s: len(L) for s, L in got.items()}, {"2025-26": 2, "2026-27": 1})
        rep = P.report_of(got, partial=True)
        self.assertTrue(rep["partial"]); self.assertEqual(rep["pooled"]["band"]["n"], 3)


class Slips(unittest.TestCase):
    """30 Dec 2026: one slip a day from a cut's picks."""
    L = lambda self, m, px, won=True, d="2026-01-01": {"date": d, "model": m, "fair": m, "price": px, "best": px, "won": won}

    def test_strongest_first_and_none_when_short(self):
        day = [self.L(.8, 1.2), self.L(.9, 1.1), self.L(.85, 1.3, False)]
        got = P.slips(day, 2, None)
        self.assertEqual([(round(x["price"], 2), x["won"]) for x in got], [(1.43, False)])
        self.assertEqual(P.slips(day, None, 1.4)[0]["price"], P.slips(day, 2, None)[0]["price"])
        self.assertEqual(P.slips(day, None, 3.0), [])


if __name__ == "__main__":
    unittest.main()
