"""A second source for the graded US sports and rugby (1 Dec 2026, #472):
sports_check.py matches each graded game to API-Sports' list of the date,
names the ones scored another way in periods/sports-check.json, and
tools/card_integrity.py raises one when it is a leg Douglas staked."""
import json, os, sys, tempfile, unittest
from datetime import datetime, timezone
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "tools"))
import sports_check as SC
import card_integrity as CI

NOW = datetime(2026, 12, 1, 9, 0, tzinfo=timezone.utc)


def graded(here, rows):
    json.dump({"graded": rows}, open(os.path.join(here, "sports-graded.json"), "w"))


def row(rid="1", sport="nba", home="Utah Jazz", away="Los Angeles Lakers", score=(123, 132), when="2026-11-30T21:00Z"):
    return {"id": rid, "sport": sport, "home": home, "away": away, "score": list(score), "when": when, "pick": away}


def bball(home="Utah Jazz", away="Los Angeles Lakers", h=123, a=132, st="FT", t="2026-11-30T21:00:00+00:00", gid=77):
    return {"id": gid, "date": t, "status": {"short": st}, "teams": {"home": {"name": home}, "away": {"name": away}},
            "scores": {"home": {"total": h}, "away": {"total": a}}}


def nfl(h=20, a=17, gid=88):
    # American football nests id, date and status under "game"
    return {"game": {"id": gid, "date": {"timestamp": int(datetime(2026, 11, 30, 18, 0, tzinfo=timezone.utc).timestamp())},
                     "status": {"short": "FT"}},
            "teams": {"home": {"name": "Kansas City Chiefs"}, "away": {"name": "Denver Broncos"}},
            "scores": {"home": {"total": h}, "away": {"total": a}}}


class Fetcher:
    def __init__(self, by_host): self.by_host, self.urls = by_host, []
    def __call__(self, url):
        self.urls.append(url)
        host = url.split("/")[2]
        return {"response": self.by_host.get(host, []), "errors": []}


