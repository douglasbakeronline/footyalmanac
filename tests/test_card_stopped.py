"""24 Dec 2026 (Douglas): the Card is stopped and the slip retired. No new group
or slip is built, the ones already published are graded as they stood, and both
records stay. claude/card-stopped-2026-12-24.md"""
import json, os, sys, tempfile, unittest
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "tools"))
import groupings as G
import mailer as M
import notify as N
import slip as S

NOW = datetime(2026, 12, 25, 12, 0, tzinfo=timezone.utc)


def leg(pick, when):
    return {"pick": pick, "event": f"{pick} v Other", "when": when, "odds": 1.3, "p": 0.75, "sport": "football", "status": None}


def card(seq=1, start="2026-12-26T15:00:00Z", status="new"):
    return {"name": "Card 2x", "window": "Day", "rank": "Day", "seq": seq, "odds": 2.1, "p": 0.42, "rule": 14, "status": status,
            "legs": [leg(f"P{seq}{i}", start) for i in range(3)]}


class Held(unittest.TestCase):
    def test_switched_off(self):
        self.assertFalse(G.CARD_ON); self.assertEqual(G.CARD_STOPPED, S.RETIRED)

    def test_nothing_published_builds_nothing(self):
        self.assertEqual(G.card_held("2026-12-26", NOW, prev=[], archived=[]), [])
        self.assertEqual(G.card_held("2026-12-26", NOW, prev=[{"name": "Daily 2x", "legs": []}], archived=[]), [])

    def test_a_published_group_stays_as_shown(self):
        g = card()
        out = G.card_held("2026-12-26", NOW, prev=[g], archived=[])
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["status"], "holding"); self.assertFalse(out[0].get("locked"))
        self.assertEqual((out[0]["odds"], out[0]["legs"], out[0]["stake"]), (g["odds"], g["legs"], G.CARD_STAKE["Card 2x"]))

    def test_it_locks_at_its_first_start_so_it_is_archived(self):
        out = G.card_held("2026-12-26", datetime(2026, 12, 26, 15, 5, tzinfo=timezone.utc), prev=[card()], archived=[])
        self.assertTrue(out[0]["locked"])
        with tempfile.TemporaryDirectory() as d:
            was, G.ARCHIVE = G.ARCHIVE, d
            try: self.assertEqual(G.archive_locked({"date": "2026-12-26", "groups": out}, "2026-12-26T15:05:00Z"), 1)
            finally: G.ARCHIVE = was

    def test_the_archived_copy_wins(self):
        a = dict(card(), locked=True, odds=2.5)
        out = G.card_held("2026-12-26", NOW, prev=[card()], archived=[a])
        self.assertEqual([g["odds"] for g in out], [2.5])


class Slip(unittest.TestCase):
    def test_retired_builds_no_day_and_keeps_the_record(self):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, S.ARCHIVE))
            old = {"date": "2026-12-23", "slip": {"price": 3.2, "chance": 0.35, "ev": 1.1, "first": "2026-12-23T15:00:00Z",
                                                  "legs": [{"key": "k1", "pick": "A", "price": 3.2}]}}
            json.dump(old, open(os.path.join(d, S.ARCHIVE, "2026-12-23.json"), "w"))
            out = S.build(now=NOW, here=d, retired=S.RETIRED)
            self.assertEqual(os.listdir(os.path.join(d, S.ARCHIVE)), ["2026-12-23.json"])
            self.assertEqual(out["retired"], S.RETIRED)
            self.assertEqual([x["date"] for x in out["days"]], ["2026-12-23"])


class Told(unittest.TestCase):
    def test_the_briefing_leaves_the_card_out(self):
        self.assertFalse(N.card_on({"rules": {"card": {"on": False}}}))
        self.assertTrue(N.card_on({}))      # a build from before the switch
        og = {"rules": {"card": {"on": False}}, "days": [{"date": "2026-12-26", "groups": [card()]}]}
        self.assertIsNone(N.briefing(og, {}, datetime(2026, 12, 26, 7, 5, tzinfo=timezone.utc)))

    def test_the_emails_leave_both_out(self):
        src = {"grecord": {"days": []}, "record": {}, "scale": {}, "slip": {}}
        self.assertEqual([n for n, _ in M.week_cards(src, "2026-12-19", "2026-12-25")],
                         ["Daily 2x", "List card", "Edge picks", "Scale groups"])
        text = open(os.path.join(HERE, "mailer.py"), encoding="utf-8").read()
        self.assertNotIn('section("The Card"', text)

    def test_the_review_says_so_and_raises_no_alarm(self):
        import card_review_post as R
        with tempfile.TemporaryDirectory() as d:
            body = "\n".join(R.live_days_section(archive=d, today_="2027-01-10", record={}, ledger=[]))
        self.assertIn("The Card was stopped on 2026-12-24", body); self.assertNotIn("days running", body)


if __name__ == "__main__":
    unittest.main()
