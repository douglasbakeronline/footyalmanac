"""build_tennis.keep_previous (7 Dec 2026): the deploy keeps the last tennis
board only when this build priced nothing and the feed did not answer
cleanly; a clean answer with nothing ahead (the tours' December off-season)
is published as empty. No network."""
import json, os, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

import build_tennis as BT


class KeepPrevious(unittest.TestCase):
    def test_failed_feed_keeps_the_last_board(self):
        self.assertTrue(BT.keep_previous({"count": 0, "fetchOk": False}, {"count": 4}))

    def test_quiet_week_publishes_the_empty_board(self):
        self.assertFalse(BT.keep_previous({"count": 0, "fetchOk": True}, {"count": 4}))

    def test_file_from_before_fetchok_counts_as_not_clean(self):
        self.assertTrue(BT.keep_previous({"count": 0}, {"count": 1}))

    def test_missing_new_file_keeps_the_last_board(self):
        self.assertTrue(BT.keep_previous(None, {"count": 2}))

    def test_priced_matches_always_publish(self):
        self.assertFalse(BT.keep_previous({"count": 3, "fetchOk": False}, {"count": 9}))

    def test_nothing_to_keep(self):
        self.assertFalse(BT.keep_previous({"count": 0, "fetchOk": False}, {"count": 0}))
        self.assertFalse(BT.keep_previous({"count": 0, "fetchOk": False}, None))


class ReadBoard(unittest.TestCase):
    def test_reads_the_written_shape(self):
        doc = {"generated": "2026-12-07T08:00:00Z", "count": 0, "fetchOk": True, "matches": []}
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False) as f:
            f.write("window.__TENNIS_DATA__=" + json.dumps(doc, separators=(",", ":")) + ";")
        try:
            self.assertEqual(BT.read_board(f.name), doc)
        finally:
            os.unlink(f.name)

    def test_missing_or_broken_file_is_none(self):
        self.assertIsNone(BT.read_board("/nonexistent/tennis-data.js"))
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False) as f:
            f.write("window.__TENNIS_DATA__={broken;")
        try:
            self.assertIsNone(BT.read_board(f.name))
        finally:
            os.unlink(f.name)


class WorkflowReadsIt(unittest.TestCase):
    def test_deploy_guard_calls_keep_previous(self):
        wf = open(os.path.join(os.path.dirname(HERE), ".github", "workflows", "deploy.yml")).read()
        self.assertIn("T.keep_previous(new, old)", wf)

    def test_main_writes_fetchok(self):
        src = open(os.path.join(os.path.dirname(HERE), "build_tennis.py")).read()
        self.assertIn('"fetchOk": feed_ok', src)
        self.assertIn("feed_ok = feed_ok and window_ok", src)


if __name__ == "__main__":
    unittest.main()