class Build(unittest.TestCase):
    def run_once(self, here, fetch, log=None):
        cache = os.path.join(here, ".afcache")
        return SC.build(here, now=NOW, cache_dir=cache, fetch=fetch, log=log)

    def state(self, here):
        return json.load(open(os.path.join(here, "periods", SC.STATE)))

    def test_agree_and_not_asked_again(self):
        with tempfile.TemporaryDirectory() as here:
            graded(here, [row()])
            f = Fetcher({"v1.basketball.api-sports.io": [bball()]})
            self.assertEqual(self.run_once(here, f), (1, 1, 0))
            self.assertEqual(self.state(here)["agree"], {"1": "2026-11-30"})
            self.assertEqual(self.run_once(here, f), (0, 0, 0))
            self.assertEqual(len(f.urls), 1)
            self.assertIn("/games?date=2026-11-30", f.urls[0])

    def clear_cache(self, here):
        cache = os.path.join(here, ".afcache")
        for n in os.listdir(cache):
            if n.startswith("apisports2-"):
                os.remove(os.path.join(cache, n))

    def test_disagreement_named_then_dropped_on_regrade(self):
        with tempfile.TemporaryDirectory() as here:
            graded(here, [row(score=(0, 0))])
            log = []
            f = Fetcher({"v1.basketball.api-sports.io": [bball()]})
            self.assertEqual(self.run_once(here, f, log), (1, 0, 0))     # first read: a doubt
            e = self.state(here)["disagree"]["1"]
            self.assertEqual((e["graded"], e["as"], e["reads"]), ([0, 0], [123, 132], 1))
            self.assertTrue(any("to read again: 1" in l for l in log), log)
            self.assertEqual(SC.disagreements(here), {})
            self.clear_cache(here)
            log = []
            self.assertEqual(self.run_once(here, f, log), (1, 0, 1))     # second, fresh read confirms
            e = self.state(here)["disagree"]["1"]
            self.assertEqual((e["graded"], e["as"], e["asId"], e["sim"], e["reads"]), ([0, 0], [123, 132], 77, [1.0, 1.0], 2))
            self.assertTrue(any("graded 0-0, API-Sports 123-132" in l for l in log), log)
            self.assertIn(("2026-11-30", "Utah Jazz", "Los Angeles Lakers"), SC.disagreements(here))
            self.assertEqual(self.run_once(here, f), (0, 0, 0))          # confirmed: not asked again
            graded(here, [row()])                     # regraded
            self.run_once(here, Fetcher({}))
            self.assertEqual(self.state(here)["disagree"], {})

    def test_doubt_cleared_when_source_catches_up(self):
        # 14 Dec 2026: Racing 92 52-24 Gloucester read 52-22 by API-Sports
        with tempfile.TemporaryDirectory() as here:
            graded(here, [row("9", "rugby", "Racing 92", "Gloucester Rugby", (52, 24), "2026-11-30T17:30Z")])
            def rug(a):
                return {"id": 54289, "date": "2026-11-30T17:30:00+00:00", "status": {"short": "FT"},
                        "teams": {"home": {"name": "Racing 92"}, "away": {"name": "Gloucester"}},
                        "scores": {"home": 52, "away": a}}
            self.assertEqual(self.run_once(here, Fetcher({"v1.rugby.api-sports.io": [rug(22)]})), (1, 0, 0))
            stale = Fetcher({"v1.rugby.api-sports.io": [rug(24)]})
            self.assertEqual(self.run_once(here, stale), (1, 0, 0))        # cached list: not read again
            self.assertEqual(stale.urls, [])
            self.clear_cache(here)
            log = []
            self.assertEqual(self.run_once(here, stale, log), (1, 1, 0))
            st = self.state(here)
            self.assertEqual((st["disagree"], st["agree"]), ({}, {"9": "2026-11-30"}))
            self.assertTrue(any("now agree" in l for l in log), log)

    def test_old_entry_without_reads_stands(self):
        with tempfile.TemporaryDirectory() as here:
            graded(here, [row(score=(0, 0))])
            os.makedirs(os.path.join(here, "periods"))
            json.dump({"agree": {}, "missed": {}, "v": SC.MATCH_V, "disagree": {"1": {
                "sport": "nba", "date": "2026-11-30", "when": "2026-11-30T21:00Z", "home": "Utah Jazz",
                "away": "Los Angeles Lakers", "graded": [0, 0], "as": [123, 132]}}},
                open(os.path.join(here, "periods", SC.STATE), "w"))
            f = Fetcher({"v1.basketball.api-sports.io": [bball()]})
            self.assertEqual(self.run_once(here, f), (0, 0, 0))
            self.assertIn(("2026-11-30", "Utah Jazz", "Los Angeles Lakers"), SC.disagreements(here))

    def test_american_football_shape_and_swapped_sides(self):
        with tempfile.TemporaryDirectory() as here:
            graded(here, [row("2", "nfl", "Kansas City Chiefs", "Denver Broncos", (20, 17), "2026-11-30T18:00Z"),
                          row("3", "rugby", "Saracens", "Sale Sharks", (17, 21), "2026-11-30T15:00Z")])
            rugby = {"id": 5, "date": "2026-11-30T15:00:00+00:00", "status": {"short": "FT"},
                     "teams": {"home": {"name": "Sale Sharks"}, "away": {"name": "Saracens"}},
                     "scores": {"home": 21, "away": 17}}    # rugby scores are plain numbers, listed the other way
            f = Fetcher({"v1.american-football.api-sports.io": [nfl()], "v1.rugby.api-sports.io": [rugby]})
            self.assertEqual(self.run_once(here, f), (2, 2, 0))

    def test_cached_list_before_full_time_fetched_again(self):
        # 15 Dec 2026: five NBA games graded by ESPN were read "not finished"
        # at 04:03 UTC from a list cached at 02:50, before full time, with 0
        # calls; two such runs inside CACHE_TTL would have given them up.
        with tempfile.TemporaryDirectory() as here:
            graded(here, [row()])
            self.run_once(here, Fetcher({"v1.basketball.api-sports.io": [bball(st="Q4")]}))
            self.assertEqual(self.state(here)["missed"], {"1": 1})          # a fresh list: one try
            f = Fetcher({"v1.basketball.api-sports.io": [bball()]})
            self.assertEqual(self.run_once(here, f), (1, 1, 0))            # cached Q4: read again, agrees
            self.assertEqual(len(f.urls), 1)
            st = self.state(here)
            self.assertEqual((st["missed"], st["agree"]), ({}, {"1": "2026-11-30"}))

    def test_cached_list_before_full_time_not_a_try_without_calls(self):
        with tempfile.TemporaryDirectory() as here:
            graded(here, [row()])
            self.run_once(here, Fetcher({"v1.basketball.api-sports.io": [bball(st="Q4")]}))
            cache = os.path.join(here, ".afcache")
            json.dump({"day": NOW.astimezone(SC.G.ZoneInfo("Europe/London")).date().isoformat(),
                       "used": {"v1.basketball.api-sports.io": SC.G.AS_DAY}},
                      open(os.path.join(cache, "apisports-ledger.json"), "w"))
            for _ in range(3):                         # allowance spent: the cached list is all there is
                self.run_once(here, Fetcher({"v1.basketball.api-sports.io": [bball()]}))
            self.assertEqual(self.state(here)["missed"], {"1": 1})

    def test_unfinished_or_unmatched_tried_twice_then_left(self):
        with tempfile.TemporaryDirectory() as here:
            graded(here, [row()])
            f = Fetcher({"v1.basketball.api-sports.io": [bball(st="Q4")]})
            self.run_once(here, f)
            os.remove(os.path.join(here, ".afcache", "apisports2-basketball-results-2026-11-30.json"))
            self.run_once(here, f)
            self.assertEqual(self.state(here)["missed"], {"1": 2})
            self.assertEqual(self.run_once(here, f), (0, 0, 0))

    def test_far_start_not_matched(self):
        with tempfile.TemporaryDirectory() as here:
            graded(here, [row()])
            f = Fetcher({"v1.basketball.api-sports.io": [bball(t="2026-11-30T03:00:00+00:00", h=99, a=98)]})
            self.assertEqual(self.run_once(here, f), (1, 0, 0))

    def test_old_games_and_college_left_out(self):
        with tempfile.TemporaryDirectory() as here:
            graded(here, [row(when="2026-11-20T21:00Z"), row("9", sport="ncaab")])
            f = Fetcher({})
            self.assertEqual(self.run_once(here, f), (0, 0, 0))
            self.assertEqual(f.urls, [])

    def test_no_calls_without_key_or_on_a_push_build(self):
        with tempfile.TemporaryDirectory() as here:
            graded(here, [row()])
            old = {k: os.environ.pop(k, None) for k in ("API_FOOTBALL_KEY", "AF_FRUGAL")}
            try:
                log = []
                self.assertEqual(SC.build(here, now=NOW, log=log), (1, 0, 0))
                self.assertIn("no key", log[0])
                os.environ["API_FOOTBALL_KEY"] = "x"; os.environ["AF_FRUGAL"] = "1"
                log = []
                self.assertEqual(SC.build(here, now=NOW, log=log), (1, 0, 0))
                self.assertIn("push build", log[0])
            finally:
                for k, v in old.items():
                    os.environ.pop(k, None)
                    if v is not None: os.environ[k] = v


