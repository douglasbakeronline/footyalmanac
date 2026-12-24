"""The learning loop (learn.py, 9 Dec 2026): what it learns, when it switches a
correction on, and what the hook hands a pipeline."""
import math, os, random, sys, unittest
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import learn


def _days(n, last=date(2026, 12, 9)):
    return [(last - timedelta(days=n - 1 - i)).isoformat() for i in range(n)]


def _picks(days, per_day, true_shift, rng, fam="x"):
    """Model picks whose real chance is the quoted one moved by true_shift in the log-odds."""
    rows = []
    for d in days:
        for _ in range(per_day):
            p = rng.uniform(0.55, 0.9)
            real = learn._sig(learn._logit(p) + true_shift)
            rows.append({"date": d, "fam": fam, "p": p, "y": 1 if rng.random() < real else 0})
    return rows


def _priced(days, per_day, rng, market_knows=True, fam="x"):
    """Two-way games: one forecaster sees the real chance, the other a noisy copy."""
    rows = []
    for d in days:
        for _ in range(per_day):
            real = rng.uniform(0.15, 0.85)
            noisy = learn._sig(learn._logit(real) + rng.gauss(0, 0.9))
            pk, pm = (real, noisy) if market_knows else (noisy, real)
            rows.append({"date": d, "fam": fam, "pm": [pm, 1 - pm], "pk": [pk, 1 - pk],
                         "out": 0 if rng.random() < real else 1})
    return rows


class Pieces(unittest.TestCase):
    def test_fair_home_shares_out_the_margin(self):
        f = learn.fair_home({"mlH": -200, "mlA": 170})
        self.assertAlmostEqual(f, (200 / 300) / (200 / 300 + 100 / 270), places=6)
        self.assertAlmostEqual(learn.fair_home({"mlH": -110, "mlA": -110}), 0.5, places=6)

    def test_fair_home_needs_both_lines(self):
        for line in (None, {}, {"mlH": -200}, {"mlA": 150}, {"spread": -3.5}, {"mlH": 0, "mlA": 100}, "x"):
            self.assertIsNone(learn.fair_home(line))

    def test_shift_never_turns_a_pick_round(self):
        self.assertEqual(learn.shift(0.52, -1.0), 0.5)
        self.assertGreater(learn.shift(0.7, 0.2), 0.7)
        self.assertLess(learn.shift(0.7, -0.2), 0.7)

    def test_shift_moves_a_football_pick_under_evens(self):
        # with the draw in play a pick can sit at 42%: it is moved, not lifted to evens
        self.assertAlmostEqual(learn.shift(0.42, 0.1), learn._sig(learn._logit(0.42) + 0.1), places=9)
        self.assertLess(learn.shift(0.42, 0.1), 0.5)

    def test_pool_ends_and_sum(self):
        pm, pk = [0.5, 0.3, 0.2], [0.6, 0.25, 0.15]
        for a, b in zip(learn.pool(pm, pk, 0.0), pm): self.assertAlmostEqual(a, b, places=6)
        for a, b in zip(learn.pool(pm, pk, 1.0), pk): self.assertAlmostEqual(a, b, places=6)
        mid = learn.pool(pm, pk, 0.5)
        self.assertAlmostEqual(sum(mid), 1.0, places=9)
        self.assertTrue(0.5 < mid[0] < 0.6)


