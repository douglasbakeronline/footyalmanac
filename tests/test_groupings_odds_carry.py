"""A one-fixture price copy is carried when API-Football answers nothing (2 Dec 2026)."""
import json, os, sys, tempfile, time, unittest
from unittest import mock
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import groupings as G
import sources as S


class OddsCarry(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.tmp.name, "odds-77.json")
        with open(self.path, "w") as f:
            json.dump([{"bookmakers": [{"name": "Bet365"}]}], f)

    def tearDown(self):
        self.tmp.cleanup()
        S._AF_CACHE.pop("/odds?fixture=77&bet=1", None)

    def _age(self, secs):
        t = time.time() - secs
        os.utime(self.path, (t, t))

    def test_fresh_copy_read_without_a_call(self):
        self._age(60)
        with mock.patch.object(S, "_af_get") as get:
            items, n = G._odds_for(77, "k", self.tmp.name)
        get.assert_not_called()
        self.assertEqual(n, 0)
        self.assertEqual(items[0]["bookmakers"][0]["name"], "Bet365")

    def test_old_copy_carried_when_no_answer(self):
        self._age(G.ODDS_TTL + 600)
        before = os.path.getmtime(self.path)
        with mock.patch.object(S, "_af_get", return_value=[]):
            items, n = G._odds_for(77, "k", self.tmp.name)
        self.assertEqual(len(items), 1)
        self.assertEqual(os.path.getmtime(self.path), before)   # read time kept: pricedAt says how old

    def test_copy_past_carry_limit_dropped(self):
        self._age(G.ODDS_CARRY_MAX + 60)
        with mock.patch.object(S, "_af_get", return_value=[]):
            items, _ = G._odds_for(77, "k", self.tmp.name)
        self.assertEqual(items, [])

    def test_real_answer_replaces_copy(self):
        self._age(G.ODDS_TTL + 600)
        def answer(q):
            S._AF_CACHE[q] = []
            return []
        with mock.patch.object(S, "_af_get", side_effect=answer):
            items, _ = G._odds_for(77, "k", self.tmp.name)
        self.assertEqual(items, [])
        with open(self.path) as f:
            self.assertEqual(json.load(f), [])


if __name__ == "__main__":
    unittest.main()
