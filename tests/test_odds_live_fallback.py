import io
import os
import sys
import tempfile
import time
import unittest
import urllib.error
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import odds

CSV = ("Div,Date,HomeTeam,AwayTeam,AvgH,AvgD,AvgA\n"
       "E0,15/12/2026,Arsenal,Chelsea,2.00,3.40,3.80\n")


class Resp:
    def __init__(self, body):
        self.body = body

    def read(self):
        return self.body

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def http(code):
    return urllib.error.HTTPError("http://x", code, "err", {}, io.BytesIO(b""))


@mock.patch.object(odds.time, "sleep", lambda s: None)
class LiveFallback(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.keep = os.path.join(self.dir.name, "live.csv")

    def tearDown(self):
        self.dir.cleanup()

    def run_live(self, urlopen, **kw):
        log = []
        with mock.patch("urllib.request.urlopen", urlopen):
            rows = odds.fetch_live(log=log, keep=self.keep, **kw)
        return rows, log

    def test_good_fetch_is_kept(self):
        rows, _ = self.run_live(lambda req, timeout=0: Resp(CSV.encode()))
        self.assertEqual(len(rows), 1)
        self.assertTrue(os.path.exists(self.keep))

    def test_outage_uses_last_good_copy_loudly(self):
        self.run_live(lambda req, timeout=0: Resp(CSV.encode()))

        def down(req, timeout=0):
            raise OSError("down")
        rows, log = self.run_live(down)
        self.assertEqual(len(rows), 1)
        self.assertTrue(any("last good copy" in l for l in log))

    def test_outage_without_copy_warns_and_is_empty(self):
        def down(req, timeout=0):
            raise OSError("down")
        rows, log = self.run_live(down)
        self.assertEqual(rows, [])
        self.assertTrue(any("no earlier copy" in l for l in log))

    def test_copy_too_old_is_not_used(self):
        self.run_live(lambda req, timeout=0: Resp(CSV.encode()))

        def down(req, timeout=0):
            raise OSError("down")
        rows, log = self.run_live(down, now=time.time() + 72 * 3600)
        self.assertEqual(rows, [])
        self.assertTrue(any("hours old" in l for l in log))

    def test_404_not_retried(self):
        calls = []

        def nf(req, timeout=0):
            calls.append(1)
            raise http(404)
        log = []
        with mock.patch("urllib.request.urlopen", nf):
            self.assertIsNone(odds._get("http://x", log=log))
        self.assertEqual(len(calls), 1)

    def test_5xx_retried(self):
        calls = []

        def bad(req, timeout=0):
            calls.append(1)
            raise http(503)
        with mock.patch("urllib.request.urlopen", bad):
            self.assertIsNone(odds._get("http://x", log=[]))
        self.assertEqual(len(calls), 3)


if __name__ == "__main__":
    unittest.main()
