"""Live scores on started Daily List picks (10 Nov 2026): the page reads
ESPN's public scoreboard for each started pick. These tests check the
pinned item carries its ESPN feed and, where node is available, that the
page's parser and the ahead / behind read work on an ESPN-shaped payload."""
import json, os, re, shutil, subprocess, sys, unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import daylist


class PinnedFeed(unittest.TestCase):
    def test_sport_item_keeps_the_feed(self):
        g = {"id": "401", "when": "2026-11-10T00:30Z", "home": "A", "away": "B", "pick": "A",
             "confidence": 0.9, "feed": "basketball/mens-college-basketball", "sport": "ncaab"}
        self.assertEqual(daylist.sport_item(g)["feed"], "basketball/mens-college-basketball")


def page_functions():
    src = open(os.path.join(HERE, "index.html"), encoding="utf-8").read()
    start = src.index("function parseTennis(ev, out){")
    end = src.index("function livePaint(el, g){")
    return src[start:end]


@unittest.skipUnless(shutil.which("node"), "node not installed")
class PageParser(unittest.TestCase):
    def run_js(self, payload, picks):
        js = page_functions() + f"""
const s = parseScoreboard({json.dumps(payload)});
const picks = {json.dumps(picks)};
console.log(JSON.stringify({{s, reads: picks.map(g => liveRead(g, s[String(g.id)]))}}));
"""
        out = subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout
        return json.loads(out)

    def event(self, eid, state, hs, as_, done=False, detail="2nd 10:00"):
        return {"id": eid, "competitions": [{"status": {"type": {"state": state, "completed": done, "shortDetail": detail}},
                "competitors": [{"homeAway": "home", "score": str(hs), "team": {"displayName": "Home U"}},
                                {"homeAway": "away", "score": str(as_), "team": {"displayName": "Away U"}}]}]}

    def test_reads_ahead_behind_final_and_pre(self):
        payload = {"events": [self.event(1, "in", 40, 30), self.event(2, "in", 40, 30),
                              self.event(3, "post", 60, 70, done=True, detail="Final"), self.event(4, "pre", 0, 0)]}
        r = self.run_js(payload, [{"id": 1, "side": "h"}, {"id": 2, "side": "a"}, {"id": 3, "side": "a"},
                                  {"id": 4, "side": "h"}, {"id": 5, "side": "h"}])
        self.assertEqual(r["s"]["1"]["home"], {"name": "Home U", "score": 40})
        lead = [x and [x["lead"], x["final"], x["score"]] for x in r["reads"]]
        self.assertEqual(lead, [["ahead", False, "40–30"], ["behind", False, "40–30"], ["ahead", True, "60–70"], None, None])

    def test_sides_listed_the_other_way_round_follow_the_names(self):
        # 21 Dec 2026: Kent State won 63-56 at Omaha; ESPN filed Omaha as home,
        # the row had Kent State first, and the page read "56-63 Lost"
        def ev(eid, state, hs, as_, done=False):
            return {"id": eid, "competitions": [{"status": {"type": {"state": state, "completed": done, "shortDetail": "Final"}},
                    "competitors": [{"homeAway": "home", "score": str(hs), "team": {"displayName": "Omaha Mavericks"}},
                                    {"homeAway": "away", "score": str(as_), "team": {"displayName": "Kent State Golden Flashes"}}]}]}
        payload = {"events": [ev(1, "post", 56, 63, done=True), ev(2, "in", 40, 30), ev(3, "post", 56, 63, done=True)]}
        row = {"home": "Kent State Golden Flashes", "away": "Omaha Mavericks"}
        r = self.run_js(payload, [{"id": 1, "side": "h", **row}, {"id": 2, "side": "h", **row}, {"id": 3, "side": "a", **row}])
        lead = [[x["lead"], x["final"], x["score"]] for x in r["reads"]]
        self.assertEqual(lead, [["ahead", True, "63–56"], ["behind", False, "30–40"], ["behind", True, "63–56"]])

    def test_tennis_sets_in_row_order_and_who_leads(self):
        def comp(cid, a, b, state, win=False, flip=False):
            cs = [{"athlete": {"displayName": "Ana Home"}, "linescores": [{"value": v} for v in a], "winner": win},
                  {"athlete": {"displayName": "Bea Away"}, "linescores": [{"value": v} for v in b], "winner": False}]
            return {"id": cid, "status": {"type": {"state": state, "completed": state == "post", "shortDetail": "x"}},
                    "competitors": cs[::-1] if flip else cs}
        payload = {"events": [{"id": "t", "groupings": [{"competitions": [
            comp("1", [6, 3], [4, 5], "in"), comp("2", [4, 6, 2], [6, 3, 1], "in", flip=True),
            comp("3", [6, 6], [2, 3], "post", win=True), comp("4", [], [], "pre")]}]}]}
        g = lambda i, side: {"id": i, "side": side, "home": "Ana Home", "away": "Bea Away"}
        r = self.run_js(payload, [g("1", "a"), g("2", "h"), g("3", "h"), g("4", "h")])
        lead = [x and [x["lead"], x["final"], x["score"]] for x in r["reads"]]
        self.assertEqual(lead, [["behind", False, "6–4 3–5"], ["ahead", False, "4–6 6–3 2–1"],
                                ["ahead", True, "6–2 6–3"], None])

    def test_ignores_malformed_events(self):
        r = self.run_js({"events": [{"id": 9, "competitions": [{"competitors": []}]}]}, [{"id": 9, "side": "h"}])
        self.assertEqual(r["s"], {}); self.assertEqual(r["reads"], [None])


if __name__ == "__main__":
    unittest.main()