class SportsHook(unittest.TestCase):
    """sports.py's side: the row it publishes, and the model's number the groups keep."""
    CFG = {"rule": learn.RULE, "families": {"ncaab": {"offset": {"applied": False},
                                                       "market": {"applied": True, "w": 1.0}}}}

    def test_a_row_rated_from_the_line_keeps_the_models_call(self):
        import sports
        g = {"hn": "New Haven", "an": "NJIT", "line": {"mlH": -115, "mlA": -105}}
        ph, extra = sports.rated("ncaab", 0.8649, g, self.CFG)
        self.assertAlmostEqual(ph, 0.5108, places=3)
        self.assertEqual(extra["model"], {"pHome": 0.8649, "pick": "New Haven", "confidence": 0.8649})
        self.assertEqual(extra["rated"]["by"], "bookmakers")
        self.assertNotIn("model", extra["rated"])

    def test_the_pick_can_turn_round_and_the_row_says_so(self):
        import sports
        g = {"hn": "Home", "an": "Away", "line": {"mlH": 320, "mlA": -410}}
        ph, extra = sports.rated("ncaab", 0.55, g, self.CFG)
        self.assertLess(ph, 0.5)
        self.assertEqual(extra["model"]["pick"], "Home")

    def test_no_line_or_no_learning_leaves_the_row_alone(self):
        import sports
        self.assertEqual(sports.rated("ncaab", 0.7, {"hn": "a", "an": "b"}, self.CFG), (0.7, {}))
        self.assertEqual(sports.rated("ncaab", 0.7, {"hn": "a", "an": "b", "line": {"mlH": -200, "mlA": 170}}, {}), (0.7, {}))
        self.assertEqual(sports.rated("nba", 0.7, {"hn": "a", "an": "b", "line": {"mlH": -200, "mlA": 170}}, self.CFG), (0.7, {}))

    def test_a_line_that_is_not_a_book_is_ignored(self):
        self.assertIsNone(learn.fair_home({"mlH": 300, "mlA": 300}))      # both long: sums to 0.5
        self.assertIsNone(learn.fair_home({"mlH": -900, "mlA": -900}))    # both short: sums to 1.8
        self.assertIsNotNone(learn.fair_home({"mlH": -3600, "mlA": 1500}))

    def test_the_groups_keep_the_models_number_for_the_published_pick(self):
        import groupings
        row = {"home": "A", "away": "B", "pick": "A", "confidence": 0.51, "model": {"pHome": 0.86}}
        self.assertAlmostEqual(groupings.model_p(row), 0.86)
        turned = {"home": "A", "away": "B", "pick": "B", "confidence": 0.77, "model": {"pHome": 0.55}}
        self.assertAlmostEqual(groupings.model_p(turned), 0.45)
        self.assertEqual(groupings.model_p({"home": "A", "away": "B", "pick": "A", "confidence": 0.7}), 0.7)

    def test_a_leg_carries_the_page_rating_and_says_when_the_model_backs_the_other_side(self):
        import groupings
        same = {"home": "A", "away": "B", "pick": "A", "confidence": 0.51, "rated": {"by": "bookmakers"},
                "model": {"pHome": 0.86, "pick": "A"}}
        self.assertEqual(groupings.rated_bits(same), {"pRated": 0.51})
        turned = {"home": "A", "away": "B", "pick": "B", "confidence": 0.92, "rated": {"by": "bookmakers"},
                  "model": {"pHome": 0.70, "pick": "A"}}
        self.assertEqual(groupings.rated_bits(turned), {"pRated": 0.92, "turned": True})
        self.assertEqual(groupings.rated_bits({"home": "A", "away": "B", "pick": "A", "confidence": 0.7}), {})

    def test_no_card_takes_a_leg_the_model_does_not_back(self):
        import groupings
        leg = {"sport": "nba", "list": True, "reserve": False, "pModel": 0.30, "pRated": 0.92, "turned": True,
               "event": "A v B", "pick": "B", "odds": 1.3, "when": "2099-01-01T00:00:00Z"}
        self.assertIsNone(groupings.daily_tier(leg))
        self.assertEqual(groupings.daily_tier(dict(leg, turned=False)), "list")
        from datetime import datetime, timezone
        after = datetime(2026, 12, 9, tzinfo=timezone.utc)
        legs = [dict(leg, event=f"E{i}", pick=f"P{i}") for i in range(6)]
        self.assertIsNone(groupings.list_group(legs, set(), after))

    def test_the_context_floors_and_the_briefing_read_the_page_rating(self):
        import groupings, notify
        leg = {"reserve": True, "pModel": 0.55, "pRated": 0.78, "odds": 1.4}
        self.assertEqual(groupings.rated_p(leg), 0.78)
        self.assertTrue(groupings.cx_wanted(leg))
        self.assertTrue(groupings.cx_desk(leg))
        self.assertFalse(groupings.cx_desk({"reserve": True, "pModel": 0.55}))
        self.assertEqual(notify._rated(leg), 0.78)
        self.assertEqual(notify._rated({"pModel": 0.66}), 0.66)

    def test_the_ledger_keeps_the_models_chance_for_a_re_rated_pick(self):
        import ledger
        g = {"sport": "ncaab", "when": "2026-12-10T00:00Z", "id": "1", "home": "A", "away": "B", "pick": "B",
             "confidence": 0.92, "rated": {"by": "bookmakers"}, "model": {"pHome": 0.70, "pick": "A"}}
        row = ledger._sport(g)
        self.assertEqual((row["conf"], row["model"]), (0.92, 0.30))
        self.assertNotIn("model", ledger._sport({k: v for k, v in g.items() if k not in ("rated", "model")}))
        self.assertIn("model", ledger.KEEP)


