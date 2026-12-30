"""17 Nov 2026: the Daily 2x (groupings.daily_group_v1: rule 1, to 30 Dec 2026), one slip a day, the
model's strongest picks at 1.10+, tier by tier, until it pays 2x."""
import os, sys, unittest
from datetime import datetime, timezone
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import groupings as G

DAY = "2026-11-17"
NOW = datetime(2026, 11, 17, 8, 0, tzinfo=timezone.utc)


def leg(i, odds, pm, lst=False, res=False, sport="nba", hour=15, est=False):
    l = {"event": f"a{i} v b{i}", "pick": f"a{i}", "sport": sport, "comp": "c", "odds": odds, "p": pm, "pModel": pm,
         "when": f"{DAY}T{hour:02d}:00:00Z", "est": est, "margin": 1.04, "date": DAY, "code": "x", "list": lst, "reserve": res}
    return dict(G.honest(l), fair=round(pm - 0.02, 4))      # the bookmakers close to the model: a leg they doubt is refused (30 Dec 2026)


class Daily2x(unittest.TestCase):
    def test_list_then_reserve_strongest_first(self):
        L = [leg(1, 1.40, 0.80, res=True), leg(2, 1.20, 0.90, lst=True), leg(3, 1.30, 0.85, lst=True), leg(4, 1.50, 0.95, res=True)]
        g = G.daily_group_v1(L, NOW)
        # list first (a2, a3: 1.56), then the strongest reserve (a4): 2.34
        self.assertEqual({l["pick"] for l in g["legs"]}, {"a2", "a3", "a4"})
        self.assertFalse(g["short"]); self.assertEqual(g["tiers"], ["list", "reserve"])

    def test_floor_college_estimates_started(self):
        L = [leg(1, 1.08, 0.99, lst=True), leg(2, 1.60, 0.99, lst=True, sport="ncaab"), leg(3, 1.60, 0.99, lst=True, est=True),
             leg(4, 1.60, 0.99, lst=True, hour=7), leg(5, 1.45, 0.9, lst=True), leg(6, 1.45, 0.85, lst=True)]
        self.assertEqual([l["pick"] for l in G.daily_group_v1(L, NOW)["legs"]], ["a5", "a6"])

    def test_football_tops_up_then_any(self):
        L = [leg(1, 1.30, 0.9, lst=True), leg(2, 1.30, 0.70, sport="football"), leg(3, 1.30, 0.60, sport="football"),
             leg(4, 1.30, 0.80, sport="tennis")]
        g = G.daily_group_v1(L, NOW)
        self.assertEqual([l["tier"] for l in sorted(g["legs"], key=lambda l: l["pick"])], ["list", "football", "any"])

    def test_short_slip_still_published(self):
        g = G.daily_group_v1([leg(1, 1.30, 0.9, lst=True)], NOW)
        self.assertTrue(g["short"]); self.assertEqual(g["odds"], 1.3)

    @staticmethod
    def fb(i, odds=1.30, opp=10.0, pm=0.85, **kw):
        l = {"event": f"a{i} v b{i}", "pick": f"a{i}", "home": f"a{i}", "away": f"b{i}", "side": "h", "sport": "football", "comp": "c",
             "code": "en.1", "odds": odds, "opp": opp, "draw": 5.5, "p": pm, "pModel": pm, "when": f"{DAY}T15:00:00Z", "est": False,
             "margin": 1.04, "date": DAY, "list": False, "reserve": True}
        return dict(G.honest(dict(l, **kw)), fair=round(pm - 0.02, 4))      # close to the model: a doubted leg is refused

    def test_rule_2_takes_short_favourites_against_outsiders(self):
        good = [self.fb(i) for i in range(1, 4)]
        bad = [self.fb(10, odds=1.45), self.fb(11, odds=1.05), self.fb(12, opp=8.5), self.fb(13, opp=None), self.fb(14, code="br.1"),
               self.fb(15, est=True), self.fb(16, when=f"{DAY}T07:00:00Z"), self.fb(17, when=None), dict(self.fb(18), sport="nba"), self.fb(19, turned=True)]
        g = G.daily_group(bad + good, NOW)
        self.assertEqual({l["pick"] for l in g["legs"]}, {"a1", "a2", "a3"})     # 1.3 cubed: 2.20
        self.assertEqual((g["rule"], g["short"]), (2, False))

    def test_rule_2_orders_by_the_average_of_both_chances_and_never_goes_short(self):
        L = [self.fb(1, odds=1.40, pm=0.70), self.fb(2, odds=1.40, pm=0.95), self.fb(3, odds=1.40, pm=0.90), self.fb(4, odds=1.40, pm=0.92)]
        self.assertEqual({l["pick"] for l in G.daily_group(L, NOW)["legs"]}, {"a2", "a3", "a4"})
        self.assertIsNone(G.daily_group(L[:2], NOW))                                       # 1.96
        self.assertIsNone(G.daily_group([self.fb(i, odds=1.10) for i in range(9)], NOW))   # six picks pay 1.77

    def daily(self, L, at, **kw):
        return [g for g in G.build_list_card(L, DAY, at, archived=[], **kw) if G.is_daily(g["name"])]

    def test_no_slip_on_a_day_without_one(self):
        self.assertEqual(self.daily([leg(1, 1.50, 0.9, lst=True), leg(2, 1.50, 0.9, lst=True)], NOW), [])

    def test_rebuilt_until_its_day_then_held(self):
        early, on_day = datetime(2026, 11, 16, 22, 0, tzinfo=timezone.utc), datetime(2026, 11, 17, 7, 40, tzinfo=timezone.utc)
        L = [self.fb(i) for i in range(1, 4)]
        first = self.daily(L, early)[0]
        better = [self.fb(i, pm=0.95) for i in range(5, 8)]
        again = self.daily(L + better, early, prev=[first])[0]
        self.assertEqual({l["pick"] for l in again["legs"]}, {"a5", "a6", "a7"})
        held = self.daily(L, on_day, prev=[again])[0]
        self.assertEqual({l["pick"] for l in held["legs"]}, {"a5", "a6", "a7"})

    def test_each_rule_keeps_its_own_record(self):
        src = open(os.path.join(HERE, "groupings.py")).read()
        self.assertIn('is_daily(g["name"]) and g.get("rule") == DAILY_RULE', src)
        self.assertIn('is_daily(g["name"]) and g.get("rule") != DAILY_RULE', src)

    def test_reserve_reaches_the_leg(self):
        src = open(os.path.join(HERE, "groupings.py")).read()
        # three pool legs (football, tennis, the other sports) and, since 10 Dec 2026,
        # their three context-only twins (context_only)
        self.assertEqual(src.count('"reserve": bool('), 6)


if __name__ == "__main__":
    unittest.main()
