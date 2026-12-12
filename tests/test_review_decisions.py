"""The nightly Card review's pre-registered decisions table (tools/card_review_post.decisions_section, 18 Nov 2026)."""
import os, sys, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "tools"))
import card_review_post as C


def row(out, name):
    return next(l for l in out if l.startswith(f"| {name}"))


def tally(settled, won, expected, z, us=0, ur=0):
    return {"groups": settled, "settled": settled, "won": won, "expected": expected, "z": z, "unitsStaked": us, "unitsReturned": ur}


class TestDecisions(unittest.TestCase):
    def test_quiet_record(self):
        out = C.decisions_section({}, {}, {}, today_="2026-11-18")
        self.assertEqual(out[0], "## Pre-registered decisions (2026-11-30 review in 12 day(s))")
        self.assertIn("Nothing due or fired; every trigger is copied from the note behind it.", out)
        self.assertTrue(all("**" not in l for l in out if l.startswith("| ")))

    def test_tennis_tripwire_fired(self):
        rec = {"cardLegsBySport": {"tennis": {"tripwire": True, "atFloor": {"legs": 52, "z": -2.3}},
                                   "football": {"tripwire": False, "legs": 40, "z": 0.3}}}
        out = C.decisions_section(rec, {}, {}, today_="2026-11-18")
        r = row(out, "Tennis off the Card")
        self.assertIn("52 legs, z -2.3", r)
        self.assertIn("**fired**", r)
        self.assertFalse(any(l.startswith("| Football off") for l in out))   # only a fired sport besides tennis
        self.assertIn("**1 decision(s) due or fired", out[-2])

    def test_floor_line_needs_fifty_groups(self):
        out = C.decisions_section({"card": tally(49, 5, 17.0, -3.4)}, {}, {}, today_="2026-11-18")
        self.assertIn("| waiting |", row(out, "The Card's floor line"))
        out = C.decisions_section({"card": tally(50, 5, 17.0, -3.4, 75, 30)}, {}, {}, today_="2026-11-18")
        r = row(out, "The Card's floor line")
        self.assertIn("**fired**", r)
        self.assertIn("-60.0% at the page's stakes", r)

    def test_rule13_due_on_the_day_or_at_fifty(self):
        rec = {"cardByRule": {"13": tally(4, 1, 1.5, -0.4)}}
        rep = {"variants": {"rule12": {"vsLivePerDay": 0.4, "pWorse": 0.2, "legs": 60}}}
        r = row(C.decisions_section(rec, rep, {}, today_="2026-11-18"), "Rule 13")
        self.assertIn("| waiting |", r)
        self.assertIn("rule 12 ahead on the pool", r)
        out = C.decisions_section(rec, rep, {}, today_="2026-11-30")
        self.assertIn("**due**", row(out, "Rule 13"))
        self.assertEqual(out[0], "## Pre-registered decisions (the 2026-11-30 review is due)")
        rec = {"cardByRule": {"13": tally(50, 20, 19.0, 0.3)}}
        self.assertIn("**due**", row(C.decisions_section(rec, {}, {}, today_="2026-11-20"), "Rule 13"))

    def test_tennis75_counts_rule10_tennis_legs(self):
        legs = [{"sport": "tennis", "status": "won"}] * 20 + [{"sport": "tennis", "status": "pending"}]
        days = [{"groups": [{"name": "Card 2x", "rule": 13, "legs": legs},
                            {"name": "Card 2x", "rule": 9, "legs": [{"sport": "tennis", "status": "lost"}] * 9},   # before rule 10
                            {"name": "Card 2x", "rule": 13, "wide": True, "legs": [{"sport": "tennis", "status": "lost"}] * 9},
                            {"name": "Card 2x", "rule": 11, "legs": [{"sport": "tennis", "status": "lost"}] * 10}]}]
        self.assertEqual(C.card_tennis_since({"days": days}), 30)
        rep = {"variants": {"tennis75": {"vsLivePerDay": 0.2, "pWorse": 0.25, "legs": 120}}}
        self.assertIn("**due**", row(C.decisions_section({"days": days}, rep, {}, today_="2026-11-18"), "Tennis floor back"))
        rep = {"variants": {"tennis75": {"vsLivePerDay": 0.2, "pWorse": 0.45, "legs": 120}}}
        self.assertIn("| waiting |", row(C.decisions_section({"days": days}, rep, {}, today_="2026-11-18"), "Tennis floor back"))

    def test_opposition_floor_needs_both_seasons(self):
        rep = {"variants": {"m7opp5": {"vsLivePerDay": 0.5, "pWorse": 0.1, "legs": 140}}}
        one = {"seasons": {"a": {"season": "2025-26", "cardM7Paired": {"m7opp5": {"perDay": 0.1, "pWorse": 0.2}}},
                           "b": {"season": "2026-27", "cardM7Paired": {"m7opp5": {"perDay": -0.1, "pWorse": 0.7}}}}}
        r = row(C.decisions_section({}, rep, one, today_="2026-11-18"), "Opposition floor `m7opp5`")
        self.assertIn("football-data ahead in 1 of 2 season(s)", r)
        self.assertIn("| waiting |", r)
        both = {"seasons": {"a": {"season": "2025-26", "cardM7Paired": {"m7opp5": {"perDay": 0.1, "pWorse": 0.2}}},
                            "b": {"season": "2026-27", "cardM7Paired": {"m7opp5": {"perDay": 0.3, "pWorse": 0.1}}}}}
        r = row(C.decisions_section({}, rep, both, today_="2026-11-18"), "Opposition floor `m7opp5`")
        self.assertIn("**due**", r)
        self.assertIn("Douglas", r)

    def test_opposition_floor_7_has_a_row(self):
        # 12 Dec 2026: m7opp7 read by the same gate as m7opp5 and m7opp9
        rep = {"variants": {"m7opp7": {"vsLivePerDay": 0.5, "pWorse": 0.1, "legs": 140}}}
        both = {"seasons": {"a": {"season": "2025-26", "cardM7Paired": {"m7opp7": {"perDay": 0.1, "pWorse": 0.2}}},
                            "b": {"season": "2026-27", "cardM7Paired": {"m7opp7": {"perDay": 0.3, "pWorse": 0.1}}}}}
        r = row(C.decisions_section({}, rep, both, today_="2026-11-18"), "Opposition floor `m7opp7`")
        self.assertIn("**due**", r)
        r = row(C.decisions_section({}, {}, {}, today_="2026-11-18"), "Opposition floor `m7opp7`")
        self.assertIn("| waiting |", r)
        self.assertIn("no football-data read on file", r)

    def test_context_and_lists(self):
        rec = {"cardContext": {"against": {"legs": 30, "landed": 24, "rate": 0.8, "model": 0.75}},
               "cardList": tally(30, 18, 15.0, 1.1, 30, 36), "cardDaily": tally(50, 15, 25.0, -2.8, 50, 30)}
        out = C.decisions_section(rec, {}, {}, today_="2026-11-18")
        self.assertIn("**fired**", row(out, "Context veto off"))
        self.assertIn("80% v 75%", row(out, "Context veto off"))
        self.assertIn("**due**", row(out, "The List 2x as a method"))
        self.assertIn("| waiting |", row(out, "The List long dropped"))
        self.assertIn("**fired**", row(out, "The Daily 2x's rule"))

    def test_rule14_rows(self):
        # 22 Nov 2026: from the record's live rule 14 the table reads rule 14 v
        # rule 13 and rule 12, and the rows rule 14 settled become one line.
        rec = {"cardLiveRule": 14, "cardLive": tally(3, 2, 1.2, 1.1, 6, 8.4),
               "cardByRule": {"13": tally(4, 1, 1.5, -0.4)}}
        rep = {"variants": {"rule13": {"vsLivePerDay": 0.52, "pWorse": 0.22, "legs": 102},
                            "rule12": {"vsLivePerDay": -0.47, "pWorse": 0.74, "legs": 51},
                            "tennis75": {"vsLivePerDay": 0.0, "pWorse": None, "legs": 18}}}
        out = C.decisions_section(rec, rep, {}, today_="2026-11-22")
        r = row(out, "Rule 14 (rule 8's constants)")
        self.assertIn("2 of 3 won v 1.20 expected", r)
        self.assertIn("`rule13` v live +0.52 a day, p(worse) 0.22, 102 legs", r)
        self.assertIn("`rule12` v live -0.47 a day", r)
        self.assertIn("**rule 13 ahead on the pool**", r)
        self.assertIn("| waiting |", r)
        self.assertFalse(any(l.startswith("| Rule 13 (the model alone)") for l in out))
        self.assertFalse(any(l.startswith("| Tennis floor back") or l.startswith("| Core leagues only") for l in out))
        self.assertTrue(any(l.startswith("Settled by rule 14") for l in out))
        self.assertIn("Nothing due or fired", "".join(out))   # bold lead is not a due row
        rep["variants"]["rule13"]["pWorse"] = 0.6
        r = row(C.decisions_section(rec, rep, {}, today_="2026-11-22"), "Rule 14")
        self.assertIn("rule 14 not behind on the pool", r)
        self.assertIn("**due**", row(C.decisions_section(rec, rep, {}, today_="2026-11-30"), "Rule 14"))

    def test_rule14_verdict_on_the_day(self):
        # 29 Nov 2026: on the review day the row says what the agenda's reading
        # rule gives: a variant is ahead only when ahead of live at both the
        # first and the last pre-start price, p(worse) 0.30 or under at each
        # (claude/card-review-agenda-2026-11-30.md, section 1).
        rec = {"cardLiveRule": 14, "cardLive": tally(6, 1, 2.41, -1.18, 12, 5)}
        first = {"variants": {"rule13": {"vsLivePerDay": -0.03, "pWorse": 0.524, "legs": 153},
                              "rule12": {"vsLivePerDay": -0.26, "pWorse": 0.666, "legs": 93}}}
        last = {"variants": {"rule13": {"vsLivePerDay": -0.37, "pWorse": 0.747, "legs": 147},
                             "rule12": {"vsLivePerDay": 0.18, "pWorse": 0.413, "legs": 87}}}
        r = row(C.decisions_section(rec, first, {}, today_="2026-11-29", rep_close=last), "Rule 14")
        self.assertNotIn("Verdict", r)
        r = row(C.decisions_section(rec, first, {}, today_="2026-11-30", rep_close=last), "Rule 14")
        self.assertIn("Verdict: neither `rule13` nor `rule12` is ahead at both prices; rule 14 stays", r)
        last["variants"]["rule12"]["pWorse"] = 0.2
        first["variants"]["rule12"].update(vsLivePerDay=0.1, pWorse=0.25)
        out = C.decisions_section(rec, first, {}, today_="2026-11-30", rep_close=last)
        r = row(out, "Rule 14")
        self.assertIn("**Verdict: `rule12` ahead at both prices**", r)
        self.assertIn("put the reversal to Douglas with these numbers", r)
        # no last-price read: the verdict cannot be given
        r = row(C.decisions_section(rec, first, {}, today_="2026-11-30"), "Rule 14")
        self.assertIn("Verdict: no last-price replay tonight", r)

    def test_rule14_status_follows_the_verdict(self):
        # 29 Nov 2026: from the review day the row's status is the verdict's,
        # so "rule 14 stays" does not read **due** every night after 30 Nov
        # (claude/card-review-after-the-day-2026-11-29.md).
        rec = {"cardLiveRule": 14, "cardLive": tally(6, 1, 2.41, -1.18, 12, 5)}
        first = {"variants": {"rule13": {"vsLivePerDay": -0.39, "pWorse": 0.77, "legs": 111},
                              "rule12": {"vsLivePerDay": -0.30, "pWorse": 0.657, "legs": 72}}}
        last = {"variants": {"rule13": {"vsLivePerDay": -0.15, "pWorse": 0.587, "legs": 111},
                             "rule12": {"vsLivePerDay": 0.69, "pWorse": 0.219, "legs": 72}}}
        for day in ("2026-11-30", "2026-12-04"):
            out = C.decisions_section(rec, first, {}, today_=day, rep_close=last)
            r = row(out, "Rule 14")
            self.assertIn("| reviewed, stays |", r)
            self.assertIn("Nothing due or fired", "".join(out))
        # ahead at both prices later on: due again, to Douglas
        first["variants"]["rule12"].update(vsLivePerDay=0.2, pWorse=0.25)
        out = C.decisions_section(rec, first, {}, today_="2026-12-04", rep_close=last)
        self.assertIn("**due**", row(out, "Rule 14"))
        self.assertIn("decision(s) due or fired", "".join(out))
        # the head after the day names it as held, not still due
        self.assertEqual(out[0], "## Pre-registered decisions (the 2026-11-30 review was held)")

    def test_owner_wording_after_the_day(self):
        rep = {"variants": {"m7opp5": {"vsLivePerDay": -0.1, "pWorse": 0.6, "legs": 18},
                            "modelcard": {"vsLivePerDay": -0.18, "pWorse": 0.65, "legs": 57}}}
        for day in ("2026-11-29", "2026-11-30"):
            out = C.decisions_section({"cardLiveRule": 14}, rep, {}, today_=day)
            self.assertIn("no Card rule change before the 30 Nov read", row(out, "Opposition floor `m7opp5`"))
            self.assertIn("no change before the 30 Nov read", row(out, "The Model card's rule"))
        out = C.decisions_section({"cardLiveRule": 14}, rep, {}, today_="2026-12-01")
        for name in ("Opposition floor `m7opp5`", "The Model card's rule"):
            r = row(out, name)
            self.assertNotIn("30 Nov read", r)
            self.assertIn("Douglas (a Card rule change)", r)

    def test_rule14_opposition_owner(self):
        rep = {"variants": {"m7opp5": {"vsLivePerDay": -0.1, "pWorse": 0.6, "legs": 18}}}
        r = row(C.decisions_section({"cardLiveRule": 14}, rep, {}, today_="2026-11-22"), "Opposition floor `m7opp5`")
        self.assertIn("no Card rule change before the 30 Nov read", r)

    def test_bookies_mark_row(self):
        # 29 Nov 2026: the Bookies mark's 30 Nov re-read (claude/bookies-mark-2026-11-20.md)
        held = {"n": 357, "landed": 0.5406, "model": 0.7228, "bookies": 0.5404}
        out = C.decisions_section({}, {}, {}, today_="2026-11-29", bookies=held)
        r = row(out, "The Bookies mark")
        self.assertIn("357 marked picks landed 54.1% v the model's 72.3% and the bookmakers' 54.0%", r)
        self.assertIn("z -", r)
        self.assertIn("| waiting |", r)
        r = row(C.decisions_section({}, {}, {}, today_="2026-11-30", bookies=held), "The Bookies mark")
        self.assertIn("| reviewed, stays |", r)
        caught_up = dict(held, landed=0.73)
        out = C.decisions_section({}, {}, {}, today_="2026-11-30", bookies=caught_up)
        self.assertIn("**fired**", row(out, "The Bookies mark"))
        self.assertIn("decision(s) due or fired", "".join(out))
        # no ledger on disk: no row
        self.assertFalse(any(l.startswith("| The Bookies mark") for l in C.decisions_section({}, {}, {}, today_="2026-11-29")))
        self.assertFalse(any(l.startswith("| The Bookies mark") for l in C.decisions_section({}, {}, {}, today_="2026-11-29", bookies={"n": 0})))

    def test_modelcard_row(self):
        # 29 Nov 2026: the agenda's `modelcard` gate (claude/card-modelcard-2026-11-10.md)
        hist = {"seasons": {"fit": {"season": "2025-26", "card": {"return": 1.108}, "cardModel": {"return": 0.956}},
                            "check": {"season": "2026-27", "card": {"return": 1.717}, "cardModel": {"return": 1.536}}}}
        rep = {"variants": {"modelcard": {"vsLivePerDay": -0.18, "pWorse": 0.652, "legs": 57}}}
        r = row(C.decisions_section({"cardLiveRule": 14}, rep, hist, today_="2026-11-29"), "The Model card's rule")
        self.assertIn("`modelcard` v live -0.18 a day, p(worse) 0.652, 57 legs", r)
        self.assertIn("football-data not worse in 0 of 2 season(s)", r)
        self.assertIn("| waiting |", r)
        self.assertIn("Douglas", r)
        ahead = {"variants": {"modelcard": {"vsLivePerDay": 0.4, "pWorse": 0.2, "legs": 120}}}
        self.assertIn("| waiting |", row(C.decisions_section({}, ahead, hist, today_="2026-11-30"), "The Model card's rule"))
        good = {"seasons": {k: dict(v, cardModel={"return": 2.0}) for k, v in hist["seasons"].items()}}
        self.assertIn("**due**", row(C.decisions_section({}, ahead, good, today_="2026-11-30"), "The Model card's rule"))
        thin = {"variants": {"modelcard": {"vsLivePerDay": 0.4, "pWorse": 0.2, "legs": 99}}}
        self.assertIn("| waiting |", row(C.decisions_section({}, thin, good, today_="2026-11-30"), "The Model card's rule"))

    def test_filler_row(self):
        # 29 Nov 2026: `fillrule5` gated on its own legs (claude/card-fillers-2026-11-10.md); the filler is off
        hist = {"seasons": {"fit": {"season": "2025-26", "card": {"return": 1.108}, "cardFillRule5": {"return": 1.169}},
                            "check": {"season": "2026-27", "card": {"return": 1.717}, "cardFillRule5": {"return": 1.682}}}}
        rep = {"variants": {"fillrule5": {"vsLivePerDay": 0.339, "pWorse": 0.196, "legs": 66, "fill": {"legs": 18}}}}
        out = C.decisions_section({}, rep, hist, today_="2026-11-29")
        r = row(out, "A filler again (`fillrule5`)")
        self.assertIn("18 filler legs", r)
        self.assertIn("football-data ahead in 1 of 2 season(s)", r)
        self.assertIn("| waiting |", r)
        self.assertTrue(any("`fillwide`" in l and "11 Nov" in l for l in out))
        big = {"variants": {"fillrule5": {"vsLivePerDay": 0.3, "pWorse": 0.2, "legs": 400, "fill": {"legs": 120}}}}
        good = {"seasons": {k: dict(v, cardFillRule5={"return": 2.0}) for k, v in hist["seasons"].items()}}
        self.assertIn("**due**", row(C.decisions_section({}, big, good, today_="2026-11-29"), "A filler again (`fillrule5`)"))

    def test_comp3_row(self):
        # 30 Nov 2026: `comp3` (COMP_MAX 3), the real-price window's leader to watch
        # (claude/card-comp3-2026-11-16.md, claude/card-comp3-row-2026-11-30.md)
        hist = {"seasons": {"fit": {"season": "2025-26", "cardM7Paired": {"comp3": {"perDay": 0.096, "pWorse": 0.0, "legs": 147, "identical": False}}},
                            "check": {"season": "2026-27", "cardM7Paired": {"comp3": {"perDay": 0.0, "pWorse": None, "legs": 18, "identical": True}}}}}
        rep = {"variants": {"comp3": {"vsLivePerDay": 0.405, "pWorse": 0.14, "legs": 60, "daysDiffer": 3, "legsDiffer": 12}}}
        close = {"variants": {"comp3": {"vsLivePerDay": 0.9, "pWorse": 0.07, "legs": 60, "daysDiffer": 3, "legsDiffer": 12}}}
        r = row(C.decisions_section({"cardLiveRule": 14}, rep, hist, today_="2026-12-01", rep_close=close), "Three picks a competition")
        self.assertIn("`comp3` v live +0.41 a day, p(worse) 0.14, 60 legs", r)
        self.assertIn("differs on 3 day(s), 12 leg(s)", r)
        self.assertIn("at the last pre-start price +0.90 a day, p(worse) 0.07", r)
        self.assertIn("football-data ahead in 1, identical in 1, behind in 0 of 2 season(s)", r)
        self.assertIn("| waiting |", r)
        big = {"variants": {"comp3": dict(rep["variants"]["comp3"], legs=120)}}
        bigc = {"variants": {"comp3": dict(close["variants"]["comp3"], legs=118)}}
        r = row(C.decisions_section({}, big, hist, today_="2026-12-01", rep_close=bigc), "Three picks a competition")
        self.assertIn("**due**", r)
        self.assertIn("Douglas", r)      # a season identical: his call
        ahead_fd = {"comp3": {"perDay": 0.1, "pWorse": 0.1, "legs": 50, "identical": False}}
        both = {"seasons": {k: {"season": v["season"], "cardM7Paired": ahead_fd} for k, v in hist["seasons"].items()}}
        r = row(C.decisions_section({}, big, both, today_="2026-12-01", rep_close=bigc), "Three picks a competition")
        self.assertIn("**due**", r)
        self.assertIn("the next session, without asking", r)
        behind = {"seasons": dict(both["seasons"], check={"season": "2026-27", "cardM7Paired": {"comp3": {"perDay": -0.2, "pWorse": 0.8, "legs": 30, "identical": False}}})}
        self.assertIn("| waiting |", row(C.decisions_section({}, big, behind, today_="2026-12-01", rep_close=bigc), "Three picks a competition"))
        # ahead at the first price only: not ahead (the 30 Nov agenda's reading)
        lag = {"variants": {"comp3": dict(bigc["variants"]["comp3"], vsLivePerDay=-0.1, pWorse=0.6)}}
        self.assertIn("| waiting |", row(C.decisions_section({}, big, both, today_="2026-12-01", rep_close=lag), "Three picks a competition"))
        # no last-price replay tonight: the first price alone cannot make it due
        self.assertIn("| waiting |", row(C.decisions_section({}, big, both, today_="2026-12-01"), "Three picks a competition"))

    def test_pay15_row(self):
        # 30 Nov 2026: the 1.5x payout (`pay15`), the real-price window's other
        # leader (claude/card-payout-bands-2026-11-11.md, claude/card-pay15-row-2026-11-30.md)
        hist = {"seasons": {"fit": {"season": "2025-26", "cardM7Paired": {"pay15": {"perDay": -0.137, "pWorse": 0.697, "legs": 142, "identical": False}}},
                            "check": {"season": "2026-27", "cardM7Paired": {"pay15": {"perDay": 0.006, "pWorse": 0.495, "legs": 22, "identical": False}}}}}
        rep = {"variants": {"pay15": {"vsLivePerDay": 0.978, "pWorse": 0.029, "legs": 44, "daysDiffer": 16, "legsDiffer": 44}}}
        close = {"variants": {"pay15": {"vsLivePerDay": 0.9, "pWorse": 0.1, "legs": 46, "daysDiffer": 16, "legsDiffer": 46}}}
        r = row(C.decisions_section({}, rep, hist, today_="2026-12-01", rep_close=close), "The 1.5x payout")
        self.assertIn("`pay15` v live +0.98 a day, p(worse) 0.029, 44 legs", r)
        self.assertIn("differs on 16 day(s), 44 leg(s)", r)
        self.assertIn("at the last pre-start price +0.90 a day, p(worse) 0.1, 46 legs", r)
        self.assertIn("football-data ahead in 0 of 2 season(s)", r)
        self.assertIn("| waiting |", r)
        self.assertIn("Douglas", r)
        big = {"variants": {"pay15": dict(rep["variants"]["pay15"], legs=120)}}
        bigc = {"variants": {"pay15": dict(close["variants"]["pay15"], legs=118)}}
        # the pool alone is not enough: the fit season is behind
        self.assertIn("| waiting |", row(C.decisions_section({}, big, hist, today_="2026-12-01", rep_close=bigc), "The 1.5x payout"))
        ahead = {"pay15": {"perDay": 0.1, "pWorse": 0.2, "legs": 80, "identical": False}}
        both = {"seasons": {k: {"season": v["season"], "cardM7Paired": ahead} for k, v in hist["seasons"].items()}}
        self.assertIn("**due**", row(C.decisions_section({}, big, both, today_="2026-12-01", rep_close=bigc), "The 1.5x payout"))
        # under 100 legs at either price: waiting
        self.assertIn("| waiting |", row(C.decisions_section({}, rep, both, today_="2026-12-01", rep_close=bigc), "The 1.5x payout"))
        # ahead at the first price only: not ahead
        lag = {"variants": {"pay15": dict(bigc["variants"]["pay15"], vsLivePerDay=-0.1, pWorse=0.6)}}
        self.assertIn("| waiting |", row(C.decisions_section({}, big, both, today_="2026-12-01", rep_close=lag), "The 1.5x payout"))
        # an identical season beats nothing
        same = {"seasons": dict(both["seasons"], check={"season": "2026-27", "cardM7Paired": {"pay15": {"perDay": 0.0, "pWorse": None, "legs": 0, "identical": True}}})}
        self.assertIn("| waiting |", row(C.decisions_section({}, big, same, today_="2026-12-01", rep_close=bigc), "The 1.5x payout"))
        # not in tonight's replay: no row
        self.assertFalse(any(l.startswith("| The 1.5x payout") for l in C.decisions_section({}, {}, hist, today_="2026-12-01")))

    def test_bookies_tally_reads_market_gap(self):
        rows = [{"first": {"o": 2.0}, "result": "won", "conf": 0.80},    # fair 0.476: marked
                {"first": {"o": 2.0}, "result": "lost", "conf": 0.80},
                {"first": {"o": 1.25}, "result": "won", "conf": 0.80}]   # fair 0.762: not marked
        w = C.bookies_tally(rows)
        self.assertEqual(w["n"], 2)
        self.assertEqual(w["landed"], 0.5)


if __name__ == "__main__":
    unittest.main()
