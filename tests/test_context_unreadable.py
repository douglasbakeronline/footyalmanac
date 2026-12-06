"""6 Dec 2026 (claude/context-unreadable-replies-2026-12-06.md): the first live
build under the committed-call rubric could not read three of its five
replies, and would have paid for each again on every build. The parser reads
the last verdict in the text whatever is written round it, the log says why a
reply failed, and a failed read is not asked again until the pick's next read
window. No network."""
import json, os, sys, tempfile, unittest
from datetime import datetime, timedelta, timezone
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import context_review as CX

KO = datetime(2026, 12, 5, 19, 45, tzinfo=timezone.utc)
MORNING = datetime(2026, 12, 5, 7, 40, tzinfo=timezone.utc)      # 12 hours out: a first read, before the 8-hour window
NOON = datetime(2026, 12, 5, 12, 0, tzinfo=timezone.utc)         # inside it
SRC = [{"title": "Preview", "url": "https://example.com/preview"}]
BANKER = {"call": "banker", "flags": [], "reason": "nothing found against them", "sources": SRC}
DOUBT = {"call": "doubt", "flags": ["absence"], "reason": "the first-choice striker is out", "sources": SRC}


def text_reply(text, stop="end_turn"):
    return {"stop_reason": stop, "content": [{"type": "server_tool_use", "name": "web_search"}, {"type": "text", "text": text}]}


def leg(pick="Kansas Jayhawks", **kw):
    return dict({"sport": "ncaab", "event": f"{pick} v Missouri", "pick": pick, "home": pick, "away": "Missouri",
                 "comp": "NCAA", "when": KO.strftime("%Y-%m-%dT%H:%M:%SZ"), "date": KO.date().isoformat(),
                 "odds": 1.25, "pModel": 0.84, "list": True}, **kw)


class Parse(unittest.TestCase):
    def test_working_written_out_before_the_json(self):
        text = "Flags checked {absence: no, rotation: no}. Searches: {2}.\n\n" + json.dumps(DOUBT)
        v = CX.parse(text_reply(text))
        self.assertEqual((v["call"], v["flags"]), ("doubt", ["absence"]))

    def test_a_code_fence_and_text_after(self):
        v = CX.parse(text_reply("```json\n" + json.dumps(BANKER, indent=2) + "\n```\nLet me know if {more} is needed."))
        self.assertEqual(v["call"], "banker")

    def test_the_last_verdict_in_the_text_is_the_answer(self):
        v = CX.parse(text_reply("First thought: " + json.dumps(BANKER) + "\nOn reflection: " + json.dumps(DOUBT)))
        self.assertEqual(v["call"], "doubt")

    def test_a_json_object_that_is_not_a_verdict_is_passed_over(self):
        v = CX.parse(text_reply(json.dumps({"query": "Kansas injuries"}) + "\n" + json.dumps(BANKER)))
        self.assertEqual(v["call"], "banker")
        self.assertIsNone(CX.parse(text_reply(json.dumps({"query": "Kansas injuries"}))))

    def test_a_reply_cut_off_is_none_and_the_log_says_why(self):
        cut = text_reply("Checking each flag in turn...\n" + json.dumps(DOUBT)[:60], stop="max_tokens")
        self.assertIsNone(CX.parse(cut))
        why = CX.why_unread(cut)
        self.assertIn("stop max_tokens", why); self.assertIn("JSON cut off or not a verdict", why)
        self.assertIn("no JSON object", CX.why_unread(text_reply("I could not decide.")))
        self.assertIn("no text", CX.why_unread({"stop_reason": "pause_turn", "content": []}))
        self.assertIn("no text", CX.why_unread(None))

    def test_the_reply_has_room_and_the_prompt_asks_for_no_working(self):
        self.assertGreaterEqual(CX.MAX_TOKENS, 2500)
        p = CX.prompt(leg())
        self.assertIn("do not write out your working", p)
        self.assertIn("no text before it, none after it", p)


class NotPaidForTwice(unittest.TestCase):
    def review(self, l, now, post):
        rep = {}
        return CX.review([l], now, rep, post=post), rep

    def test_a_first_read_that_cannot_be_read_waits_for_the_next_window(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(CX, "ARCHIVE", d):
            bodies = []
            def post(body):
                bodies.append(body)
                return text_reply("I looked into it and here is my reasoning...", stop="max_tokens") if len(bodies) == 1 else text_reply(json.dumps(DOUBT))
            l = leg(); n, rep = self.review(l, MORNING, post)
            self.assertEqual(n, 1)
            self.assertEqual(bodies[0]["max_tokens"], CX.MAX_TOKENS)
            self.assertEqual((l["context"]["verdict"], l["context"]["err"], l["context"]["rule"]), (CX.UNREAD, "unreadable", CX.RULE))
            self.assertFalse(CX.off_slips(l["context"]))                      # a miss marks nothing
            self.assertIsNone(CX.call_of(l["context"]))
            self.assertIn("unreadable reply for Kansas Jayhawks (", rep["errors"][0])
            self.assertIn("stop max_tokens", rep["errors"][0])
            day = MORNING.date().isoformat()
            self.assertAlmostEqual(CX.ledger_load()[day], CX.COST[("list", False)])   # it was paid for, and counted
            # the next build, an hour on: not asked again
            l = leg(); self.assertEqual(self.review(l, MORNING + timedelta(hours=1), post)[0], 0)
            self.assertEqual(l["context"]["err"], "unreadable")
            # inside the 8-hour window: one more try, as a first read, and it lands
            l = leg(); self.assertEqual(self.review(l, NOON, post)[0], 1)
            self.assertEqual((l["context"]["call"], l["context"]["reads"]), ("doubt", 1))
            self.assertNotIn("err", l["context"])
            self.assertNotIn("An earlier check of this pick", bodies[1]["messages"][0]["content"])

    def test_a_refresh_that_cannot_be_read_leaves_the_earlier_call_and_is_not_repeated(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(CX, "ARCHIVE", d):
            n = []
            def post(body):
                n.append(1)
                return text_reply(json.dumps(DOUBT)) if len(n) == 1 else text_reply("{broken", stop="max_tokens")
            self.review(leg(), MORNING, post)
            l = leg(); calls, rep = self.review(l, NOON, post)
            self.assertEqual(calls, 1)
            self.assertEqual((l["context"]["call"], l["context"]["reason"], l["context"]["reads"]), ("doubt", DOUBT["reason"], 1))
            self.assertTrue(CX.off_slips(l["context"]))                       # the doubt stands
            self.assertNotIn("err", l["context"])
            self.assertEqual(l["context"]["at"], NOON.strftime("%Y-%m-%dT%H:%M:%SZ"))
            l = leg(); self.assertEqual(self.review(l, NOON + timedelta(hours=1), post)[0], 0)


if __name__ == "__main__":
    unittest.main()
