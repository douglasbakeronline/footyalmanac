"""The builder's choice row of the decisions table: the Card's chosen legs
against the other legs the live rule admitted on the same days
(card_review_post.builder_tally, 8 Dec 2026,
claude/card-builder-choice-2026-12-08.md)."""
import os, sys, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "tools"))
sys.path.insert(0, os.path.dirname(HERE))
import card_review_post as C


def leg(home, result="won", conf=0.72, o=1.45, date="2026-12-09"):
    return {"sport": "football", "comp": "en.1", "date": date, "conf": conf, "result": result, "celtic": False,
            "home": home, "away": home + " B", "pick": home, "side": "h", "first": {"o": o}}


def rec(*homes, rule=14, name="Card 2x", wide=False):
    return {"days": [{"date": "2026-12-09", "groups": [
        {"name": name, "rule": rule, "wide": wide,
         "legs": [{"event": f"{h} v {h} B", "pick": h} for h in homes]}]}]}


class TestBuilderTally(unittest.TestCase):
    def test_splits_chosen_from_the_rest(self):
        rows = [leg("A", "lost"), leg("B", "lost"), leg("C"), leg("D"), leg("E")]
        t = C.builder_tally(rows, rec("A", "B"), since="2026-12-08", perms=500)
        self.assertEqual(t["chosen"]["n"], 2)
        self.assertEqual(t["chosen"]["landed"], 0)
        self.assertEqual(t["other"]["n"], 3)
        self.assertEqual(t["other"]["landed"], 3)
        self.assertEqual(t["days"], 1)
        # two losers among five legs: a random pair is as bad 1 time in 10
        self.assertAlmostEqual(t["p"], 0.1, delta=0.05)

    def test_window_and_wider_rule(self):
        rows = [leg("A", date="2026-12-01"), leg("B")]
        self.assertEqual(C.builder_tally(rows, rec("A"), since="2026-12-08"), {})   # chosen leg before the window
        self.assertEqual(C.builder_tally(rows, rec("B", wide=True), since="2026-12-08"), {})   # the wider rule is not the Card's choice

    def test_deterministic(self):
        rows = [leg(h, "lost" if i % 3 == 0 else "won") for i, h in enumerate("ABCDEFGHIJ")]
        a = C.builder_tally(rows, rec("A", "D", "G"), since="2026-12-08", perms=300)
        b = C.builder_tally(rows, rec("A", "D", "G"), since="2026-12-08", perms=300)
        self.assertEqual(a, b)

    def test_price_chance_beside_the_model(self):
        # 18 Dec 2026: each side carries the first price's implied chance, so the
        # row tells a shortfall against the model from one against the market
        rows = [leg("A", "lost", o=1.35), leg("B", "lost", o=1.60), leg("C", o=1.80)]
        t = C.builder_tally(rows, rec("A", "B"), since="2026-12-08", perms=50)
        self.assertAlmostEqual(t["chosen"]["price"], 1 / 1.35 + 1 / 1.60, places=2)
        self.assertAlmostEqual(t["other"]["price"], 1 / 1.80, places=2)
        self.assertLess(t["chosen"]["zPrice"], 0)

    def test_missing_inputs(self):
        self.assertEqual(C.builder_tally([], rec("A")), {})
        self.assertEqual(C.builder_tally([leg("A")], {}), {})


class TestBuilderRow(unittest.TestCase):
    def rows(self, builder):
        return [r for r in C.decisions_section({}, {}, today_="2026-12-09", builder=builder) if "builder's choice" in r]

    def read(self, n, landed, model, p):
        return {"chosen": {"n": n, "landed": landed, "model": model, "z": -2.0, "ret": -0.2},
                "other": {"n": 200, "landed": 140, "model": 140.0, "z": 0.0, "ret": 0.0}, "days": 30, "p": p,
                "since": C.BUILDER_FROM}

    def test_waiting_under_the_count(self):
        r = self.rows({"forward": self.read(60, 35, 45.0, 0.01), "window": {}})
        self.assertEqual(len(r), 1)
        self.assertIn("| waiting |", r[0])

    def test_due_when_crossed(self):
        r = self.rows({"forward": self.read(110, 70, 82.0, 0.04), "window": {}})
        self.assertIn("**due**", r[0])

    def test_not_due_when_random_does_as_badly(self):
        r = self.rows({"forward": self.read(110, 78, 82.0, 0.25), "window": {}})
        self.assertIn("| waiting |", r[0])

    def test_window_shown_before_the_line_has_legs(self):
        r = self.rows({"forward": {}, "window": dict(self.read(56, 33, 41.9, 0.12), since="2026-10-29")})
        self.assertIn("none settled", r[0])
        self.assertIn("from 2026-10-29", r[0])

    def test_row_names_the_price(self):
        b = self.read(60, 35, 45.0, 0.01)
        b["chosen"].update(price=43.0, zPrice=-2.5)
        r = self.rows({"forward": b, "window": {}})
        self.assertIn("the price's 43.0 (z -2.50)", r[0])

    def test_row_without_a_price_reads_as_before(self):
        r = self.rows({"forward": self.read(60, 35, 45.0, 0.01), "window": {}})
        self.assertNotIn("the price's", r[0])

    def test_no_row_without_a_read(self):
        self.assertEqual(self.rows(None), [])
        self.assertEqual(self.rows({"forward": {}, "window": {}}), [])


if __name__ == "__main__":
    unittest.main()