class Gate(unittest.TestCase):
    def test_too_few_picks_never_pass(self):
        judged = [("2026-12-01", 0.7, 0.5, 0.8)] * (learn.MIN_N - 1)
        g = learn.gate(judged)
        self.assertFalse(g["pass"])
        self.assertEqual(g["n"], learn.MIN_N - 1)

    def test_a_clear_gain_over_many_days_passes(self):
        judged = [(d, 0.70, 0.65, 0.8) for d in _days(30) for _ in range(20)]
        g = learn.gate(judged)
        self.assertTrue(g["pass"])
        self.assertAlmostEqual(g["gain"], 0.05, places=4)
        self.assertEqual(g["pWorse"], 0.0)

    def test_worse_fails_and_top_filters(self):
        judged = [(d, 0.60, 0.65, 0.8) for d in _days(30) for _ in range(20)]
        self.assertFalse(learn.gate(judged)["pass"])
        self.assertEqual(learn.gate(judged, top=0.9)["n"], 0)
        self.assertFalse(learn.gate(judged, top=0.9)["pass"])


class Offset(unittest.TestCase):
    def test_an_under_quoting_model_is_corrected_and_passes(self):
        rng = random.Random(3)
        o = learn.learn_offset(_picks(_days(50), 60, 0.5, rng), seed="t")
        self.assertGreater(o["value"], 0.3)
        self.assertTrue(o["pass"])
        self.assertTrue(o["all"]["gain"] > 0 and o["top"]["gain"] > 0)

    def test_a_model_on_quote_is_left_alone(self):
        rng = random.Random(4)
        o = learn.learn_offset(_picks(_days(50), 60, 0.0, rng), seed="t")
        self.assertLess(abs(o["value"]), 0.1)
        self.assertFalse(o["pass"])

    def test_until_reads_the_record_as_it_stood(self):
        rng = random.Random(5)
        rows = _picks(_days(50), 60, 0.5, rng)
        cut = _days(50)[4]
        early = learn.learn_offset(rows, until=cut, seed="t")
        self.assertEqual(early["picks"], 300)          # five days of sixty, nothing after the cut
        self.assertLess(early["all"]["n"], learn.MIN_N)
        self.assertFalse(early["pass"])                # too few judged by then, whatever they showed


class Weight(unittest.TestCase):
    def test_bookmakers_who_know_more_take_the_weight(self):
        rng = random.Random(6)
        w = learn.learn_weight(_priced(_days(40), 40, rng, market_knows=True), seed="t")
        self.assertGreaterEqual(w["w"], 0.8)
        self.assertTrue(w["pass"])

    def test_a_better_model_keeps_the_rating(self):
        rng = random.Random(7)
        w = learn.learn_weight(_priced(_days(40), 40, rng, market_knows=False), seed="t")
        self.assertLessEqual(w["w"], 0.2)
        self.assertFalse(w["pass"])

    def test_nothing_priced(self):
        w = learn.learn_weight([], seed="t")
        self.assertEqual((w["w"], w["priced"], w["pass"]), (0.0, 0, False))


