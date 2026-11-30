"""The nightly Card review's publish lead-time read (card_review_post.lead_time_tally
and the decisions table's lead-time row, 30 Nov 2026,
claude/card-lead-time-row-2026-11-30.md)."""
import json, os, shutil, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "tools"))
import card_review_post as C


def group(name, seq, first_leg, status, p, paid, stake=2, wide=False):
    return {"name": name, "seq": seq, "wide": wide, "status": status, "p": p, "paid": paid if status == "won" else 0,
            "stake": stake, "legs": [{"pick": f"{name} {seq} a", "when": first_leg}, {"pick": f"{name} {seq} b", "when": "2026-11-29T20:00Z"}]}


def arch(name, seq, first, wide=False, picks=None):
    picks = picks or [f"{name} {seq} a", f"{name} {seq} b"]
    return {"name": name, "seq": seq, "wide": wide, "first": first, "legs": [{"pick": p} for p in picks]}


class TestLeadTally(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.dir)

    def write(self, day, groups):
        with open(os.path.join(self.dir, f"{day}.json"), "w") as f:
            json.dump({"date": day, "groups": groups}, f)

    def test_buckets_by_first_sight(self):
        # first leg 2026-11-29 12:00 UTC; published 6h, 20h, 30h and 84h before
        self.write("2026-11-29", [arch("Card 2x", 1, "2026-11-29T06:00:00Z"),
                                  arch("Card 2x", 2, "2026-11-28T16:00:00Z"),
                                  arch("Card 2x", 3, "2026-11-28T06:00:00Z"),
                                  arch("Card 3x", 1, "2026-11-26T00:00:00Z"),
                                  arch("Daily 2x", None, "2026-11-26T00:00:00Z")])
        rec = {"days": [{"date": "2026-11-29", "groups": [
            group("Card 2x", 1, "2026-11-29T12:00Z", "won", 0.5, 2.2),
            group("Card 2x", 2, "2026-11-29T12:00Z", "lost", 0.4, 2.5),
            group("Card 2x", 3, "2026-11-29T12:00:00Z", "pending", 0.4, 2.5),
            group("Card 3x", 1, "2026-11-29T12:00Z", "won", 0.3, 3.1, stake=1),
            group("Daily 2x", None, "2026-11-29T12:00Z", "won", 0.5, 2.0)]}]}
        t = C.lead_time_tally(rec, self.dir)
        self.assertEqual(list(t), ["under 12h", "12-24h", "24-48h", "48h+"])
        self.assertEqual((t["under 12h"]["settled"], t["under 12h"]["won"]), (1, 1))
        self.assertEqual(t["under 12h"]["unitsStaked"], 2)
        self.assertAlmostEqual(t["under 12h"]["unitsReturned"], 4.4)
        self.assertEqual((t["12-24h"]["settled"], t["12-24h"]["won"], t["12-24h"]["unitsReturned"]), (1, 0, 0))
        self.assertEqual(t["24-48h"]["settled"], 0)          # pending: not settled
        self.assertEqual(t["24-48h"]["groups"], 1)
        self.assertEqual((t["48h+"]["settled"], t["48h+"]["won"]), (1, 1))   # the Card 3x; the Daily 2x is not the Card
        self.assertAlmostEqual(t["48h+"]["expected"], 0.3)

    def test_filler_and_unmatched_left_out(self):
        self.write("2026-11-29", [arch("Card 2x", 1, "2026-11-29T06:00:00Z", wide=True)])
        rec = {"days": [{"date": "2026-11-29", "groups": [
            group("Card 2x", 1, "2026-11-29T12:00Z", "won", 0.5, 2.2, wide=True),
            group("Card 2x", 2, "2026-11-29T12:00Z", "won", 0.5, 2.2)]},       # no archive copy
                        {"date": "2026-11-30", "groups": [group("Card 2x", 1, "2026-11-30T12:00Z", "won", 0.5, 2.2)]}]}
        t = C.lead_time_tally(rec, self.dir)
        self.assertEqual(sum(b["groups"] for b in t.values()), 0)

    def test_windows_without_seq_told_apart_by_picks(self):
        # before rule 8 a day held one Card 2x a window, every one seq None
        self.write("2026-10-27", [arch("Card 2x", None, "2026-10-27T06:00:00Z", picks=["A", "B"]),
                                  arch("Card 2x", None, "2026-10-25T00:00:00Z", picks=["C", "D"])])
        g1 = group("Card 2x", None, "2026-10-27T12:00Z", "won", 0.5, 2.2)
        g2 = group("Card 2x", None, "2026-10-27T12:00Z", "lost", 0.4, 2.5)
        g1["legs"][0]["pick"], g1["legs"][1]["pick"] = "B", "A"
        g2["legs"][0]["pick"], g2["legs"][1]["pick"] = "C", "D"
        t = C.lead_time_tally({"days": [{"date": "2026-10-27", "groups": [g1, g2]}]}, self.dir)
        self.assertEqual((t["under 12h"]["settled"], t["under 12h"]["won"]), (1, 1))
        self.assertEqual((t["48h+"]["settled"], t["48h+"]["won"]), (1, 0))


def bucket(settled, won, expected):
    return {"groups": settled, "settled": settled, "won": won, "expected": expected, "unitsStaked": 2 * settled,
            "unitsReturned": 4.4 * won}


class TestLeadRow(unittest.TestCase):
    def leads(self, n48, won48, exp48):
        return {"under 12h": bucket(30, 10, 10.9), "12-24h": bucket(20, 7, 7.0), "24-48h": bucket(8, 3, 2.8),
                "48h+": bucket(n48, won48, exp48)}

    def row(self, leads):
        out = C.decisions_section({}, {}, {}, today_="2026-12-01", leads=leads)
        return next(l for l in out if l.startswith("| An on-its-day Card")), out

    def test_no_row_without_leads(self):
        out = C.decisions_section({}, {}, {}, today_="2026-12-01")
        self.assertFalse(any(l.startswith("| An on-its-day Card") for l in out))

    def test_waiting_under_twenty(self):
        r, _ = self.row(self.leads(5, 0, 1.9))
        self.assertIn("| waiting |", r)
        self.assertIn("48h+ 0 of 5 won v 1.90 expected", r)
        self.assertIn("under 12h 10 of 30 won v 10.90 expected", r)

    def test_due_at_twenty_under_expectation(self):
        r, out = self.row(self.leads(20, 5, 7.2))
        self.assertIn("**due**", r)
        base = C.decisions_section({}, {}, {}, today_="2026-12-01")
        n = lambda o: sum(1 for l in o if l.startswith("| ") and ("**due**" in l or "**fired**" in l))
        self.assertEqual(n(out), n(base) + 1)

    def test_reviewed_at_twenty_at_or_above(self):
        r, _ = self.row(self.leads(20, 8, 7.2))
        self.assertIn("reviewed, no change", r)
        self.assertNotIn("**due**", r)


if __name__ == "__main__":
    unittest.main()
