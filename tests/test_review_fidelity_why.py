"""Why the page's Card and the replay's live row differ (card_review_post.
fidelity_why, card_replay.leg_faults, 24 Nov 2026 evening)."""
import json, os, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "tools"))
import card_review_post as C
import card_replay as R


def grp(picks, rule=14, status="won", **kw):
    return dict(name="Card 2x", rule=rule, status=status, legs=[{"pick": p} for p in picks], **kw)


REC = {"cardLiveRule": 14, "days": [
    {"date": "2026-11-21", "groups": [grp(["A", "B", "C"]), grp(["D", "E", "F"], status="lost"), grp(["G", "H", "I"])]},
    {"date": "2026-11-23", "groups": []},
    {"date": "2026-11-24", "groups": [grp(["J", "K", "L"], status="pending")]},
]}


def rep(groups, faults):
    return {"from": "2026-10-29", "to": "2026-11-24", "rules": [{"rule": 14, "from": "2026-11-19"}],
            "variants": {"live": {"groupList": [{"date": d, "picks": p} for d, p in groups], "legFaults": faults}}}


FIRST = rep([("2026-11-21", ["A", "B", "C"]), ("2026-11-21", ["A", "D", "Q"]), ("2026-11-23", ["M", "N", "O"])],
            {"2026-11-21": {"A": "", "B": "", "C": "", "D": "", "E": "no value", "F": "", "G": "", "H": "", "Q": ""},
             "2026-11-23": {"M": "", "N": "", "O": ""}})
CLOSE = rep([("2026-11-21", ["A", "B", "C"])],
            {"2026-11-21": {"A": "", "B": "", "C": "", "D": "", "E": "", "F": "", "G": "", "H": ""},
             "2026-11-23": {"M": "no value", "N": "", "O": ""}})


class TestFidelityWhy(unittest.TestCase):
    def test_classifies_each_page_group(self):
        with tempfile.TemporaryDirectory() as t:
            with open(os.path.join(t, "2026-11-21.json"), "w") as f:
                json.dump({"groups": [{"name": "Card 2x", "first": "2026-11-20T19:07:07Z", "legs": [{"pick": p} for p in "DEF"]}]}, f)
            out = C.fidelity_why(REC, FIRST, CLOSE, today_="2026-11-24", archive=t)
        self.assertIn("did not rebuild 2 of the page's group(s), read at first prices: 1 a pick refused at that price, "
                      "0 every pick clear", out[0])
        self.assertIn("1 a pick not in the pool", out[0])
        self.assertIn("- page: 11-21 D, E, F (first published 11-20 19:07 UTC): at first prices E no value; "
                      "at last pre-start prices every pick clear", out)
        self.assertIn("- page: 11-21 G, H, I: at first prices not in the pool: I; at last pre-start prices not in the pool: I", out)
        self.assertIn("- replay at first prices, not on the page: 11-21 A, D, Q: at last pre-start prices not in the pool: Q", out)
        self.assertIn("- replay at first prices, not on the page: 11-23 M, N, O: at last pre-start prices M no value", out)
        self.assertFalse(any("J, K, L" in x for x in out))      # a pending day is left out

    def test_all_clear_is_choice(self):
        r = rep([("2026-11-21", ["A", "B", "Q"])], {"2026-11-21": {"A": "", "B": "", "C": "", "Q": ""}})
        rec = {"cardLiveRule": 14, "days": [{"date": "2026-11-21", "groups": [grp(["A", "B", "C"])]}]}
        out = C.fidelity_why(rec, r, None, today_="2026-11-24", archive="/nonexistent")
        self.assertIn("0 a pick refused at that price, 1 every pick clear", out[0])
        self.assertIn("- page: 11-21 A, B, C: at first prices every pick clear", out)

    def test_silent_without_leg_faults_or_differences(self):
        old = rep([("2026-11-21", ["A", "B", "C"])], {}); del old["variants"]["live"]["legFaults"]
        self.assertEqual(C.fidelity_why(REC, old, None, today_="2026-11-24"), [])
        same = rep([("2026-11-21", ["A", "B", "C"]), ("2026-11-21", ["D", "E", "F"]), ("2026-11-21", ["G", "H", "I"])], {})
        self.assertEqual(C.fidelity_why(REC, same, None, today_="2026-11-24"), [])
        self.assertEqual(C.fidelity_why({}, FIRST, CLOSE, today_="2026-11-24"), [])


class TestUnsettledInPool(unittest.TestCase):
    """29 Nov 2026: UPNFM (28 Nov's Card, kicked off 01:00 UTC on the 29th)
    sat in the pool at a real price with no result on file; the review
    called it "not in the pool". A pick the pool holds is named for why the
    replay left it out."""
    def test_pool_pick_without_result_is_not_missing(self):
        import gzip
        r = rep([], {"2026-11-28": {"A": "", "B": ""}})
        rec = {"cardLiveRule": 14, "days": [{"date": "2026-11-28", "groups": [grp(["A", "B", "U"], status="lost"),
                                                                             grp(["A", "B", "E"], status="lost")]}]}
        r["to"] = "2026-11-29"
        with tempfile.TemporaryDirectory() as t:
            with gzip.open(os.path.join(t, "pool-2026-11-29.json.gz"), "wt") as f:
                json.dump({"legs": [{"event": "U v X", "pick": "U", "priced": {"fair": 0.645, "odds": 1.4}},
                                    {"event": "E v Y", "pick": "E", "est": True}]}, f)
            out = C.fidelity_why(rec, r, None, today_="2026-11-29", archive=t)
        self.assertIn("2 a pick in the pool the replay could not settle or price, 0 a pick not in the pool", out[0])
        self.assertIn("- page: 11-28 A, B, U: at first prices in the pool, no result on file yet: U", out)
        self.assertIn("- page: 11-28 A, B, E: at first prices in the pool at the model's estimate only: E", out)


