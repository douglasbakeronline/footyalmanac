"""Every emailed pick and slip tracked from the first send (mail_page.py, mailer.snapshot; 10 Dec 2026).

Douglas, 10 Dec 2026, after asking which slip on the mailer had done best since
the start: "can we make sure its all fully tracked moving forwards". Fixtures
only, no network.
"""
import json, os, sys, tempfile, unittest
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import mailer as M
import mail_page as B


def lrow(home, away, result, start, sport="football", pick=None, **kw):
    return {"sport": sport, "home": home, "away": away, "pick": pick or home, "start": start, "result": result, **kw}


class LedgerResults(unittest.TestCase):
    """A list pick older than daylist.json's week is graded from the results ledger."""

    def test_list_pick_graded_from_the_ledger_when_daylist_has_moved_on(self):
        L = {"rows": [lrow("A", "B", "won", "2026-11-28T15:00:00Z"), lrow("C", "D", "lost", "2026-11-28T17:00:00Z")]}
        snap = {"day": "2026-11-28", "list": [{"sport": "football", "home": "A", "away": "B", "pick": "A", "start": "2026-11-28T15:00:00Z", "conf": .9},
                                              {"sport": "football", "home": "C", "away": "D", "pick": "C", "start": "2026-11-28T17:00:00Z", "conf": .85}],
                "daily": None, "cards": [], "edge": []}
        d = B.from_sent(snap, {}, {}, {}, LX=B.ledger_index(L))
        self.assertEqual([x["st"] for x in d["list"]], ["won", "lost"])

    def test_the_nearest_meeting_is_taken_and_another_pick_is_not(self):
        L = {"rows": [lrow("A", "B", "lost", "2026-10-01T15:00:00Z"),            # an earlier meeting of the pair
                      lrow("A", "B", "won", "2026-11-28T15:00:00Z"),
                      lrow("E", "F", "won", "2026-11-28T15:00:00Z", pick="F"),  # the ledger backed the other side
                      lrow("G", "H", "won", "2026-11-28T15:00:00Z", duplicate=True)]}
        X = B.ledger_index(L)
        it = lambda h, a: {"sport": "football", "home": h, "away": a, "pick": h, "start": "2026-11-28T15:00:00Z"}
        self.assertEqual(B.ledger_result(X, it("A", "B")), ("won", None))
        self.assertEqual(B.ledger_result(X, it("E", "F")), (None, None))
        self.assertEqual(B.ledger_result(X, it("G", "H")), (None, None))

    def test_daylist_result_still_wins_when_it_has_one(self):
        L = {"rows": [lrow("A", "B", "lost", "2026-11-28T15:00:00Z")]}
        LR = {B.key("football", "A", "B"): {"status": "won", "result": {"score": "2-0"}}}
        snap = {"day": "2026-11-28", "list": [{"sport": "football", "home": "A", "away": "B", "pick": "A", "start": "2026-11-28T15:00:00Z"}],
                "daily": None, "cards": [], "edge": []}
        self.assertEqual(B.from_sent(snap, LR, {}, {}, LX=B.ledger_index(L))["list"][0]["st"], "won")


class ScaleKept(unittest.TestCase):
    """The Scale section Scale subscribers got is kept with the email and graded."""

    def src(self):
        return {"daylist": {"date": "2026-12-05", "list": [], "early": [], "past": []},
                "groupings": {"days": [], "listBooks": {}, "prices": {}, "contexts": {}}, "data": {"days": []},
                "scale": {"days": [{"date": "2026-12-05",
                    "picks": [{"key": "k1", "sport": "football", "tier": "list", "pick": "A", "home": "A", "away": "B", "start": "2026-12-05T15:00:00Z",
                               "bet": "And over 2.5 goals", "chance": .6, "conf": .8, "price": 2.1},
                              {"key": "k2", "sport": "rugby", "tier": "list", "pick": "C", "home": "C", "away": "D", "start": "2026-12-05T17:00:00Z",
                               "bet": "By 8+", "chance": .7, "conf": .9, "price": None, "est": 1.35},
                              {"key": "k3", "sport": "nba", "tier": "reserve", "pick": "E", "home": "E", "away": "F", "start": "2026-12-05T23:00:00Z"}],
                    "groups": [{"kind": 2, "name": "Scale double", "legs": ["k1", "k2"], "chance": .42, "price": None, "est": 2.84}]}]}}

    def test_snapshot_keeps_the_list_tier_picks_and_the_groups(self):
        with tempfile.TemporaryDirectory() as d:
            snap = json.load(open(M.keep("2026-12-05", self.src(), datetime(2026, 12, 5, 7, 2, tzinfo=timezone.utc), {"subject": "S"}, folder=d)))
        self.assertEqual([p["key"] for p in snap["scale"]["picks"]], ["k1", "k2"])
        self.assertEqual(snap["scale"]["groups"][0]["legs"], ["k1", "k2"])
        self.assertEqual(snap["scale"]["groups"][0]["est"], 2.84)

    def test_scale_picks_and_group_graded_from_the_archive_states(self):
        snap = {"day": "2026-12-05", "list": [], "daily": None, "cards": [], "edge": [],
                "scale": {"picks": [{"key": "k1", "pick": "A", "price": 2.1}, {"key": "k2", "pick": "C", "est": 1.35}],
                          "groups": [{"kind": 2, "name": "Scale double", "legs": ["k1", "k2"], "price": None, "est": 2.84}]}}
        SC = {"2026-12-05": {"k1": {"key": "k1", "state": "scale", "price": 2.1}, "k2": {"key": "k2", "state": "scale", "price": None, "sport": "rugby", "chance": .7}}}
        d = B.from_sent(snap, {}, {}, {}, SC=SC)
        self.assertEqual([p["st"] for p in d["scale"]["picks"]], ["won", "won"])
        g = d["scale"]["groups"][0]
        self.assertEqual(g["st"], "won"); self.assertTrue(g["est"]); self.assertGreater(g["paid"], 1)

    def test_winner_without_the_scale_bet_is_a_lost_scale_pick(self):
        snap = {"day": "2026-12-05", "list": [], "daily": None, "cards": [], "edge": [],
                "scale": {"picks": [{"key": "k1", "pick": "A", "price": 2.1}],
                          "groups": [{"kind": 2, "name": "Scale double", "legs": ["k1", "k9"], "price": 4.0}]}}
        SC = {"2026-12-05": {"k1": {"key": "k1", "state": "won", "price": 2.1}}}
        d = B.from_sent(snap, {}, {}, {}, SC=SC)
        self.assertEqual(d["scale"]["picks"][0]["st"], "lost")
        self.assertEqual(d["scale"]["groups"][0]["st"], "open")      # a leg not in the archive yet


