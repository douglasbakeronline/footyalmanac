"""tools/card_hold_replay.py: the Card built as the page holds it (9 Dec 2026)."""
import os
import sys
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "tools"))
import card_hold_replay as H  # noqa: E402
import groupings as G  # noqa: E402


def leg(name, first, when, won=True, priced=None):
    l = {"event": f"{name} v X", "pick": name, "firstAt": first, "when": when, "won": won,
         "p": 0.75, "odds": 1.3, "fair": 0.74, "sport": "football"}
    if priced: l["pricedAt"] = priced
    return l


def stub_best(legs, used, after, name):
    """Any three unused legs, in the order given: the hold logic, not the rule."""
    free = [l for l in legs if l["event"] not in used][:3]
    if len(free) < 3: return None
    return {"name": name, "legs": free, "p": 0.4, "odds": 2.2, "bestOdds": 2.2}


class HoldReplay(unittest.TestCase):
    def setUp(self):
        p = [mock.patch.object(G, "best_card", stub_best),
             mock.patch.object(G, "built_kinds", lambda: [("Card 2x", 0, 0, 0)]),
             mock.patch.object(G, "CARD_MAX_GROUPS", 3)]
        for x in p: x.start(); self.addCleanup(x.stop)
        self.day = "2026-12-12"

    def test_known_at_is_the_later_of_first_write_and_first_price(self):
        self.assertEqual(H.known_at(leg("A", "2026-12-09T01:00:00Z", "", priced="2026-12-10T05:00:00Z")), "2026-12-10T05:00:00Z")
        self.assertEqual(H.known_at(leg("A", "2026-12-09T01:00:00Z", "")), "2026-12-09T01:00:00Z")

    def test_first_group_is_held_from_the_legs_known_then(self):
        legs = [leg("A", "2026-12-09T01:00:00Z", "2026-12-12T15:00:00Z"),
                leg("B", "2026-12-09T01:00:00Z", "2026-12-12T15:00:00Z"),
                leg("C", "2026-12-09T02:00:00Z", "2026-12-12T15:00:00Z"),
                leg("D", "2026-12-11T02:00:00Z", "2026-12-12T15:00:00Z")]
        gs = H.build_held(legs, self.day)
        self.assertEqual(len(gs), 1)
        self.assertEqual([l["pick"] for l in gs[0]["legs"]], ["A", "B", "C"])
        self.assertEqual(gs[0]["madeAt"], "2026-12-09T02:00:00Z")

    def test_later_legs_make_a_second_group_not_a_replacement(self):
        legs = [leg(n, "2026-12-09T01:00:00Z", "2026-12-12T15:00:00Z") for n in "ABC"]
        legs += [leg(n, "2026-12-11T01:00:00Z", "2026-12-12T18:00:00Z") for n in "DEF"]
        gs = H.build_held(legs, self.day)
        self.assertEqual([[l["pick"] for l in g["legs"]] for g in gs], [["A", "B", "C"], ["D", "E", "F"]])
        self.assertEqual(gs[1]["madeAt"], "2026-12-11T01:00:00Z")

    def test_a_started_leg_is_not_offered(self):
        legs = [leg("A", "2026-12-09T01:00:00Z", "2026-12-12T15:00:00Z"),
                leg("B", "2026-12-09T01:00:00Z", "2026-12-12T15:00:00Z"),
                leg("Late", "2026-12-12T16:00:00Z", "2026-12-12T18:00:00Z"),
                leg("C", "2026-12-12T16:00:00Z", "2026-12-12T15:00:00Z")]   # known after its start
        gs = H.build_held(legs, self.day)
        self.assertEqual(gs, [])

    def test_onday_takes_only_legs_known_by_seven_uk(self):
        legs = [leg(n, "2026-12-11T20:00:00Z", "2026-12-12T15:00:00Z") for n in "AB"]
        legs += [leg("C", "2026-12-12T09:00:00Z", "2026-12-12T15:00:00Z")]
        self.assertEqual(H.build_onday(legs, self.day), [])
        legs[2]["firstAt"] = "2026-12-12T06:30:00Z"
        gs = H.build_onday(legs, self.day)
        self.assertEqual(len(gs), 1)
        self.assertEqual(gs[0]["madeAt"], "2026-12-12T07:00:00Z")

    def test_lead_hours_and_buckets(self):
        g = {"legs": [leg("A", "", "2026-12-12T15:00:00Z")], "madeAt": "2026-12-10T15:00:00Z",
             "won": True, "p": 0.4, "stake": 2, "odds": 2.0}
        self.assertEqual(H.lead_hours(g), 48)
        self.assertEqual(H.by_lead({"d": [g]})["48h+"], {"groups": 1, "won": 1, "expected": 0.4, "return": 1.0})


if __name__ == "__main__":
    unittest.main()


class HoldVariants(unittest.TestCase):
    """9 Dec 2026 (evening): variants held through card_replay.build itself."""
    def setUp(self):
        import card_replay as CR
        self.CR = CR
        self.seen = []

        def best(legs, used, after, name):
            self.seen.append(G.COMP_MAX)   # the variant's constant is in force while it builds
            return stub_best(legs, used, after, name)
        p = [mock.patch.object(G, "best_card", best),
             mock.patch.object(G, "built_kinds", lambda: [("Card 2x", 0, 0, 0)]),
             mock.patch.object(G, "CARD_MAX_GROUPS", 3)]
        for x in p: x.start(); self.addCleanup(x.stop)
        self.day = "2026-12-12"

    def test_a_variant_constant_holds_while_its_groups_are_built_and_is_restored(self):
        before = G.COMP_MAX
        legs = [leg(n, "2026-12-09T01:00:00Z", "2026-12-12T15:00:00Z") for n in "ABC"]
        gs = H.build_held(legs, self.day, variant="comp3")
        self.assertEqual(len(gs), 1)
        self.assertIn(3, self.seen)
        self.assertEqual(G.COMP_MAX, before)

    def test_room_is_what_the_cap_leaves_beside_held_groups(self):
        legs = [leg(n, "2026-12-09T01:00:00Z", "2026-12-12T15:00:00Z") for n in "ABCDEF"]
        legs += [leg(n, "2026-12-11T01:00:00Z", "2026-12-12T18:00:00Z") for n in "GHIJKL"]
        with mock.patch.object(G, "CARD_MAX_GROUPS", 3):
            gs = H.build_held(legs, self.day)
        self.assertEqual(len(gs), 3)
        self.assertEqual(gs[2]["madeAt"], "2026-12-11T01:00:00Z")

    def test_spanning_and_filler_variants_are_not_held(self):
        self.assertTrue(H.holdable("comp3"))
        self.assertFalse(H.holdable("rule13"))     # two-day groups
        self.assertFalse(H.holdable("fillwide"))   # an empty-day filler
        self.assertFalse(H.holdable("no-such-variant"))

    def test_variants_held_pairs_each_against_live_held(self):
        by = {self.day: [leg(n, "2026-12-09T01:00:00Z", "2026-12-12T15:00:00Z") for n in "ABC"]}
        out = H.variants_held(by, [self.day], ("comp3", "rule13"))
        self.assertEqual(out["rule13"], {"skipped": "two-day groups"})
        self.assertEqual(out["comp3"]["held"]["groups"], 1)
        self.assertEqual(out["comp3"]["heldVsLive"]["perDay"], 0.0)   # the same group as live
        self.assertIsNone(out["comp3"]["heldVsLive"]["pWorse"])
