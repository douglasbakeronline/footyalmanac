"""racing.py helpers the main racing tests leave bare: number and key reading,
region filter, runner reading, the model's small functions, tip and skip rules."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import racing  # noqa: E402


def row(p=0.4, price=3.0, form="1-2311", mkt=0.3, place=0.7, horse="A", **kw):
    d = {"horse": horse, "id": horse, "p": p, "price": price, "mkt": mkt, "form": form,
         "place": place, "book": "Book A"}
    d.update(kw)
    return d


def race(field=8, places=3):
    return {"field": field, "places": places}


class Reading(unittest.TestCase):
    def test_num(self):
        self.assertEqual(racing._num("1,234.5"), 1234.5)
        self.assertEqual(racing._num(3), 3.0)
        for bad in (None, "", "-", "abc"):
            self.assertIsNone(racing._num(bad))

    def test_first_skips_empty_and_non_dicts(self):
        self.assertEqual(racing._first({"a": "", "b": None, "c": 0}, "a", "b", "c"), 0)
        self.assertIsNone(racing._first({"a": ""}, "a"))
        self.assertIsNone(racing._first(None, "a"))

    def test_in_regions(self):
        self.assertTrue(racing.in_regions({"region": "GB"}))
        self.assertTrue(racing.in_regions({"region": "ire"}))
        self.assertTrue(racing.in_regions({}))
        self.assertFalse(racing.in_regions({"region": "USA"}))

    def test_runner_of(self):
        r = racing.runner_of({
            "horse_id": 7, "horse": "Fast Horse (IRE)", "ofr": "120", "status": "NR",
            "odds": [{"bookmaker": "A", "decimal": "3.5"}, {"book": "B", "dec": 1.0},
                     {"decimal": "x"}, {"dec": "4"}],
            "trainer_14_days": {"percent": "22"}})
        self.assertEqual(r["id"], "7")
        self.assertEqual(r["horse"], "Fast Horse")
        self.assertEqual(r["or"], 120.0)
        self.assertEqual(r["t14"], 22.0)
        self.assertTrue(r["nr"])
        # prices at or under evens-of-nothing (1.0) and unreadable ones are dropped
        self.assertEqual([o["dec"] for o in r["odds"]], [3.5, 4.0])
        self.assertFalse(racing.runner_of({"horse": "X"})["nr"])

    def test_cards_and_results_payloads(self):
        self.assertEqual(racing.cards_of({"racecards": [1]}), [1])
        self.assertEqual(racing.cards_of({"races": [2]}), [2])
        self.assertEqual(racing.cards_of({}), [])
        self.assertEqual(racing.results_of({"results": [3], "races": [4]}), [3])
        self.assertEqual(racing.results_of({"races": [4]}), [4])


class Model(unittest.TestCase):
    def test_z_scores(self):
        self.assertEqual(racing._z([1.0]), [0.0])
        self.assertEqual(racing._z([2.0, 2.0]), [0.0, 0.0])
        z = racing._z([1.0, 3.0, None])
        self.assertAlmostEqual(z[0], -1.0)
        self.assertAlmostEqual(z[1], 1.0)
        self.assertEqual(z[2], -0.5)

    def test_fresh_score_bands(self):
        self.assertIsNone(racing.fresh_score(None))
        got = [racing.fresh_score(d) for d in (3, 7, 45, 46, 90, 91, 180, 181)]
        self.assertEqual(got, [0.6, 1.0, 1.0, 0.75, 0.75, 0.5, 0.5, 0.3])

    def test_softmax_sums_to_one_and_is_stable(self):
        p = racing.softmax([1000.0, 1001.0, 999.0])
        self.assertAlmostEqual(sum(p), 1.0)
        self.assertEqual(p.index(max(p)), 1)

    def test_market_fair_and_best_price(self):
        r = {"odds": [{"dec": 2.0, "book": "A"}, {"dec": 4.0, "book": "B"}]}
        self.assertAlmostEqual(racing.market_fair(r), 1 / 3.0)
        self.assertEqual(racing.best_price(r), (4.0, "B"))
        self.assertIsNone(racing.market_fair({"odds": []}))
        self.assertEqual(racing.best_price({"odds": []}), (None, None))


class Tips(unittest.TestCase):
    def test_tip_for_win(self):
        t = racing.tip_for(race(), [row(p=0.40, price=3.0), row(p=0.2, price=6.0, horse="B")])
        self.assertEqual(t["bet"], "win")
        self.assertEqual(t["edge"], 0.2)
        self.assertEqual(t["danger"]["horse"], "B")
        self.assertEqual(t["take"], round(1.04 / 0.40, 2))

    def test_tip_for_each_way(self):
        t = racing.tip_for(race(), [row(p=0.30, price=5.0, place=0.6)])
        self.assertEqual(t["bet"], "each-way")
        self.assertIsNone(t["danger"])
        # a win bet when the places are too few or the place chance weak
        self.assertEqual(racing.tip_for(race(places=1), [row(p=0.30, price=5.0)])["bet"], "win")
        self.assertEqual(racing.tip_for(race(), [row(p=0.30, price=5.0, place=0.3)])["bet"], "win")

    def test_tip_for_refusals(self):
        self.assertIsNone(racing.tip_for(race(), []))
        self.assertIsNone(racing.tip_for(race(field=17), [row()]))
        self.assertIsNone(racing.tip_for(race(field=2), [row()]))
        self.assertIsNone(racing.tip_for(race(), [row(price=None)]))
        self.assertIsNone(racing.tip_for(race(), [row(mkt=None)]))
        self.assertIsNone(racing.tip_for(race(), [row(form="1")]))          # one run
        self.assertIsNone(racing.tip_for(race(), [row(p=0.21, price=9.0)]))  # under the chance bar
        self.assertIsNone(racing.tip_for(race(), [row(p=0.40, price=2.6)]))  # edge 0.04 < 0.08

    def test_skip_reason_matches_refusals(self):
        self.assertEqual(racing.skip_reason(race(), []), "no runners")
        self.assertIn("too big a field", racing.skip_reason(race(field=20), [row()]))
        self.assertIn("no bookmaker price", racing.skip_reason(race(), [row(price=None)]))
        self.assertIn("too little form", racing.skip_reason(race(), [row(form="")]))
        self.assertIn("no horse clear", racing.skip_reason(race(), [row(p=0.18)]))
        self.assertIn("priced about right", racing.skip_reason(race(), [row(p=0.40, price=2.6)]))

    def test_day_tips_cap_keeps_most_likely(self):
        races = [{"id": f"r{i}", "tip": {"p": 0.3 + i * 0.01}, "skip": ""} for i in range(8)]
        kept = racing.day_tips(races)
        self.assertEqual(len(kept), racing.MAX_TIPS)
        self.assertEqual(kept[0]["id"], "r7")
        dropped = [r for r in races if r["tip"] is None]
        self.assertEqual({r["id"] for r in dropped}, {"r0", "r1"})
        self.assertTrue(all("stronger tip" in r["skip"] for r in dropped))


class Grading(unittest.TestCase):
    def test_finish_of(self):
        self.assertEqual(racing.finish_of(" 2 "), 2)
        self.assertEqual(racing.finish_of(3), 3)
        for bad in (None, "PU", "", "F"):
            self.assertIsNone(racing.finish_of(bad))

    def test_result_of_prefers_bsp(self):
        rid, fin, sp = racing.result_of({"race_id": "r1", "runners": [
            {"horse_id": "a", "position": "1", "sp_dec": "3.0", "bsp": "3.4"},
            {"horse_id": "b", "position": "PU", "sp_dec": "5.0"}]})
        self.assertEqual(rid, "r1")
        self.assertEqual(fin, {"a": 1, "b": None})
        self.assertEqual(sp, {"a": 3.4, "b": 5.0})

    def test_settle(self):
        win = {"bet": "win", "price": 4.0}
        self.assertEqual(racing.settle(win, 1, 3, 0.2), 3.0)
        self.assertEqual(racing.settle(win, 2, 3, 0.2), -1.0)
        self.assertIsNone(racing.settle(win, 1, 3, 0.2, nr=True))
        ew = {"bet": "each-way", "price": 5.0}
        self.assertEqual(racing.settle(ew, 1, 3, 0.25), round(0.5 * 4 + 0.5 * 4 * 0.25, 3))
        self.assertEqual(racing.settle(ew, 3, 3, 0.25), round(-0.5 + 0.5 * 4 * 0.25, 3))
        self.assertEqual(racing.settle(ew, None, 3, 0.25), -1.0)


if __name__ == "__main__":
    unittest.main()