class Record(unittest.TestCase):
    """The record from the first sent email: every line, every slip, the best slip."""

    def days(self):
        won_daily = {"name": "Daily 2x", "seq": 1, "st": "won", "stake": 1, "paid": 2.63, "odds": 2.63, "legs": [{"pick": "A", "st": "won"}] * 4}
        lost_card = {"name": "Card 2x", "seq": 1, "st": "lost", "stake": 2, "paid": 0, "odds": 2.4, "legs": [{"pick": "A", "st": "won"}, {"pick": "B", "st": "lost"}]}
        won_card = {"name": "Card 2x", "seq": 2, "st": "won", "stake": 2, "paid": 2.54, "odds": 2.42, "legs": [{"pick": "A", "st": "won"}] * 3}
        return [
            {"day": "2026-11-24", "source": "rebuilt", "list": [{"st": "won", "conf": .9}], "daily": {"name": "Daily 2x", "st": "won", "stake": 1, "paid": 9.0, "legs": []},
             "cards": [], "edge": []},
            {"day": "2026-11-28", "source": "sent",
             "list": [{"pick": "A", "st": "won", "conf": .9, "star": True, "px": {"price": 1.2}},
                      {"pick": "B", "st": "lost", "conf": .8, "star": True, "px": {"price": 1.3}},
                      {"pick": "C", "st": "open", "conf": .7}],
             "daily": won_daily, "cards": [lost_card, won_card],
             "edge": [{"pick": "E", "st": "won", "best": 1.5, "odds": 1.45}, {"pick": "F", "st": "lost", "best": 1.3}]},
            {"day": "2026-11-29", "source": "sent", "list": [{"pick": "G", "st": "lost", "conf": .9, "star": True}],
             "daily": {"name": "Daily 2x", "seq": 1, "st": "lost", "stake": 1, "paid": 0, "odds": 2.2, "legs": [{"pick": "G", "st": "lost"}]},
             "cards": [], "edge": [],
             "scale": {"picks": [{"pick": "S", "st": "won", "price": 2.0}], "groups": [{"name": "Scale double", "st": "won", "paid": 3.1, "est": True, "legs": ["a", "b"]}]}},
        ]

    def test_lines_count_sent_emails_only(self):
        r = B.mail_record(self.days())
        self.assertEqual((r["sent"], r["rebuilt"], r["from"]), (2, 1, "2026-11-28"))
        self.assertEqual(r["lines"]["daily"], {"n": 2, "won": 1, "staked": 2.0, "returned": 2.63, "est": 0})
        self.assertEqual(r["lines"]["card"], {"n": 2, "won": 1, "staked": 4.0, "returned": 5.08, "est": 0})
        self.assertEqual(r["lines"]["edge"]["staked"], 2.0); self.assertEqual(r["lines"]["edge"]["returned"], 1.5)
        L = r["lines"]["list"]
        self.assertEqual((L["n"], L["won"], L["open"], L["priced"]), (3, 1, 1, 2))
        self.assertAlmostEqual(L["returned"], 1.2); self.assertAlmostEqual(L["quoted"], 2.6)
        self.assertEqual(r["lines"]["scale"], {"n": 1, "won": 1, "staked": 1.0, "returned": 3.1, "est": 1})

    def test_most_nailed_on_is_the_first_starred_pick_each_day(self):
        N = B.mail_record(self.days())["lines"]["nailed"]
        self.assertEqual((N["n"], N["won"]), (2, 1))       # A on the 28th (B is the second star), G on the 29th

    def test_every_slip_logged_and_the_best_by_profit(self):
        r = B.mail_record(self.days())
        self.assertEqual([(s["day"], s["name"], s["st"]) for s in r["slips"]],
                         [("2026-11-29", "Daily 2x", "lost"), ("2026-11-29", "Scale double", "won"),
                          ("2026-11-28", "Daily 2x", "won"), ("2026-11-28", "Card 2x", "lost"), ("2026-11-28", "Card 2x", "won")])
        best = r["best"]
        self.assertEqual((best[0]["name"], best[0]["net"]), ("Card 2x", 3.08))
        self.assertEqual(best[1]["name"], "Daily 2x")
        self.assertNotIn("Scale double", [b["name"] for b in best])   # an estimated price is never a best slip

    def test_open_slips_are_logged_not_counted(self):
        d = self.days()
        d[2]["daily"]["st"] = "open"
        r = B.mail_record(d)
        self.assertEqual(r["lines"]["daily"]["n"], 1)
        self.assertIn("open", [s["st"] for s in r["slips"]])


if __name__ == "__main__":
    unittest.main()
