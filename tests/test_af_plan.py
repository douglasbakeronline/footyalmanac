"""The API-Football plan named when it lapses (1 Dec 2026).

The Pro plan dropped to the free tier on 30 Oct and 30 Nov 2026 and the builds
only said "allowance used up". sources.af_status reads /status (not counted
against the quota), af_plan_warnings words a lapse, an inactive plan or an
end date close by, and daylist / notify carry it. claude/af-plan-lapse-2026-12-01.md
"""
import json, os, sys, tempfile, unittest
from datetime import date, datetime, timezone
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import sources as S
import daylist as DL
import notify as N


def body(plan="Pro", end="2026-12-30T00:00:00+00:00", active=True, used=12, limit=7500):
    return {"get": "status", "errors": [], "results": 1,
            "response": {"account": {"firstname": "x"},
                         "subscription": {"plan": plan, "end": end, "active": active},
                         "requests": {"current": used, "limit_day": limit}}}


class Status(unittest.TestCase):
    def test_reads_the_body(self):
        self.assertEqual(S.af_status_from(body()),
                         {"plan": "Pro", "end": "2026-12-30", "active": True, "limitDay": 7500, "used": 12})

    def test_error_body_is_none(self):
        self.assertIsNone(S.af_status_from({"errors": {"token": "bad"}, "response": []}))
        self.assertIsNone(S.af_status_from(None))

    def test_why_names_the_errors(self):
        self.assertEqual(S.af_status_why({"errors": {"access": "Your subscription has expired"}, "response": []}),
                         "access: Your subscription has expired")
        self.assertEqual(S.af_status_why({"errors": [], "response": []}),
                         "no subscription in the answer (response is list)")

    def test_no_key_no_call(self):
        old = os.environ.pop("API_FOOTBALL_KEY", None)
        S._AF_STATUS.clear()
        try:
            self.assertIsNone(S.af_status())
        finally:
            S._AF_STATUS.clear()
            if old is not None:
                os.environ["API_FOOTBALL_KEY"] = old


class Warnings(unittest.TestCase):
    today = date(2026, 12, 1)

    def test_pro_plan_far_from_its_end_is_quiet(self):
        self.assertEqual(S.af_plan_warnings(S.af_status_from(body()), self.today), [])
        self.assertEqual(S.af_plan_warnings(None, self.today), [])

    def test_free_tier_is_a_lapse(self):
        w = S.af_plan_warnings(S.af_status_from(body(plan="Free", limit=100)), self.today)
        self.assertEqual(len(w), 1)
        self.assertIn("daily limit is 100", w[0])
        self.assertIn("Pro plan has lapsed", w[0])

    def test_status_refused_for_the_limit_is_a_lapse(self):
        why = S.af_status_why({"errors": {"requests": "You have reached the request limit for the day, Go to "
                                                       "https://dashboard.api-football.com to upgrade your plan."},
                               "response": []})
        w = S.af_plan_warnings(None, self.today, why)
        self.assertEqual(len(w), 1)
        self.assertIn("most likely lapsed", w[0])
        self.assertEqual(S.af_plan_warnings(None, self.today, "URLError"), [])
        self.assertEqual(S.af_plan_warnings(None, self.today, "token: bad key"), [])

    def test_inactive(self):
        w = S.af_plan_warnings(S.af_status_from(body(active=False)), self.today)
        self.assertTrue(w[0].startswith("API-Football subscription is inactive"))

    def test_end_close_by(self):
        st = S.af_status_from(body(end="2026-12-03T00:00:00+00:00"))
        self.assertIn("ends 2026-12-03 (in 2 days)", S.af_plan_warnings(st, self.today)[0])
        st = S.af_status_from(body(end="2026-12-05T00:00:00+00:00"))
        self.assertEqual(S.af_plan_warnings(st, self.today), [])
        st = S.af_status_from(body(end="2026-12-01T00:00:00+00:00"))
        self.assertIn("(today)", S.af_plan_warnings(st, self.today)[0])


class Carried(unittest.TestCase):
    def test_daylist_names_the_lapse_not_a_busy_day(self):
        warn = "API-Football daily limit is 100 (plan Free): the Pro plan has lapsed"
        with tempfile.TemporaryDirectory() as d:
            json.dump({"generated": "2026-12-01T08:00:00",
                       "health": {"apiFootball": {"calls": 0, "spent": True, "daysMissing": [],
                                                  "planWarnings": [warn]}}},
                      open(os.path.join(d, "data.json"), "w"))
            cv = DL.coverage("2026-12-01", [], d, datetime(2026, 12, 1, 9, tzinfo=timezone.utc))
        self.assertIn(f"football: {warn}", cv["gaps"])
        self.assertFalse(any("allowance used up" in g for g in cv["gaps"]))

    def test_briefing_carries_one_feed_line(self):
        og = {"days": [{"date": "2026-12-01", "groups": [{"name": "Card 2x", "status": "open", "legs": []}]}]}
        data = {"health": {"apiFootball": {"planWarnings": ["API-Football daily limit is 100", "second"]}}}
        b = N.briefing(og, data, datetime(2026, 12, 1, 7, 30, tzinfo=timezone.utc), "morning")
        self.assertIsNotNone(b)
        feed = [l for l in b[1].split("\n") if l.startswith("Feed: ")]
        self.assertEqual(feed, ["Feed: API-Football daily limit is 100"])


if __name__ == "__main__":
    unittest.main()
