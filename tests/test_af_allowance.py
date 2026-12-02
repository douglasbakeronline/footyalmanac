"""API-Football: a used-up daily allowance stops calls for the run, a burst limit is retried."""
import io, json, os, sys, tempfile, unittest
from unittest import mock
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import sources as S


def reply(doc):
    return mock.MagicMock(read=lambda: json.dumps(doc).encode())


class Allowance(unittest.TestCase):
    def setUp(self):
        S._AF_SPENT[0] = False
        S._AF_CACHE.clear()
        S._AF_NEXT[0] = 0.0
        S._AF_SLOW[0] = 0.0
        self._usage = dict(S.AF_USAGE)
        self._tmp = tempfile.TemporaryDirectory()
        self._mark = mock.patch.object(S, "_spent_marker", return_value=os.path.join(self._tmp.name, "spent"))
        self._mark.start()

    def tearDown(self):
        self._mark.stop()
        self._tmp.cleanup()
        S._AF_SPENT[0] = False
        S._AF_CACHE.clear()
        S._AF_NEXT[0] = 0.0
        S._AF_SLOW[0] = 0.0
        S.AF_USAGE.update(self._usage)

    @mock.patch.dict(os.environ, {"API_FOOTBALL_KEY": "k"})
    def test_daily_limit_stops_further_calls(self):
        daily = {"errors": {"requests": "You have reached the request limit for the day"}, "response": []}
        with mock.patch.object(S.urllib.request, "urlopen", return_value=reply(daily)) as op, \
             mock.patch.object(S.time, "sleep"), mock.patch("sys.stderr", io.StringIO()):
            self.assertEqual(S._af_get("/fixtures?league=1&season=2026"), [])
            self.assertEqual(S._af_get("/fixtures?league=2&season=2026"), [])
        self.assertEqual(op.call_count, 1)
        self.assertTrue(S._AF_SPENT[0])

    @mock.patch.dict(os.environ, {"API_FOOTBALL_KEY": "k"})
    def test_burst_limit_is_retried(self):
        burst = {"errors": {"rateLimit": "Too many requests"}, "response": []}
        ok = {"errors": [], "response": [{"id": 1}]}
        with mock.patch.object(S.urllib.request, "urlopen", side_effect=[reply(burst), reply(ok)]), \
             mock.patch.object(S.time, "sleep"):
            self.assertEqual(S._af_get("/fixtures?league=3&season=2026"), [{"id": 1}])
        self.assertFalse(S._AF_SPENT[0])

    @mock.patch.dict(os.environ, {"API_FOOTBALL_KEY": "k"})
    def test_minute_limit_waits_the_minute_and_slows_the_run(self):
        # 2 Dec 2026: the free tier's 10 a minute; two refusals in a row wait
        # the minute out once and pace the rest of the run, never give up
        burst = {"errors": {"rateLimit": "Too many requests. Your rate limit is 10 requests per minute."},
                 "response": []}
        ok = {"errors": [], "response": [{"id": 2}]}
        with mock.patch.object(S.urllib.request, "urlopen", side_effect=[reply(burst), reply(burst), reply(ok)]), \
             mock.patch.object(S.time, "sleep") as sl, mock.patch("sys.stderr", io.StringIO()):
            self.assertEqual(S._af_get("/odds?fixture=9&bet=1"), [{"id": 2}])
        waits = [c.args[0] for c in sl.call_args_list]
        self.assertIn(S.AF_MINUTE_WAIT, waits)
        self.assertAlmostEqual(S._AF_SLOW[0], 60 / S.AF_FREE_MINUTE + S.AF_SLOW_MARGIN)

    @mock.patch.dict(os.environ, {"API_FOOTBALL_KEY": "k"})
    def test_single_burst_keeps_the_pro_pace(self):
        burst = {"errors": {"rateLimit": "Too many requests"}, "response": []}
        ok = {"errors": [], "response": [{"id": 3}]}
        with mock.patch.object(S.urllib.request, "urlopen", side_effect=[reply(burst), reply(ok)]), \
             mock.patch.object(S.time, "sleep") as sl:
            S._af_get("/fixtures?league=4&season=2026")
        self.assertNotIn(S.AF_MINUTE_WAIT, [c.args[0] for c in sl.call_args_list])
        self.assertEqual(S._AF_SLOW[0], 0.0)

    @mock.patch.dict(os.environ, {"API_FOOTBALL_KEY": "k"})
    def test_minute_header_sets_the_pace_before_any_refusal(self):
        ok = mock.MagicMock(read=lambda: json.dumps({"errors": [], "response": []}).encode())
        ok.headers = {"x-ratelimit-limit": "10", "x-ratelimit-requests-remaining": "71"}
        with mock.patch.object(S.urllib.request, "urlopen", return_value=ok), mock.patch.object(S.time, "sleep"), \
             mock.patch("sys.stderr", io.StringIO()):
            S._af_get("/fixtures?league=5&season=2026")
        self.assertAlmostEqual(S._AF_SLOW[0], 6.5)
        self.assertEqual(S.AF_USAGE["left"], 71)

    def test_minute_pace(self):
        self.assertEqual(S.af_minute_pace(300), 0.0)   # the Pro plan
        self.assertEqual(S.af_minute_pace(None), 0.0)
        self.assertAlmostEqual(S.af_minute_pace(10), 6.5)


if __name__ == "__main__":
    unittest.main()
