"""An emailed Card group the page withdrew before its first start (mail_page.withdrawn_group; 15 Dec 2026).

12 Dec 2026: the 07:00 email carried a Card 2x (Hertha Berlin, Saracens, Club
Deportivo Olimpia) that the page withdrew at 11:57. The record never grades a
withdrawn group, so the Mailer tab showed it open for good. Fixtures only.
"""
import os, sys, unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import mail_page as B


def lrow(home, away, result, start, sport="football", pick=None):
    return {"sport": sport, "home": home, "away": away, "pick": pick or home, "start": start, "result": result}


def leg(home, away, when, odds, sport="football", hill=None):
    return {"pick": home, "event": f"{home} v {away}", "sport": sport, "when": when, "odds": odds, "hill": hill}


CARD = {"name": "Card 2x", "seq": 1, "odds": 2.95, "stake": 2, "p": 0.31,
        "legs": [leg("Hertha Berlin", "SV Darmstadt 98", "2026-12-12T12:00:00Z", 1.32, hill=1.30),
                 leg("Saracens", "La Rochelle", "2026-12-12T17:30Z", 1.49, sport="rugby"),
                 leg("Club Deportivo Olimpia", "Real España", "2026-12-13T01:00:00Z", 1.50)]}


def snap(card=CARD):
    return {"day": "2026-12-12", "list": [], "daily": None, "cards": [card], "edge": []}


class WithdrawnCard(unittest.TestCase):

    def test_lost_leg_settles_the_withdrawn_group_from_the_ledger(self):
        L = {"rows": [lrow("Hertha Berlin", "SV Darmstadt 98", "lost", "2026-12-12T12:00:00Z"),
                      lrow("Saracens", "La Rochelle", "lost", "2026-12-12T17:30:00Z", sport="rugby"),
                      lrow("Club Deportivo Olimpia", "Real España", "won", "2026-12-13T01:00:00Z")]}
        d = B.from_sent(snap(), {}, {}, {}, LX=B.ledger_index(L))
        g = d["cards"][0]
        self.assertTrue(g["withdrawn"])
        self.assertEqual(g["st"], "lost")
        self.assertEqual([l["st"] for l in g["legs"]], ["lost", "lost", "won"])
        rec = B.mail_record([{**d, "summary": B.summary(d)}])
        self.assertEqual(rec["lines"]["card"]["n"], 1)
        self.assertEqual(rec["lines"]["card"]["staked"], 2.0)
        self.assertTrue(rec["slips"][0]["withdrawn"])

    def test_won_pays_the_emailed_prices_and_a_void_leg_drops_out(self):
        L = {"rows": [lrow("Hertha Berlin", "SV Darmstadt 98", "won", "2026-12-12T12:00:00Z"),
                      lrow("Saracens", "La Rochelle", "void", "2026-12-12T17:30:00Z", sport="rugby"),
                      lrow("Club Deportivo Olimpia", "Real España", "won", "2026-12-13T01:00:00Z")]}
        g = B.from_sent(snap(), {}, {}, {}, LX=B.ledger_index(L))["cards"][0]
        self.assertEqual(g["st"], "won")
        self.assertAlmostEqual(g["paid"], 1.30 * 1.50, places=2)   # Hill's price where the email gave it

    def test_a_leg_with_no_result_keeps_it_open(self):
        L = {"rows": [lrow("Hertha Berlin", "SV Darmstadt 98", "won", "2026-12-12T12:00:00Z")]}
        g = B.from_sent(snap(), {}, {}, {}, LX=B.ledger_index(L))["cards"][0]
        self.assertEqual(g["st"], "open")
        self.assertIsNone(g["paid"])

    def test_a_replacement_under_the_same_name_is_not_the_emailed_group(self):
        other = {"name": "Card 2x", "seq": 1, "status": "won", "paid": 2.4,
                 "legs": [{"pick": "X", "event": "X v Y", "status": "won"}]}
        L = {"rows": [lrow("Hertha Berlin", "SV Darmstadt 98", "lost", "2026-12-12T12:00:00Z")]}
        GR = {("2026-12-12", "Card 2x", 1): other}
        g = B.from_sent(snap(), {}, GR, {}, LX=B.ledger_index(L))["cards"][0]
        self.assertTrue(g["withdrawn"])
        self.assertEqual(g["st"], "lost")

    def test_the_graded_group_is_still_used_when_it_holds_the_emailed_picks(self):
        graded = {"name": "Card 2x", "seq": 1, "status": "won", "paid": 2.95,
                  "legs": [{"pick": l["pick"], "event": l["event"], "status": "won"} for l in CARD["legs"]]}
        GR = {("2026-12-12", "Card 2x", 1): graded}
        g = B.from_sent(snap(), {}, GR, {}, LX=B.ledger_index({"rows": []}))["cards"][0]
        self.assertFalse(g.get("withdrawn"))
        self.assertEqual(g["st"], "won")


class ScaleSlipPrice(unittest.TestCase):

    def test_an_estimated_scale_group_keeps_its_price_in_the_slip_log(self):
        d = {"day": "2026-12-12", "source": "sent", "list": [], "daily": None, "cards": [], "edge": [],
             "scale": B.scale_section({"picks": [], "groups": [{"kind": 2, "name": "Scale double", "chance": 0.44,
                                                                 "price": None, "est": 1.71, "legs": []}]}, {})}
        rec = B.mail_record([d])
        self.assertEqual(rec["slips"][0]["odds"], 1.71)


if __name__ == "__main__":
    unittest.main()
