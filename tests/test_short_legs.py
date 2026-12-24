"""6 Dec 2026 (claude/short-legs-2026-12-06.md): no leg priced under 1.10 in any
slip the site builds, the Short mark at the same line, and the Starred run's
warnings on a slip's shape (leg count, short legs, blind spots, legs off the
list). Standard library only; the page's part runs where node is installed."""
import json, os, re, shutil, subprocess, sys, unittest
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import groupings as G
import mailer as M
import notify as N
import slip as S

DAY = "2026-11-17"
NOW = datetime(2026, 11, 17, 8, 0, tzinfo=timezone.utc)
PAGE = open(os.path.join(HERE, "index.html"), encoding="utf-8").read()


def leg(i, odds, pm, lst=True, sport="nba"):
    l = {"event": f"a{i} v b{i}", "pick": f"a{i}", "sport": sport, "comp": "c", "odds": odds, "p": pm, "pModel": pm,
         "when": f"{DAY}T15:00:00Z", "est": False, "margin": 1.04, "date": DAY, "code": "x", "list": lst}
    return G.honest(l)


class OneFloor(unittest.TestCase):
    def test_the_floor_is_one_number_everywhere(self):
        self.assertEqual(G.SLIP_ODDS_MIN, 1.10)
        self.assertEqual(S.ODDS_MIN, G.SLIP_ODDS_MIN)
        self.assertEqual(M.SHORT_PRICE, G.SLIP_ODDS_MIN)
        m = re.search(r"function slipMin\(\)\{ return ([0-9.]+); \}", PAGE)
        self.assertIsNotNone(m, "index.html: slipMin() not found")
        self.assertEqual(float(m.group(1)), G.SLIP_ODDS_MIN)
        self.assertIn("const SHORT_PRICE = slipMin();", PAGE)

    def test_every_slip_the_site_builds_starts_at_the_floor(self):
        for name, target, odds_min, legs_max in G.LIST_KINDS:
            self.assertGreaterEqual(odds_min, G.SLIP_ODDS_MIN, name)
        self.assertGreaterEqual(G.DAILY_ODDS_MIN, G.SLIP_ODDS_MIN)
        self.assertGreaterEqual(G.CARD_ODDS[0], G.SLIP_ODDS_MIN)


class ListLong(unittest.TestCase):
    def test_a_leg_under_the_floor_is_left_out(self):
        # 6 Dec: Johor at 1.04 and Virtus at 1.05 led that day's List long
        L = [leg(1, 1.04, 0.92), leg(2, 1.05, 0.91)] + [leg(i, 1.12, 0.90 - i * 0.01) for i in range(3, 11)]
        gs = [g for g in G.build_list_card(L, DAY, NOW, archived=[]) if not G.is_daily(g["name"])]
        self.assertEqual([g["name"] for g in gs], ["List long"])
        self.assertTrue(all(l["odds"] >= G.SLIP_ODDS_MIN for l in gs[0]["legs"]))
        self.assertNotIn("a1", {l["pick"] for l in gs[0]["legs"]})
        self.assertNotIn("a2", {l["pick"] for l in gs[0]["legs"]})

    def test_a_day_of_short_picks_has_no_list_card(self):
        L = [leg(i, 1.06, 0.95) for i in range(1, 15)]
        self.assertEqual(G.build_list_card(L, DAY, NOW, archived=[]), [])


class BetsSlip(unittest.TestCase):
    def row(self, key, price, conf=0.70):
        return {"key": key, "sport": "football", "comp": "X", "home": f"H{key}", "away": f"A{key}", "pick": f"H{key}", "side": "h",
                "conf": conf, "start": "2026-11-17T15:00:00Z", "result": None, "last": {"o": price, "src": "pool"},
                "list": True, "reserve": False}

    def test_a_leg_under_the_floor_is_refused(self):
        graded = [dict(self.row(f"g{p}{i}", p, 0.9), result="won" if i < 95 else "lost", start="2026-11-01T15:00:00Z")
                  for p in (1.07, 1.20) for i in range(100)]
        rates = S.band_rates(graded)
        legs, off = S.candidates(DAY, [self.row("short", 1.07, 0.93), self.row("ok", 1.20, 0.85)], rates, NOW)
        self.assertEqual([l["key"] for l in legs], ["ok"])
        self.assertEqual(off.get("too short for a slip"), 1)


class Briefing(unittest.TestCase):
    def test_too_short_reads_a_real_price_only(self):
        self.assertTrue(N._too_short({"odds": 1.07}))
        self.assertFalse(N._too_short({"odds": 1.10}))
        self.assertFalse(N._too_short({"odds": 1.07, "est": True}))
        self.assertFalse(N._too_short({}))


def page_functions():
    start = PAGE.index("function slipFlags(legs){")
    end = PAGE.index("// The Daily List's row for an item, shared with Starred", start)
    return "function slipMin(){ return 1.10; }\nvar SLIP_LEGS_MAX = 5;\n" + PAGE[start:end]


@unittest.skipUnless(shutil.which("node"), "node not installed")
class SlipFlags(unittest.TestCase):
    def flags(self, legs):
        js = page_functions() + f"\nconsole.log(JSON.stringify(slipFlags({json.dumps(legs)})));"
        return json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout)

    def test_the_slip_of_6_dec(self):
        legs = [{"pick": "Struga", "list": False, "reserve": True, "px": 1.49},
                {"pick": "Johor Darul Takzim", "list": True, "px": 1.04, "short": True},
                {"pick": "FC Midtjylland", "list": False, "reserve": True, "px": 1.28},
                {"pick": "AFC Ajax", "list": False, "reserve": True, "px": 1.31},
                {"pick": "Virtus", "list": True, "px": 1.07, "short": True},
                {"pick": "Bursaspor", "list": False, "blind": True, "px": 1.07, "short": True},
                {"pick": "PAOK", "list": False, "px": 1.18},
                {"pick": "AC Milan", "list": False, "reserve": True, "px": 1.21}]
        out = self.flags(legs)
        self.assertEqual(len(out), 4)
        self.assertIn("8 legs.", out[0])
        self.assertIn("stopped at 5", out[0])
        self.assertIn("Johor Darul Takzim (1.04), Virtus (1.07), Bursaspor (1.07)", out[1])
        self.assertIn("multiply the payout by 1.19", out[1])
        self.assertIn("3 more ways", out[1])
        self.assertIn("Bursaspor", out[2])
        self.assertIn("Blind spot:", out[2])
        self.assertIn("Struga (reserve), FC Midtjylland (reserve), AFC Ajax (reserve), PAOK, AC Milan (reserve)", out[3])
        self.assertNotIn("Bursaspor", out[3])            # named once, as a blind spot

    def test_a_clean_short_slip_says_nothing(self):
        legs = [{"pick": "A", "list": True, "px": 1.30}, {"pick": "B", "list": True, "px": 1.25}, {"pick": "C", "list": True}]
        self.assertEqual(self.flags(legs), [])

    def test_names_are_escaped_and_one_short_leg_reads_singular(self):
        out = self.flags([{"pick": "A <b>", "list": True, "px": 1.05, "short": True}])
        self.assertEqual(len(out), 1)
        self.assertIn("A &lt;b&gt; (1.05)", out[0])
        self.assertIn("It multiplies the payout by 1.05 and is one more way", out[0])


if __name__ == "__main__":
    unittest.main()