class Integrity(unittest.TestCase):
    def rec(self, sport="nba", name="Card 2x", date="2026-11-30"):
        return [{"date": date, "groups": [{"name": name, "legs": [
            {"event": "Utah Jazz v Los Angeles Lakers", "pick": "Los Angeles Lakers", "sport": sport,
             "status": "won", "when": "2026-11-30T21:00Z"}]}]}]

    def dis(self, sim=(1.0, 1.0)):
        return {("2026-11-30", "Utah Jazz", "Los Angeles Lakers"):
                {"sport": "nba", "graded": [123, 132], "as": [132, 123], "asId": 77, "sim": list(sim)}}

    def test_staked_sports_leg_raised(self):
        out = CI.result_disagrees(self.rec(), self.dis())
        self.assertEqual(len(out), 1)
        self.assertEqual((out[0]["graded"], out[0]["apiSports"], out[0]["asId"]), ("123-132", "132-123", 77))

    def test_merged_with_football(self):
        """7 Dec 2026: main() merged with dict(sports, **football), which raises
        TypeError on football's tuple keys, so whenever football had any
        disagreement the sports entries never reached the check."""
        football = {("2026-12-06", "FC Obermais", "Altavilla"): {"graded": [1, 0], "af": [0, 1], "sim": [1.0, 1.0]}}
        merged = CI.merge_disagreements(football, self.dis())
        self.assertEqual(len(merged), 2)
        out = CI.result_disagrees(self.rec(), merged)
        self.assertEqual([f["asId"] for f in out], [77])

    def test_football_wins_a_shared_key(self):
        key = ("2026-11-30", "Utah Jazz", "Los Angeles Lakers")
        merged = CI.merge_disagreements({key: {"graded": [1, 0]}}, self.dis())
        self.assertNotIn("sport", merged[key])

    def test_not_raised(self):
        self.assertEqual(CI.result_disagrees(self.rec(sport="nfl"), self.dis()), [])        # another sport's entry
        self.assertEqual(CI.result_disagrees(self.rec(name="Model 2x"), self.dis()), [])
        self.assertEqual(CI.result_disagrees(self.rec(), self.dis(sim=(1.0, 0.5))), [])
        self.assertEqual(CI.result_disagrees(self.rec(date="2026-11-29"), self.dis()), [])  # before the check began


