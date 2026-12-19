import io
import json
import os
import sys
import unittest
import urllib.error
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import daylist


def http(code):
    return urllib.error.HTTPError("http://x", code, "err", {}, io.BytesIO(b""))


class Body(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


GOOD = json.dumps({"date": "2026-12-19", "list": [{"key": "a", "full": {"x": 1}}], "reserve": []}).encode()


class Flaky:
    def __init__(self, *outcomes):
        self.outcomes, self.calls = list(outcomes), 0

    def __call__(self, url, timeout=0):
        self.calls += 1
        o = self.outcomes.pop(0)
        if isinstance(o, Exception):
            raise o
        return Body(o)


class PreviousFull(unittest.TestCase):
    def run_it(self, *outcomes):
        f = Flaky(*outcomes)
        err = io.StringIO()
        with mock.patch("urllib.request.urlopen", f), mock.patch("time.sleep"), \
                mock.patch.object(sys, "stderr", err):
            out = daylist.previous_full("2026-12-19")
        return out, f.calls, err.getvalue()

    def test_retries_a_blip(self):
        out, calls, err = self.run_it(OSError("reset"), http(503), GOOD)
        self.assertEqual(out, {"a": {"x": 1}})
        self.assertEqual(calls, 3)
        self.assertEqual(err, "")

    def test_all_fail_warns_and_returns_empty(self):
        out, calls, err = self.run_it(OSError("a"), OSError("b"), OSError("c"))
        self.assertEqual(out, {})
        self.assertEqual(calls, 3)
        self.assertIn("WARNING: previous daylist unreadable", err)

    def test_404_not_retried_but_named(self):
        out, calls, err = self.run_it(http(404))
        self.assertEqual(out, {})
        self.assertEqual(calls, 1)
        self.assertIn("WARNING", err)

    def test_other_day_is_empty_without_warning(self):
        old = json.dumps({"date": "2026-12-18", "list": []}).encode()
        out, calls, err = self.run_it(old)
        self.assertEqual(out, {})
        self.assertEqual(err, "")

    def test_no_fetch(self):
        self.assertEqual(daylist.previous_full("2026-12-19", fetch=False), {})


if __name__ == "__main__":
    unittest.main()