class TestMovedInPool(unittest.TestCase):
    """8 Dec 2026: Tatjana Maria (2 Dec's Card) moved to 3 Dec; the pool keeps
    the fixture on its latest placement (groupings.pool_rows), so the replay
    reads it on 3 Dec. The review had said "no result on file yet" for six
    days while the result sat graded; it now names the day it moved to."""
    def test_moved_pick_names_its_day(self):
        import gzip
        r = rep([], {"2026-12-02": {"A": "", "B": ""}})
        rec = {"cardLiveRule": 14, "days": [{"date": "2026-12-02", "groups": [grp(["A", "B", "M"], status="lost")]}]}
        r["to"] = "2026-12-03"
        row = {"sport": "tennis", "event": "P v M", "pick": "M", "id": "186914", "priced": {"fair": 0.75, "odds": 1.25}}
        with tempfile.TemporaryDirectory() as t:
            with gzip.open(os.path.join(t, "pool-2026-12-02.json.gz"), "wt") as f:
                json.dump({"legs": [dict(row, when="2026-12-02T15:05:00Z", firstAt="2026-12-01T20:52:11Z")]}, f)
            with gzip.open(os.path.join(t, "pool-2026-12-03.json.gz"), "wt") as f:
                json.dump({"legs": [dict(row, when="2026-12-03T16:30:00Z", firstAt="2026-12-03T00:45:10Z")]}, f)
            out = C.fidelity_why(rec, r, None, today_="2026-12-04", archive=t)
        self.assertIn("- page: 12-02 A, B, M: at first prices in the pool, moved to 12-03 (replayed there): M", out)

    def test_unmoved_pick_keeps_old_words(self):
        import gzip
        r = rep([], {"2026-11-28": {"A": "", "B": ""}})
        rec = {"cardLiveRule": 14, "days": [{"date": "2026-11-28", "groups": [grp(["A", "B", "U"], status="lost")]}]}
        r["to"] = "2026-11-29"
        with tempfile.TemporaryDirectory() as t:
            with gzip.open(os.path.join(t, "pool-2026-11-29.json.gz"), "wt") as f:
                json.dump({"legs": [{"sport": "football", "event": "U v X", "pick": "U", "when": "2026-11-29T01:00:00Z",
                                     "priced": {"fair": 0.645, "odds": 1.4}}]}, f)
            out = C.fidelity_why(rec, r, None, today_="2026-11-29", archive=t)
        self.assertIn("- page: 11-28 A, B, U: at first prices in the pool, no result on file yet: U", out)


class TestOlderDaysCounted(unittest.TestCase):
    """16 Dec 2026 (night): the block named every differing group from rule
    14's first day and grew about 500 characters a day; the review stood 168
    characters under BODY_MAX. Groups of the last FIDELITY_FULL_DAYS days are
    named; earlier ones are counted in the tally and in one closing line."""
    def test_older_groups_counted_not_named(self):
        rec = {"cardLiveRule": 14, "days": [
            {"date": "2026-11-21", "groups": [grp(["A", "B", "C"]), grp(["D", "E", "F"], status="lost")]},
            {"date": "2026-11-30", "groups": [grp(["J", "K", "L"])]}]}
        r = rep([("2026-11-21", ["A", "B", "C"]), ("2026-11-21", ["A", "D", "Q"]), ("2026-11-30", ["J", "K", "M"])],
                {"2026-11-21": {p: "" for p in "ABCDEFQ"}, "2026-11-30": {p: "" for p in "JKLM"}})
        r["to"] = "2026-12-01"
        out = C.fidelity_why(rec, r, None, today_="2026-12-01", archive="/nonexistent", full_days=3)
        self.assertIn("did not rebuild 2 of the page's group(s)", out[0])          # both days counted
        self.assertIn("- page: 11-30 J, K, L: at first prices every pick clear", out)
        self.assertFalse(any("D, E, F" in x or "A, D, Q" in x for x in out))      # the older day not named
        self.assertEqual(out[-1], "- earlier, 11-21 to 11-21: 1 page group(s) and 1 replay-only group(s) differ, "
                                  "counted above, not named (the last 3 days are named in full)")

    def test_all_named_inside_the_window(self):
        out = C.fidelity_why(REC, FIRST, CLOSE, today_="2026-11-24", archive="/nonexistent", full_days=7)
        self.assertFalse(any(x.startswith("- earlier") for x in out))


class TestLegFaults(unittest.TestCase):
    def test_reason_without_the_name_and_sport_off_left_out(self):
        G = R.G
        legs = [{"pick": "Clear FC", "sport": "football"}, {"pick": "Bad FC", "sport": "football"},
                {"pick": "Off", "sport": next(iter(G.CARD_SPORTS_OFF))}, {"pick": "Listless", "sport": "nba", "listOff": True}]
        old = G.card_fault
        G.card_fault = lambda l, wide=False: f"{l['pick']}: the model sees no value" if l["pick"] == "Bad FC" else None
        try:
            out = R.leg_faults({"2026-11-18": legs, "2026-11-21": legs}, ["2026-11-18", "2026-11-21"], since="2026-11-19")
        finally:
            G.card_fault = old
        self.assertEqual(out, {"2026-11-21": {"Clear FC": "", "Bad FC": "the model sees no value"}})

    def test_live_rule_from_is_the_open_row(self):
        self.assertEqual(R.live_rule_from(), next(a for n, v, a, b, w in R.RULES if b is None))


if __name__ == "__main__":
    unittest.main()