class Rows(unittest.TestCase):
    def test_the_model_rows_keep_the_models_own_number(self):
        graded = {"graded": [
            # rated from the bookmakers: published 0.40 home, the model said 0.70 home; home won
            {"sport": "ncaab", "when": "2026-12-01T00:00Z", "home": "A", "away": "B", "pHome": 0.40,
             "model": {"pHome": 0.70}, "winner": "A"},
            {"sport": "nba", "when": "2026-12-01T00:00Z", "home": "C", "away": "D", "pHome": 0.30, "winner": "D"},
            {"sport": "nba", "when": "2026-12-01T00:00Z", "home": "E", "away": "F", "pHome": 0.6, "winner": None},
        ]}
        rows = learn.model_rows({"rows": []}, graded)
        self.assertEqual(len(rows), 2)
        self.assertEqual((rows[0]["fam"], rows[0]["p"], rows[0]["y"]), ("ncaab", 0.70, 1))
        self.assertEqual((rows[1]["fam"], rows[1]["p"], rows[1]["y"]), ("nba", 0.70, 1))

    def test_market_rows_for_the_elo_sports(self):
        graded = {"graded": [
            {"sport": "ncaab", "when": "2026-12-01T00:00Z", "home": "A", "away": "B", "pHome": 0.40,
             "model": {"pHome": 0.70}, "winner": "B", "line": {"mlH": 150, "mlA": -180}},
            {"sport": "ncaab", "when": "2026-12-01T00:00Z", "home": "A", "away": "B", "pHome": 0.7, "winner": "A"},
        ]}
        rows = learn.market_rows({"rows": []}, graded, pred_dir="/nonexistent")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["pm"][0], 0.70)
        self.assertEqual(rows[0]["out"], 1)
        self.assertLess(rows[0]["pk"][0], 0.5)

    def test_family(self):
        self.assertEqual(learn.family("football", "af.100"), "football-wider")
        self.assertEqual(learn.family("tennis", tour="WTA"), "tennis-wta")
        self.assertEqual(learn.family("ncaab"), "ncaab")


class TwoPasses(unittest.TestCase):
    def _graded(self, days, rng):
        out = []
        for d in days:
            for i in range(40):
                real = rng.uniform(0.15, 0.85)
                noisy = learn._sig(learn._logit(real) + rng.gauss(0, 0.9))
                h = 100 * real / (1 - real)
                ml = (-h, h) if real >= 0.5 else (100 * (1 - real) / real, -100 * (1 - real) / real)
                out.append({"sport": "ncaab", "when": d + "T00:00Z", "home": "H", "away": "A", "pHome": noisy,
                            "winner": "H" if rng.random() < real else "A", "line": {"mlH": ml[0], "mlA": ml[1]}})
        return {"graded": out}

    def test_on_only_when_it_also_passed_a_week_ago(self):
        today = date(2026, 12, 9)
        rng = random.Random(8)
        long_record = self._graded(_days(40, today), rng)
        out = learn.learn(today, {"rows": []}, long_record, "/nonexistent", {})
        m = out["families"]["ncaab"]["market"]
        self.assertTrue(m["pass"] and m["passWeekAgo"] and m["on"] and m["applied"])
        # the same quality of record, but only twelve days of it: a week ago it had not earned it
        short = self._graded(_days(12, today), random.Random(8))
        m2 = learn.learn(today, {"rows": []}, short, "/nonexistent", {})["families"]["ncaab"]["market"]
        self.assertTrue(m2["pass"])
        self.assertFalse(m2["passWeekAgo"])
        self.assertFalse(m2["on"])

    def test_a_family_with_no_hook_is_never_applied(self):
        self.assertNotIn("football-core", learn.HOOKED)
        self.assertIn("ncaab", learn.HOOKED)


