"""A withdrawn Card group is named on the Bets tab whether or not another group
still stands that day (9 Dec 2026). The note had been drawn only in the empty
box, so 8 Dec's Card 2x (Boreham Wood, Southend, Birmingham City, shown from
5 Dec and withdrawn on 7 Dec) went unmentioned beside the day's other group,
though a reader may have backed it. Run in node on the page's own functions."""
import json, os, re, shutil, subprocess, unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = open(os.path.join(HERE, "index.html"), encoding="utf-8").read()


def fn(name):
    m = re.search(r"function %s\(" % name, SRC)
    i, depth = SRC.index("{", m.end()), 0
    for j in range(i, len(SRC)):
        depth += {"{": 1, "}": -1}.get(SRC[j], 0)
        if depth == 0:
            return SRC[m.start():j + 1]


STUBS = """
const ogEsc = s => String(s ?? "");
const ogAt = s => String(s);
const ogCard = g => `<article>${g.name}</article>`;
"""

GONE = {"at": "2026-12-07T20:39Z", "name": "Card 2x", "rank": "Day", "odds": 2.93, "first": "2026-12-05T00:58Z",
        "picks": ["Boreham Wood", "Southend", "Birmingham City"], "why": ["Birmingham City no longer clear of the rule"]}


@unittest.skipUnless(shutil.which("node"), "node not installed")
class WithdrawnBeside(unittest.TestCase):
    def run_js(self, day, gs):
        js = (STUBS + fn("cardWithdrawnHtml") + fn("cardGridHtml")
              + f"\nconsole.log(JSON.stringify(cardGridHtml({json.dumps(day)}, {json.dumps(gs)})));")
        return json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout)

    def test_named_beside_a_standing_group(self):
        html = self.run_js({"log": [GONE]}, [{"name": "Card 2x"}])
        self.assertIn("<article>Card 2x</article>", html)
        self.assertIn("Withdrawn before its first start", html)
        self.assertIn("Boreham Wood, Southend, Birmingham City", html)

    def test_nothing_withdrawn_nothing_added(self):
        html = self.run_js({"log": [dict(GONE, first=None)]}, [{"name": "Card 2x"}])
        self.assertNotIn("Withdrawn", html)

    def test_same_picks_named_once(self):
        again = dict(GONE, at="2026-12-08T07:09Z", first="2026-12-07T21:00Z")
        html = self.run_js({"log": [GONE, again]}, [{"name": "Card 2x"}])
        self.assertEqual(html.count("<li>"), 1)
        self.assertIn("2026-12-08T07:09Z", html)
        self.assertIn("a Card group", html)

    def test_both_branches_draw_it(self):
        self.assertIn("cardGridHtml(day, gs)", SRC)
        self.assertIn("cardShortText(day.cardShort)}${cardWithdrawnHtml(day)}", SRC)


if __name__ == "__main__":
    unittest.main()
