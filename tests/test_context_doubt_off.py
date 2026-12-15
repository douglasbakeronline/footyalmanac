"""15 Dec 2026: the calls tripwire fired (54 doubts and avoids landed 80% v
the model's 79%), so a doubt is no longer Not for slips: CARD_CONTEXT_DOUBT
False, read by every slip the site builds, the page and the email. An avoid
still is. claude/context-doubt-off-2026-12-15.md. No network."""
import os, re, sys, unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import context_review as CX
import groupings as G
import mailer as M

DOUBT = {"verdict": "caution", "rule": 2, "reason": "striker out"}
AVOID = {"verdict": "against", "rule": 2, "reason": "rotation and absence"}
OLD = {"verdict": "caution"}
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class Live(unittest.TestCase):
    def test_the_switch_is_off(self):
        self.assertIs(G.CARD_CONTEXT_DOUBT, False)

    def test_off_slips_keeps_an_avoid_only(self):
        self.assertFalse(CX.off_slips(DOUBT))
        self.assertTrue(CX.off_slips(AVOID))
        self.assertFalse(CX.off_slips(OLD))
        with mock.patch.object(G, "CARD_CONTEXT_DOUBT", True):
            self.assertTrue(CX.off_slips(DOUBT))

    def test_the_card_takes_a_doubt_again(self):
        self.assertFalse(G.slips_fault({"context": DOUBT}))
        self.assertTrue(G.slips_fault({"context": AVOID}))


class Email(unittest.TestCase):
    def test_the_email_follows_the_builds_flag(self):
        self.assertFalse(M.cx_off_call(DOUBT, {"cxDoubt": False}))
        self.assertTrue(M.cx_off_call(AVOID, {"cxDoubt": False}))
        self.assertTrue(M.cx_off_call(DOUBT, {"cxDoubt": True}))
        self.assertTrue(M.cx_off_call(DOUBT, {}))     # a file from before the flag reads as it did


class Page(unittest.TestCase):
    def test_the_page_reads_cxdoubt(self):
        s = open(os.path.join(HERE, "index.html")).read()
        self.assertIn('function cxDoubtOff(){ const G = window.__GROUPINGS__; return !(G && G.cxDoubt === false); }', s)
        self.assertRegex(s, r'function cxOff\(c\)\{[^}]*k === "avoid" \|\| \(k === "doubt" && cxDoubtOff\(\)\)')

    def test_the_build_writes_the_flag(self):
        s = open(os.path.join(HERE, "groupings.py")).read()
        self.assertIn('"cxDoubt": CARD_CONTEXT_DOUBT', s)


class Review(unittest.TestCase):
    def test_the_review_reports_the_switch_made(self):
        import card_review_post as P
        t = lambda legs, landed, model: {"legs": legs, "landed": landed, "rate": landed / legs, "model": model, "fair": None, "zModel": 0.0}
        out = "\n".join(P.calls_section({"caution": t(45, 34, 0.80), "against": t(9, 9, 0.70)}))
        self.assertIn("acted on (15 Dec 2026)", out)
        self.assertNotIn("The next build session sets", out)


if __name__ == "__main__":
    unittest.main()
