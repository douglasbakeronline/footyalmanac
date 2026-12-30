"""30 Dec 2026 (Douglas: "I need the graph to mirror exactly what was shown on
the day"): a past day of the Daily List leaves off what its page left off."""
import re, unittest
from pathlib import Path
import daylist, mailer

ROOT = Path(__file__).resolve().parent.parent
HTML = (ROOT / "index.html").read_text(encoding="utf-8")


def row(**kw):
    return dict({"sport": "ncaab", "home": "Duke", "away": "Elon", "list": True, "reserve": False, "px": 1.05, "ctier": "banker"}, **kw)


class LeftOff(unittest.TestCase):
    def test_the_days_rule(self):
        self.assertFalse(daylist.left_off(row()))
        self.assertTrue(daylist.left_off(row(px=1.04)))
        self.assertTrue(daylist.left_off(row(px=None)))
        self.assertTrue(daylist.left_off(row(ctier="leave")))
        self.assertFalse(daylist.left_off(row(sport="football", px=None, ctier=None)))

    def test_the_reserve_has_no_price_floor(self):
        self.assertFalse(daylist.left_off(row(list=False, reserve=True, px=None)))
        self.assertTrue(daylist.left_off(row(list=False, reserve=True, ctier="leave")))

    def test_only_list_and_reserve_picks_are_named(self):
        got = daylist.off_list({"2026-12-29": [row(px=1.01), row(home="Yale"), row(home="Iona", list=False, px=None)], "2026-12-28": [row()]})
        self.assertEqual(got, {"2026-12-29": ["ncaab|duke|elon"]})

    def test_a_row_keeps_its_tier(self):
        g = {"sport": "ncaab", "when": "2026-12-29T19:00Z", "home": "Duke", "away": "Elon", "pick": "Elon", "confidence": .8}
        self.assertEqual(daylist.sport_item(g)["ctier"], "leave")
        self.assertNotIn("ctier", daylist.sport_item(dict(g, sport="nba")))

    def test_one_floor_in_all_three_places(self):
        page = float(re.search(r"function listPriceMin\(sport\)\{ return \(\{ncaab: ([\d.]+)\}", HTML).group(1))
        self.assertEqual({"ncaab": page}, daylist.LIST_PRICE_MIN)
        self.assertEqual(mailer.LIST_PRICE_MIN, daylist.LIST_PRICE_MIN)

    def test_the_glance_and_how_it_went_read_it(self):
        self.assertIn("!leftOff(p.date,", HTML)
        self.assertIn("!leftOff(d, x.sk,", HTML)


if __name__ == "__main__":
    unittest.main()
