"""sources.prior_fill's break read (13 Dec 2026): openfootball's 2025-26
League One and League Two files agree with football-data.co.uk on every
scored pair to round 14 and on few after it (ESPN: Reading 1-0 Stevenage on
6 Nov 2025, openfootball 2-0), so a refusal whose disagreements all start on
one date, with the pairs before it clean and most after it wrong, can take
football-data's results from that date on (claude/prior-fill-break-2026-12-13.md)."""
import os, sys, unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import sources as S

TODAY = "2026-12-13"
CLUBS = [("Reading FC", "Reading"), ("Stevenage FC", "Stevenage"),
         ("Blackpool FC", "Blackpool"), ("Cardiff City", "Cardiff")]


def build(n_before=6, n_after=6, wrong_after=5, noise_before=0):
    """openfootball and football-data rows for one season: n_before scored
    pairs before 2025-11-06 (noise_before of them disagreeing), n_after from
    it (wrong_after disagreeing), plus one unscored openfootball fixture and
    one football-data result after the file's fixtures."""
    of_rows, fd_rows = [], []
    def add(day, i, of_score, fd_score):
        (h, fh), (a, fa) = CLUBS[i % 4], CLUBS[(i + 1) % 4]
        of_rows.append((day, h, a) + of_score)
        fd_rows.append({"code": "en.3", "date": day, "home": fh, "away": fa,
                        "hg": fd_score[0], "ag": fd_score[1]})
    for k in range(n_before):
        day = f"2025-08-{k + 1:02d}"
        add(day, k, (1, 0), (2, 2) if k < noise_before else (1, 0))
    for k in range(n_after):
        day = f"2025-11-{k + 6:02d}"
        add(day, k, (2, 0), (1, 0) if k < wrong_after else (2, 0))
    of_rows.append(("2026-01-10", "Reading FC", "Cardiff City", None, None))
    fd_rows.append({"code": "en.3", "date": "2026-01-10", "home": "Reading",
                    "away": "Cardiff", "hg": 3, "ag": 3})
    fd_rows.append({"code": "en.3", "date": "2026-04-25", "home": "Cardiff",
                    "away": "Reading", "hg": 0, "ag": 1})
    return of_rows, fd_rows


class BreakRead(unittest.TestCase):
    def fill(self, *a, on=False, **k):
        of_rows, fd_rows = build(*a, **k)
        return S.prior_fill("en.3", of_rows, fd_rows, TODAY, check_min=4, break_on=on)

    def test_clean_before_wrong_after_names_the_break(self):
        rows, info = self.fill()
        self.assertIn("disagree", info["refused"])
        b = info["break"]
        self.assertEqual(b["from"], "2025-11-06")
        # "after" counts the pairs from the break to its last disagreement
        self.assertEqual((b["before"], b["after"], b["afterDisagree"], b["tail"]), (6, 5, 5, 1))
        # off: openfootball's own scored rows are kept untouched
        self.assertIn(("2025-11-06", "Reading FC", "Stevenage FC", 2, 0), rows)
        self.assertEqual(len(rows), 12)

    def test_break_on_takes_football_data_from_the_break(self):
        rows, info = self.fill(on=True)
        self.assertIsNone(info["refused"])
        self.assertTrue(info["break"]["used"])
        self.assertIn(("2025-11-06", "Reading FC", "Stevenage FC", 1, 0), rows)
        self.assertNotIn(("2025-11-06", "Reading FC", "Stevenage FC", 2, 0), rows)
        self.assertIn(("2025-08-01", "Reading FC", "Stevenage FC", 1, 0), rows)
        self.assertIn(("2026-01-10", "Reading FC", "Cardiff City", 3, 3), rows)
        self.assertIn(("2026-04-25", "Cardiff City", "Reading FC", 0, 1), rows)
        self.assertEqual(len(rows), 6 + 6 + 2)
        names = {r[1] for r in rows} | {r[2] for r in rows}
        self.assertEqual(names, {c for c, _ in CLUBS})

    def test_noise_before_the_break_refuses_it(self):
        rows, info = self.fill(noise_before=1, on=True)
        self.assertIn("disagree", info["refused"])
        self.assertNotIn("break", info)
        self.assertIn(("2025-11-06", "Reading FC", "Stevenage FC", 2, 0), rows)

    def test_mostly_right_after_is_not_a_break(self):
        rows, info = self.fill(n_after=10, wrong_after=3, on=True)
        self.assertIn("disagree", info["refused"])
        self.assertNotIn("break", info)

    def test_wrong_block_then_right_tail_names_the_break(self):
        # en.3 2025-26: rounds 15-23 wrong, rounds 24-31 right, so the share
        # read to the season's end fell under half (86 of about 184)
        rows, info = self.fill(n_after=10, wrong_after=4)
        b = info["break"]
        self.assertEqual((b["from"], b["to"]), ("2025-11-06", "2025-11-09"))
        self.assertEqual((b["after"], b["afterDisagree"], b["tail"]), (4, 4, 6))
        line = S.prior_fill_line("en.3", "2025-26", info)
        self.assertIn("4 of 4 from it to 2025-11-09 disagree, 6 after that agree", line)

    def test_wrong_block_then_right_tail_fills_when_on(self):
        rows, info = self.fill(n_after=10, wrong_after=4, on=True)
        self.assertIsNone(info["refused"])
        self.assertIn(("2025-11-06", "Reading FC", "Stevenage FC", 1, 0), rows)
        self.assertEqual(len(rows), 6 + 10 + 2)

    def test_a_short_wrong_block_in_a_right_tail_is_not_a_break(self):
        rows, info = self.fill(n_after=12, wrong_after=3, on=True)
        self.assertNotIn("break", info)

    def test_too_few_before_is_not_a_break(self):
        rows, info = self.fill(n_before=3, on=True)
        self.assertNotIn("break", info)

    def test_line_says_would_fill_from_the_break_on_trial(self):
        _, info = self.fill()
        line = S.prior_fill_line("en.3", "2025-26", info)
        self.assertIn("refused", line)
        self.assertIn("break 2025-11-06", line)
        self.assertIn("would take football-data from it", line)

    def test_line_says_filled_from_the_break_when_used(self):
        _, info = self.fill(on=True)
        line = S.prior_fill_line("en.3", "2025-26", info)
        self.assertNotIn("refused", line)
        self.assertIn("football-data from the break 2025-11-06", line)
        self.assertIn("(14 in all)", line)

    def test_on_since_13_dec(self):
        self.assertTrue(S.PRIOR_FILL_BREAK)


if __name__ == "__main__":
    unittest.main()
