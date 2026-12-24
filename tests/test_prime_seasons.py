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
        self.assertEqual(n, {"band": 4, "prime": 2, "primeOpp9": 1, "primeNear": 1, "opp9": 2, "model75": 1,
                             "homeFav": 0, "awayFav": 0, "homeShort": 0, "homeLong": 0})   # no side on these legs

    def test_home_banker_cut(self):
        ok = P.CUTS["homeFav"]
        self.assertTrue(ok(dict(leg(price=1.20, opp=9.0), side="h"))); self.assertTrue(ok(dict(leg(price=1.30), side="h")))
        for l in (dict(leg(price=1.19), side="h"), dict(leg(price=1.31), side="h"), dict(leg(opp=8.99), side="h"), dict(leg(), side="a"), dict(leg(opp=None), side="h")):
            self.assertFalse(ok(l))

    def test_handicap(self):
        self.assertEqual(P.ah_return(2, -1.5, 1.9), 1.9); self.assertEqual(P.ah_return(1, -1.5, 1.9), 0.0)
        self.assertEqual(P.ah_return(1, -1.0, 1.9), 1.0)                                  # a push
        self.assertAlmostEqual(P.ah_return(1, -1.25, 1.9), 0.5)                           # half push, half lost
        self.assertAlmostEqual(P.ah_return(2, -1.75, 1.9), 1.45)                          # half won, half push
        r = dict(row([1.25, 6.0, 11.0], 0), goals=[3, 0], ah={"line": -1.5, "avg": [1.9, 1.95], "max": [1.95, 2.0]})
        d = P.by_distance(r, 0); self.assertEqual((d["margin"], d["ahRet"], d["ahRetBest"]), (3, 1.9, 1.95))
        self.assertEqual(P.by_distance(r, 2)["ahLine"], 1.5)                              # the away side gets the start
        self.assertEqual(P.by_distance(row([1.25, 6, 11], 0), 0), {})

    def test_home_gate_leaves_this_season_out(self):
        L = lambda s, won: [dict(leg(won=won or i % 10 > 0, price=1.25, date=f"{s[:4]}-10-{i % 28 + 1:02d}"), side="h") for i in range(60)]
        by = {s: L(s, False) for s in P.HOME_TEST}
        self.assertTrue(P.home_verdict(by)["holds"]); self.assertEqual(P.home_verdict(by)["n"], 240)
        self.assertEqual(P.home_verdict({**by, "2026-27": L("2026", True)})["n"], 240)
        self.assertFalse(P.home_verdict({k: by[k] for k in P.HOME_TEST[:3]})["holds"])     # too few legs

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


if __name__ == "__main__":
    unittest.main()
