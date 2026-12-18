"""18 Dec 2026: `holdpub`, the Card held as first published, read against the
record day by day in the nightly review's decisions table
(card_review_post.held_published, held_published_tally, row 10c).
claude/card-held-as-published-2026-12-18.md."""
import json, os, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import card_review_post as C


def grp(picks, odds=2.0, p=0.5, stake=2, name="Card 2x", day="2026-12-01"):
    return {"name": name, "odds": odds, "p": p, "stake": stake,
            "legs": [{"pick": k, "when": f"{day}T15:{i:02d}:00Z"} for i, k in enumerate(picks)]}


def entry(first, seen, gone=None, source="build"):
    e = {"kind": "card", "source": source, "firstSeen": seen, "first": first, "last": first}
    if gone: e["gone"] = gone
    return e


def ledger(day, results):
    return [{"pick": k, "start": f"{day}T15:{i:02d}:00Z", "result": r} for i, (k, r) in enumerate(results)]


class HeldPublished(unittest.TestCase):
    def test_first_shown_held_overlap_and_cap(self):
        a, b, c, d, e = (grp(["A", "B", "C"]), grp(["A", "D", "E"]), grp(["F", "G", "H"]),
                         grp(["I", "J", "K"]), grp(["L", "M", "N"]))
        doc = {"items": {
            "2": entry(b, "2026-11-30T10:00:00Z"),            # shares A with the earlier group: the page never builds it
            "1": entry(a, "2026-11-30T09:00:00Z", gone="2026-12-01T08:00:00Z"),
            "3": entry(c, "2026-11-30T11:00:00Z"),
            "4": entry(d, "2026-11-30T12:00:00Z"),
            "5": entry(e, "2026-11-30T13:00:00Z"),            # past the day's cap
            "w": entry(dict(grp(["X", "Y", "Z"]), wide=True), "2026-11-30T08:00:00Z"),
            "d": {"kind": "daily", "source": "build", "firstSeen": "2026-11-30T07:00:00Z", "first": grp(["Q", "R", "S"], name="Daily 2x")},
        }}
        held = C.held_published(doc, cap=3)
        self.assertEqual([[l["pick"] for l in g["legs"]] for g in held], [["A", "B", "C"], ["F", "G", "H"], ["I", "J", "K"]])

    def test_tally_pairs_days_against_the_record(self):
        day = "2026-12-01"
        with tempfile.TemporaryDirectory() as t:
            os.makedirs(os.path.join(t, "published"))
            # the page first showed A-B-C, withdrew it and staked its replacement A-E-F
            json.dump({"day": day, "items": {
                "1": entry(grp(["A", "B", "C"], odds=2.5), "2026-11-30T09:00:00Z", gone="2026-12-01T08:00:00Z"),
                "2": entry(grp(["A", "E", "F"], odds=2.0), "2026-12-01T08:00:00Z")}},
                open(os.path.join(t, "published", f"{day}.json"), "w"))
            json.dump({"groups": [grp(["A", "E", "F"], odds=2.0)]}, open(os.path.join(t, f"{day}.json"), "w"))
            rows = ledger(day, [("A", "won"), ("B", "won"), ("C", "won")]) + \
                [{"pick": "E", "start": f"{day}T15:01:00Z", "result": "lost"},
                 {"pick": "F", "start": f"{day}T15:02:00Z", "result": "won"}]
            r = C.held_published_tally(t, today_="2026-12-02", ledger=rows)
        self.assertEqual((r["held"]["groups"], r["held"]["won"], r["held"]["unitsReturned"]), (1, 1, 5.0))
        self.assertEqual((r["record"]["groups"], r["record"]["won"], r["record"]["unitsReturned"]), (1, 0, 0.0))
        self.assertEqual(r["days"], 1)
        self.assertEqual(r["perDay"], 5.0)          # held +3 units, the record -2
        self.assertEqual(r["pWorse"], 0.0)

    def test_open_day_left_out_of_the_pairing(self):
        day = "2026-12-01"
        with tempfile.TemporaryDirectory() as t:
            os.makedirs(os.path.join(t, "published"))
            json.dump({"items": {"1": entry(grp(["A", "B", "C"]), "2026-11-30T09:00:00Z")}},
                      open(os.path.join(t, "published", f"{day}.json"), "w"))
            r = C.held_published_tally(t, today_="2026-12-02", ledger=ledger(day, [("A", "won")]))
        self.assertEqual((r["held"]["groups"], r["held"]["settled"], r["days"], r["perDay"]), (1, 0, 0, None))

    def test_row_waits_then_goes_to_douglas(self):
        base = {"held": {"groups": 12, "settled": 12, "won": 4, "expected": 5.0, "unitsStaked": 24.0, "unitsReturned": 20.0},
                "record": {"groups": 9, "settled": 9, "won": 1, "expected": 3.6, "unitsStaked": 18.0, "unitsReturned": 4.0},
                "days": 8, "perDay": 0.4, "pWorse": 0.2}
        out = "\n".join(C.decisions_section({}, {}, today_="2026-12-18", heldpub=base))
        line = next(l for l in out.splitlines() if "holdpub" in l)
        self.assertIn("waiting", line)
        self.assertIn("4 of 12 won v 5.00 expected", line)
        self.assertIn("+0.40 units a day over 8 settled day(s), p(worse) 0.2", line)
        due = dict(base, held=dict(base["held"], settled=30, groups=30))
        self.assertIn("**due**", next(l for l in C.decisions_section({}, {}, today_="2026-12-18", heldpub=due) if "holdpub" in l))
        behind = dict(due, perDay=-0.1)
        self.assertNotIn("**due**", next(l for l in C.decisions_section({}, {}, today_="2026-12-18", heldpub=behind) if "holdpub" in l))
        self.assertFalse(any("holdpub" in l for l in C.decisions_section({}, {}, today_="2026-12-18")))


if __name__ == "__main__":
    unittest.main()
