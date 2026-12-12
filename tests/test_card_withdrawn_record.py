"""12 Dec 2026: the Card groups the page showed and withdrew before their first
start, tallied for the Bets tab's More numbers (groupings.withdrawn_record)
with the nightly review's own reader, so the two never disagree."""
import gzip, json, os, sys, tempfile, unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import groupings  # noqa: E402


def _entry(picks, start, gone, odds=2.4, stake=2, p=0.4):
    legs = [{"event": f"{n} v X", "pick": n, "sport": "football", "when": w} for n, w in picks]
    return {"kind": "card", "source": "build", "firstSeen": "2026-12-01T09:00:00Z", "lastSeen": gone,
            "builds": 3, "start": start, "gone": gone,
            "last": {"name": "Card 2x", "odds": odds, "bookOdds": odds, "p": p, "stake": stake, "legs": legs}}


class WithdrawnRecord(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.arch = os.path.join(self.tmp.name, "groupings-archive")
        os.makedirs(os.path.join(self.arch, "published"))
        a = [("A", "2026-12-02T15:00:00Z"), ("B", "2026-12-02T17:00:00Z")]
        b = [("C", "2026-12-02T15:00:00Z"), ("D", "2026-12-02T17:00:00Z")]
        kept = [("E", "2026-12-02T15:00:00Z"), ("F", "2026-12-02T17:00:00Z")]
        late = [("G", "2026-12-02T15:00:00Z"), ("H", "2026-12-02T17:00:00Z")]
        items = {"won": _entry(a, "2026-12-02T15:00:00Z", "2026-12-02T10:00:00Z"),
                 "lost": _entry(b, "2026-12-02T15:00:00Z", "2026-12-02T10:00:00Z", odds=3.0, p=0.5),
                 # its picks are in the day's archived group: not withdrawn
                 "kept": _entry(kept, "2026-12-02T15:00:00Z", "2026-12-02T10:00:00Z"),
                 # off after its first start: underway, not withdrawn
                 "late": _entry(late, "2026-12-02T15:00:00Z", "2026-12-02T16:00:00Z")}
        json.dump({"items": items}, open(os.path.join(self.arch, "published", "2026-12-02.json"), "w"))
        json.dump({"groups": [{"legs": [{"event": f"{n} v X", "pick": n} for n, _ in kept]}]},
                  open(os.path.join(self.arch, "2026-12-02.json"), "w"))
        res = {"A": "won", "B": "won", "C": "won", "D": "lost", "E": "lost", "F": "lost", "G": "lost", "H": "lost"}
        rows = [{"pick": n, "start": w, "result": res[n]} for n, w in a + b + kept + late]
        self.ledger = os.path.join(self.tmp.name, "results-ledger.json.gz")
        with gzip.open(self.ledger, "wt") as f: json.dump({"rows": rows}, f)

    def tearDown(self):
        self.tmp.cleanup()

    def test_tally(self):
        t = groupings.withdrawn_record(self.arch, self.ledger, today_="2026-12-03")
        self.assertEqual((t["groups"], t["settled"], t["won"]), (2, 2, 1))
        self.assertAlmostEqual(t["expected"], 0.9)
        self.assertEqual(t["unitsStaked"], 4)
        self.assertAlmostEqual(t["unitsReturned"], 4.8)
        self.assertEqual(t["from"], "2026-11-26")

    def test_unreadable_is_none(self):
        self.assertIsNone(groupings.withdrawn_record(os.path.join(self.tmp.name, "nowhere"), self.ledger,
                                                     today_="not-a-date"))


if __name__ == "__main__":
    unittest.main()