class Early(unittest.TestCase):
    """24 Dec 2026: the NBA's bookmakers' weight on before MIN_N games (EARLY)."""
    @staticmethod
    def read(n=134, top=89, gain=0.01, top_gain=0.006):
        return {"all": {"n": n, "gain": gain}, "top": {"n": top, "gain": top_gain}}

    def test_on_under_the_sample_while_it_helps(self):
        self.assertTrue(learn.early_on("nba", self.read(), self.read(90, 60)))

    def test_no_other_family(self):
        self.assertEqual(learn.EARLY, {"nba"})
        for fam in ("nfl", "cfb", "wnba", "rugby", "ncaab", "football-core"):
            self.assertFalse(learn.early_on(fam, self.read(), self.read()))

    def test_off_when_the_gain_goes_on_either_read(self):
        self.assertFalse(learn.early_on("nba", self.read(gain=0.0004), self.read()))
        self.assertFalse(learn.early_on("nba", self.read(top_gain=-0.001), self.read()))
        self.assertFalse(learn.early_on("nba", self.read(0, 0, None, None), self.read()))

    def test_the_gate_takes_over_once_both_passes_hold_enough(self):
        full = self.read(400, 260)
        self.assertTrue(learn.early_on("nba", full, self.read(370, 240)))
        self.assertFalse(learn.early_on("nba", full, self.read(380, 251)))

    def test_learn_applies_it_and_marks_it(self):
        rng = random.Random(3)
        graded = []
        for r in _priced(_days(40), 5, rng):
            ml = lambda p: -100 * p / (1 - p) if p >= 0.5 else 100 * (1 - p) / p
            graded.append({"sport": "nba", "when": r["date"] + "T20:00Z", "home": "A", "away": "B",
                           "pHome": r["pm"][0], "winner": "A" if r["out"] == 0 else "B",
                           "line": {"mlH": ml(min(r["pk"][0] * 1.02, 0.99)), "mlA": ml(min(r["pk"][1] * 1.02, 0.99))}})
        out = learn.learn(date(2026, 12, 9), {"rows": []}, {"graded": graded}, "/nonexistent", {})
        m = out["families"]["nba"]["market"]
        self.assertLess(m["all"]["n"], learn.MIN_N)
        self.assertFalse(m["pass"])
        self.assertTrue(m["applied"] and m["early"])

    def test_a_change_to_the_list_is_not_held_back_a_day(self):
        fam = lambda on: {"nba": {"market": {"on": on, "applied": on, "early": on, "w": 0.6}, "offset": {}}}
        prev = {"rule": 1, "asOf": "d", "gates": {}, "families": fam(False)}
        new = {"rule": 1, "asOf": "d", "gates": {"early": ["nba"]}, "families": fam(True)}
        self.assertTrue(learn.hold(new, prev)["families"]["nba"]["market"]["applied"])