class Spellings(unittest.TestCase):
    """6 Dec 2026: the matcher reads AS_SPELLINGS; an unmatched game is named
    with the games beside it; a state from the older matcher retries its misses."""
    def run_once(self, here, fetch, log=None):
        return SC.build(here, now=NOW, cache_dir=os.path.join(here, ".afcache"), fetch=fetch, log=log)

    def test_board_renames_match(self):
        with tempfile.TemporaryDirectory() as here:
            graded(here, [row("604076", "rugby", "Cardiff Blues", "Ulster", (21, 31), "2026-11-30T15:00Z"),
                          row("401910084", "nba", "LA Clippers", "Minnesota Timberwolves", (122, 124))])
            rugby = bball("Cardiff Rugby", "Ulster", 21, 31, t="2026-11-30T15:00:00+00:00", gid=5)
            f = Fetcher({"v1.rugby.api-sports.io": [rugby],
                         "v1.basketball.api-sports.io": [bball("Los Angeles Clippers", "Minnesota Timberwolves", 122, 124)]})
            self.assertEqual(self.run_once(here, f), (2, 2, 0))

    def test_unmatched_named_with_near_games(self):
        with tempfile.TemporaryDirectory() as here:
            graded(here, [row("9", "rugby", "Vannes", "Nowhere Town", (38, 22), "2026-11-30T15:35Z")])
            other = bball("RC Vannes", "Seaview Wanderers", 38, 22, t="2026-11-30T15:35:00+00:00", gid=6)
            log = []
            self.assertEqual(self.run_once(here, Fetcher({"v1.rugby.api-sports.io": [other]}), log), (1, 0, 0))
            line = next(l for l in log if "unmatched" in l)
            self.assertIn("rugby: Vannes v Nowhere Town 2026-11-30 (no game; near: RC Vannes v Seaview Wanderers 15:35)", line)
            self.assertEqual(SC.near_games(row(home="Nobody", away="Else"), [other]), [])

    def test_old_state_misses_retried(self):
        with tempfile.TemporaryDirectory() as here:
            graded(here, [row()])
            os.makedirs(os.path.join(here, "periods"))
            json.dump({"agree": {}, "missed": {"1": SC.MAX_TRIES}, "disagree": {}},
                      open(os.path.join(here, "periods", SC.STATE), "w"))
            f = Fetcher({"v1.basketball.api-sports.io": [bball()]})
            self.assertEqual(self.run_once(here, f), (1, 1, 0))
            st = json.load(open(os.path.join(here, "periods", SC.STATE)))
            self.assertEqual((st["v"], st["missed"]), (SC.MATCH_V, {}))
            json.dump(dict(st, missed={"2": SC.MAX_TRIES}), open(os.path.join(here, "periods", SC.STATE), "w"))
            graded(here, [row("2")])
            self.assertEqual(self.run_once(here, f), (0, 0, 0))        # same matcher: left alone


if __name__ == "__main__":
    unittest.main()
