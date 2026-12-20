"""The context desk's freshness line (20 Dec 2026): the desk's scheduled task
failed on every run from 19 Dec 06:57 UTC and every build read "0 from the
desk" with no other sign. claude/context-desk-stale-2026-12-20.md."""
import os, sys, unittest
from datetime import datetime, timezone

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import context_review as CX


def loader(files):
    return lambda day: files.get(day, {})


class DeskFreshness(unittest.TestCase):
    now = datetime(2026, 12, 20, 16, 30, tzinfo=timezone.utc)

    def test_stale_when_newest_read_is_old(self):
        files = {"2026-12-19": {"a": {"at": "2026-12-19T06:57:11Z"}, "b": {"at": "2026-12-19T06:44:00Z"}}}
        f = CX.desk_freshness(self.now, load=loader(files))
        self.assertEqual(f["days"], ["2026-12-19", "2026-12-20"])
        self.assertEqual(f["reads"], 2)
        self.assertEqual(f["newest"], "2026-12-19T06:57:11Z")
        self.assertTrue(f["stale"])
        self.assertAlmostEqual(f["hoursOld"], 33.5, places=1)
        line = CX.desk_fresh_line(f)
        self.assertIn("newest read 12-19 06:57 UTC", line)
        self.assertIn("\n::warning::the context desk", line)

    def test_fresh_reads_no_warning(self):
        files = {"2026-12-20": {"a": {"at": "2026-12-20T12:55:00Z"}}}
        f = CX.desk_freshness(self.now, load=loader(files))
        self.assertFalse(f["stale"])
        self.assertNotIn("::warning::", CX.desk_fresh_line(f))

    def test_no_files_is_stale(self):
        f = CX.desk_freshness(self.now, load=loader({}))
        self.assertIsNone(f["newest"])
        self.assertTrue(f["stale"])
        self.assertIn("no read on file for 12-19 and 12-20", CX.desk_fresh_line(f))

    def test_future_stamps_and_junk_ignored(self):
        files = {"2026-12-20": {"a": {"at": "2026-12-21T01:00:00Z"}, "b": {"at": "nonsense"}, "c": "x"}}
        f = CX.desk_freshness(self.now, load=loader(files))
        self.assertEqual(f["reads"], 0)
        self.assertTrue(f["stale"])

    def test_loader_error_never_raises(self):
        def bad(day): raise OSError("down")
        f = CX.desk_freshness(self.now, load=bad)
        self.assertTrue(f["stale"])

    def test_uk_day_after_midnight(self):
        # 00:30 UTC on 21 Dec is 21 Dec in London in winter
        f = CX.desk_freshness(datetime(2026, 12, 21, 0, 30, tzinfo=timezone.utc), load=loader({}))
        self.assertEqual(f["days"], ["2026-12-20", "2026-12-21"])


if __name__ == "__main__":
    unittest.main()