class Hook(unittest.TestCase):
    CFG = {"rule": learn.RULE, "families": {
        "ncaab": {"offset": {"applied": False, "value": 0.2}, "market": {"applied": True, "w": 1.0}},
        "nba": {"offset": {"applied": True, "value": -0.2}, "market": {"applied": False, "w": 0.6}},
        "cfb": {"offset": {"applied": True, "value": 0.3}, "market": {"applied": True, "w": 0.5}}}}

    def test_no_learning_file_no_change(self):
        self.assertEqual(learn.rate("ncaab", 0.7, 0.5, {}), (0.7, None))
        self.assertEqual(learn.rate("rugby", 0.7, 0.5, self.CFG), (0.7, None))

    def test_bookmakers_take_the_rating_at_full_weight(self):
        q, how = learn.rate("ncaab", 0.86, 0.51, self.CFG)
        self.assertAlmostEqual(q, 0.51, places=4)
        self.assertEqual(how["by"], "bookmakers")
        self.assertEqual((how["model"], how["fair"], how["w"]), (0.86, 0.51, 1.0))
        self.assertNotIn("offset", how)

    def test_no_price_on_the_game_the_model_stands(self):
        self.assertEqual(learn.rate("ncaab", 0.86, None, self.CFG), (0.86, None))

    def test_offset_alone_moves_the_pick_side(self):
        q, how = learn.rate("nba", 0.30, 0.5, self.CFG)   # the pick is the away side at 70%
        self.assertGreater(q, 0.30)
        self.assertLess(q, 0.5)
        self.assertEqual(how["by"], "model")
        self.assertEqual(how["offset"], -0.2)
        self.assertNotIn("w", how)

    def test_offset_then_half_weight(self):
        q, how = learn.rate("cfb", 0.70, 0.60, self.CFG)
        lifted = learn.shift(0.70, 0.3)
        self.assertTrue(0.60 < q < lifted)
        self.assertEqual(how["by"], "blend")       # half the line, half the model: not "the bookmakers' line"

    def test_a_cut_never_hands_the_pick_to_the_other_side(self):
        # an away pick at 52% cut hard: it stops a shade short of evens, still the away side
        q, how = learn.rate("nba", 0.48, None, self.CFG)
        self.assertLess(q, 0.5)
        self.assertGreater(q, 0.499)
        q2, _ = learn.rate("nba", 0.52, None, self.CFG)
        self.assertGreater(q2, 0.5)

    def test_the_switches(self):
        old = learn.MARKET, learn.LIVE
        try:
            learn.MARKET = False
            self.assertEqual(learn.rate("ncaab", 0.86, 0.51, self.CFG), (0.86, None))
            learn.LIVE = False
            self.assertEqual(learn.rate("nba", 0.30, 0.5, self.CFG), (0.30, None))
        finally:
            learn.MARKET, learn.LIVE = old

    def test_load_refuses_another_rule(self):
        import json, tempfile
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "learning.json")
            with open(p, "w") as f: json.dump({"rule": learn.RULE + 1, "families": {}}, f)
            self.assertEqual(learn.load(p), {})
            from datetime import datetime, timezone
            now = datetime(2026, 12, 9, 12, tzinfo=timezone.utc)
            with open(p, "w") as f: json.dump(dict(self.CFG, generated="2026-12-09T05:00:00Z"), f)
            self.assertEqual(learn.load(p, now)["families"]["ncaab"]["market"]["w"], 1.0)
            self.assertEqual(learn.load(os.path.join(d, "missing.json"), now), {})
            # a file nothing has rewritten for days is the loop stopped: every rating goes back to the model
            with open(p, "w") as f: json.dump(dict(self.CFG, generated="2026-12-05T05:00:00Z"), f)
            self.assertEqual(learn.load(p, now), {})
            with open(p, "w") as f: json.dump(self.CFG, f)                # no stamp at all
            self.assertEqual(learn.load(p, now), {})
            with open(p, "w") as f: f.write('{"rule": 1, "families": {"ncaab"')   # cut short
            self.assertEqual(learn.load(p, now), {})


class NoLookAhead(unittest.TestCase):
    """A day is rated from the days before it and nothing else."""
    def test_changing_later_results_changes_nothing_earlier(self):
        rng = random.Random(21)
        days = _days(40)
        rows = _picks(days, 30, 0.3, rng)
        cut = days[24]
        flipped = [dict(r, y=1 - r["y"]) if r["date"] > cut else r for r in rows]
        a, b = learn.learn_offset(rows, until=cut, seed="t"), learn.learn_offset(flipped, until=cut, seed="t")
        self.assertEqual(a, b)
        self.assertEqual(a, learn.learn_offset([r for r in rows if r["date"] <= cut], seed="t"))

    def test_the_weight_too(self):
        rng = random.Random(22)
        days = _days(40)
        rows = _priced(days, 30, rng)
        cut = days[24]
        flipped = [dict(r, out=1 - r["out"]) if r["date"] > cut else r for r in rows]
        self.assertEqual(learn.learn_weight(rows, until=cut, seed="t"), learn.learn_weight(flipped, until=cut, seed="t"))

    def test_a_days_own_results_do_not_rate_it(self):
        # one day only: nothing before it, so nothing is judged however clear its results
        rows = _picks(_days(1), 400, 0.8, random.Random(23))
        o = learn.learn_offset(rows, seed="t")
        self.assertEqual(o["all"]["n"], 0)
        self.assertFalse(o["pass"])

    def test_a_certain_pick_that_lost_does_not_crash_the_read(self):
        rows = _picks(_days(10), 30, 0.0, random.Random(24)) + [{"date": _days(10)[-1], "fam": "x", "p": 1.0, "y": 0}]
        self.assertIn("value", learn.learn_offset(rows, seed="t"))


