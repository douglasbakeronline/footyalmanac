"""fetch_espn(keep=True): a failing ESPN serves the last good fixture window loudly."""
import io, json, os, sys, tempfile, time, unittest
from contextlib import redirect_stderr
from datetime import date
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import sources


class Resp:
    def __init__(self, body): self.body = body
    def read(self): return self.body


def ok_events(*a, **k):
    ev = {"id": "1", "date": "2026-12-06T15:00Z", "status": {"type": {"name": "STATUS_SCHEDULED"}},
          "competitions": [{"competitors": [
              {"homeAway": "home", "team": {"displayName": "Alpha"}},
              {"homeAway": "away", "team": {"displayName": "Beta"}}]}]}
    return Resp(json.dumps({"events": [ev]}).encode())


def down(*a, **k):
    raise TimeoutError("down")


@mock.patch.object(sources.time, "sleep", lambda s: None)
class EspnKeep(unittest.TestCase):
    D = date(2026, 12, 6)

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        p = mock.patch.object(sources, "AF_CACHE_DIR", self.tmp)
        p.start(); self.addCleanup(p.stop)
        sources._ESPN_DOWN["run"] = 0

    def call(self, fn, keep=True):
        sources._ESPN_DOWN["run"] = 0
        log = []
        with mock.patch.object(sources.urllib.request, "urlopen", fn), redirect_stderr(io.StringIO()):
            r = sources.fetch_espn("en.1", self.D, self.D, log=log, keep=keep)
        return r, log

    def test_outage_serves_last_good_window_with_warning(self):
        (rows, ok), _ = self.call(ok_events)
        self.assertTrue(ok and len(rows) == 1)
        (rows2, ok2), log = self.call(down)
        self.assertTrue(ok2)
        self.assertEqual(rows2, rows)
        self.assertTrue(any("WARNING" in l for l in log))

    def test_no_copy_still_fails_empty(self):
        self.assertEqual(self.call(down)[0], ([], False))

    def test_default_never_falls_back(self):
        self.call(ok_events)
        self.assertEqual(self.call(down, keep=False)[0], ([], False))

    def test_old_copy_not_used(self):
        self.call(ok_events)
        p = sources._espn_keep_path("en.1", sources.ESPN_SLUGS["en.1"][0])
        d = json.load(open(p)); d["at"] = time.time() - 4 * 86400
        json.dump(d, open(p, "w"))
        self.assertEqual(self.call(down)[0], ([], False))

    def test_empty_but_healthy_day_is_not_replaced(self):
        self.call(ok_events)
        empty = lambda *a, **k: Resp(b'{"events": []}')
        self.assertEqual(self.call(empty)[0], ([], False))


if __name__ == "__main__":
    unittest.main()