class Hold(unittest.TestCase):
    def _out(self, on, w, as_of="2026-12-09"):
        return {"rule": learn.RULE, "asOf": as_of, "families": {"ncaab": {
            "offset": {"value": 0.1, "on": False, "applied": False},
            "market": {"w": w, "on": on, "applied": on}}}}

    def test_the_days_first_decision_stands(self):
        out = learn.hold(self._out(False, 0.95), self._out(True, 1.0))
        m = out["families"]["ncaab"]["market"]
        self.assertEqual((m["on"], m["applied"], m["w"], m["held"]), (True, True, 1.0, True))

    def test_a_new_day_decides_afresh(self):
        out = learn.hold(self._out(False, 0.95), self._out(True, 1.0, "2026-12-08"))
        m = out["families"]["ncaab"]["market"]
        self.assertEqual((m["on"], m["w"]), (False, 0.95))
        self.assertNotIn("held", m)

    def test_no_earlier_file_or_another_rule(self):
        self.assertFalse(learn.hold(self._out(False, 0.9), {})["families"]["ncaab"]["market"]["on"])
        other = dict(self._out(True, 1.0), rule=learn.RULE + 1)
        self.assertFalse(learn.hold(self._out(False, 0.9), other)["families"]["ncaab"]["market"]["on"])


class Tags(unittest.TestCase):
    def test_a_tag_under_its_quote_trips(self):
        rows = [{"date": "2026-12-01", "sport": "ncaab", "fam": "ncaab", "p": 0.8, "y": 1 if i % 2 else 0,
                 "list": False, "reserve": True, "celtic": False, "side": None} for i in range(100)]
        out = {t["tag"]: t for t in learn.tags(rows, date(2026, 12, 9), {})}
        t = out["Reserve picks"]
        self.assertEqual((t["n"], t["landed"], t["quoted"], t["state"]), (100, 0.5, 0.8, "under"))
        self.assertEqual(t["recent"]["n"], 100)
        self.assertEqual(out["ncaab: 75-85%"]["state"], "under")

    def test_thin_and_on_quote(self):
        rows = [{"date": "2026-10-01", "sport": "nba", "fam": "nba", "p": 0.75, "y": 1 if i % 4 else 0,
                 "list": True, "reserve": False, "celtic": False, "side": None} for i in range(40)]
        t = {x["tag"]: x for x in learn.tags(rows, date(2026, 12, 9), {})}["Daily List picks"]
        self.assertEqual(t["state"], "thin")
        self.assertNotIn("recent", t)
        t2 = {x["tag"]: x for x in learn.tags(rows * 2, date(2026, 12, 9), {})}["Daily List picks"]
        self.assertEqual(t2["state"], "on quote")

    def test_context_calls_come_from_the_groups_record(self):
        rec = {"cardContext": {"rule2": {"caution": {"legs": 7, "rate": 0.8571, "model": 0.8353, "zModel": 0.16}}}}
        t = {x["tag"]: x for x in learn.tags([], date(2026, 12, 9), rec)}
        self.assertEqual(t["Context check: doubt"]["n"], 7)
        self.assertEqual(t["Context check: doubt"]["state"], "thin")


if __name__ == "__main__":
    unittest.main()
