"""groupings.pool_rows (13 Nov 2026): one pool row a fixture. A fixture the
source moves to another day keeps the row of its latest placement; a rematch
(different ids, or starts more than POOL_MOVE_DAYS apart) stays two rows.
Synthetic pool files; nothing is fitted."""
import gzip, json, os, sys, tempfile, unittest
from unittest import mock
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "tools"))
import groupings as G
import card_funnel as CF


def row(day, hour="19:00", first="2026-11-10T01:00:00Z", sport="nba", event="Knicks v Pacers", pick="Knicks", **kw):
    r = {"sport": sport, "event": event, "pick": pick, "when": f"{day}T{hour}:00Z", "date": day, "firstAt": first,
         "pModel": 0.75, "pTested": 0.75, "hit": 0.8, "p": 0.75, "est": True, "comp": "NBA"}
    r.update(kw)
    return r


def pool(by_day):
    d = tempfile.mkdtemp()
    for day, legs in by_day.items():
        with gzip.open(os.path.join(d, f"pool-{day}.json.gz"), "wt", encoding="utf-8") as f:
            json.dump({"date": day, "legs": legs}, f)
    return d


class PoolRows(unittest.TestCase):
    def test_moved_later_keeps_new_day(self):
        # tennis placed a day early, then on its real day
        d = pool({"2026-11-02": [row("2026-11-02", first="2026-11-01T00:00:00Z")],
                  "2026-11-03": [row("2026-11-03", first="2026-11-02T00:00:00Z", est=False, odds=1.4, fair=0.69)]})
        out = G.pool_rows(d)
        self.assertEqual([x[0] for x in out], ["2026-11-03"])
        self.assertFalse(out[0][1]["est"])

    def test_moved_earlier_keeps_new_day(self):
        # Drina Zvornik: first on 14 Nov, then the source moved it to 13 Nov
        d = pool({"2026-11-13": [row("2026-11-13", "12:00", first="2026-11-12T22:38:18Z")],
                  "2026-11-14": [row("2026-11-14", "12:00", first="2026-11-10T22:11:40Z")]})
        self.assertEqual([x[0] for x in G.pool_rows(d)], ["2026-11-13"])

    def test_different_ids_are_two_fixtures(self):
        d = pool({"2026-11-12": [row("2026-11-12", id="1")], "2026-11-13": [row("2026-11-13", id="2")]})
        self.assertEqual(len(G.pool_rows(d)), 2)

    def test_same_id_is_one_fixture(self):
        d = pool({"2026-11-11": [row("2026-11-11", id="7", first="2026-11-09T00:00:00Z")],
                  "2026-11-12": [row("2026-11-12", id="7", first="2026-11-10T00:00:00Z")],
                  "2026-11-13": [row("2026-11-13", id="7", first="2026-11-11T00:00:00Z")]})
        self.assertEqual([x[0] for x in G.pool_rows(d)], ["2026-11-13"])

    def test_far_apart_is_a_rematch(self):
        d = pool({"2026-11-04": [row("2026-11-04")], "2026-11-15": [row("2026-11-15", first="2026-11-12T00:00:00Z")]})
        self.assertEqual(len(G.pool_rows(d)), 2)

    def test_other_picks_untouched(self):
        d = pool({"2026-11-12": [row("2026-11-12"), row("2026-11-12", event="Nets v Heat", pick="Heat")]})
        self.assertEqual(len(G.pool_rows(d)), 2)

    def test_missing_dir(self):
        self.assertEqual(G.pool_rows(os.path.join(tempfile.mkdtemp(), "none")), [])

    def test_funnel_reads_the_moved_row(self):
        # the funnel's old (event, pick) dedup kept the first, stale, unpriced row
        with mock.patch.object(G, "CARD_MODEL_RULE", True), mock.patch.object(G, "CARD_RULE", 11):
            d = pool({"2026-11-12": [row("2026-11-12", first="2026-11-10T00:00:00Z")],
                      "2026-11-13": [row("2026-11-13", first="2026-11-11T00:00:00Z", est=False, odds=1.40, best=1.42,
                                         fair=0.69, margin=1.04, opp=3.0)]})
            by, unpriced = CF.pool_days("2026-11-10", None, pool_dir=d)
        self.assertEqual(sum(len(v) for v in by.values()), 1)
        self.assertEqual(sum(unpriced.values()), 0)


if __name__ == "__main__":
    unittest.main()


class SeriesOver(unittest.TestCase):
    """4 Dec 2026: a best-of-three game 3 the build dropped once the series
    ended 2-0 (build.decided_series, current/series-over.json) stays in the
    pool files written before; pool_rows leaves it out, as daylist.pinned does
    (claude/pool-series-over-2026-12-04.md)."""
    def game3(self, **kw):
        return row("2026-12-03", "01:00", sport="football", event="Nashville v FC Cincinnati", pick="Nashville",
                   home="Nashville", away="FC Cincinnati", code="us.1", comp="Major League Soccer", **kw)

    def test_dropped_game3_left_out(self):
        d = pool({"2026-12-03": [self.game3(), row("2026-12-03")]})
        out = G.pool_rows(d, over={"f|us.1|2026-12-03|Nashville|FC Cincinnati"})
        self.assertEqual([x[1]["sport"] for x in out], ["nba"])

    def test_other_date_or_order_kept(self):
        d = pool({"2026-12-03": [self.game3()]})
        self.assertEqual(len(G.pool_rows(d, over={"f|us.1|2026-12-04|Nashville|FC Cincinnati"})), 1)
        self.assertEqual(len(G.pool_rows(d, over={"f|us.1|2026-12-03|FC Cincinnati|Nashville"})), 1)

    def test_default_reads_current_file(self):
        d = pool({"2026-12-03": [self.game3()]})
        with mock.patch.object(G, "series_over", return_value={"f|us.1|2026-12-03|Nashville|FC Cincinnati"}):
            self.assertEqual(G.pool_rows(d), [])
        self.assertEqual(G.series_over(os.path.join(tempfile.mkdtemp(), "none.json")), set())


class PriceCarried(unittest.TestCase):
    """6 Dec 2026: a moved fixture whose latest copy holds only the model's
    estimate takes the real price an earlier copy of it holds (Pigossi v
    Maria, a staked Card leg on 2 Dec, played 3 Dec: the 3 Dec copy was an
    estimate, so the replay dropped the leg as "estimate only")."""
    SPORT = dict(sport="tennis", event="Laura Pigossi v Tatjana Maria", pick="Tatjana Maria", id="186914")
    PRICED = {"odds": 1.25, "best": 1.25, "fair": 0.7633, "src": "Pinnacle (PinnWire)",
              "pricedAt": "2026-12-02T08:55:11Z", "opp": 4.0}

    def test_estimate_copy_takes_earlier_price(self):
        d = pool({"2026-12-02": [row("2026-12-02", "17:00", first="2026-12-01T20:52:11Z", priced=dict(self.PRICED),
                                     lastOdds=1.28, lastBest=1.28, lastFair=0.7481, lastAt="2026-12-02T16:48:24Z",
                                     **self.SPORT)],
                  "2026-12-03": [row("2026-12-03", "16:30", first="2026-12-03T00:45:10Z", **self.SPORT)]})
        out = G.pool_rows(d)
        self.assertEqual([x[0] for x in out], ["2026-12-03"])        # still the latest placement
        r = out[0][1]
        self.assertEqual(r["when"], "2026-12-03T16:30:00Z")
        self.assertEqual(r["priced"]["odds"], 1.25)
        self.assertEqual(r["priced"]["pricedFrom"], "2026-12-02")
        self.assertEqual((r["lastOdds"], r["lastFair"]), (1.28, 0.7481))
        import card_replay as CR
        self.assertEqual(CR.pool_market(r)["odds"], 1.25)
        self.assertEqual(CR.pool_market(r, closing=True)["odds"], 1.28)

    def test_top_level_price_carried_as_block(self):
        d = pool({"2026-12-02": [row("2026-12-02", first="2026-12-01T00:00:00Z", est=False, odds=1.4, best=1.42,
                                     fair=0.69, opp=3.1, **self.SPORT)],
                  "2026-12-03": [row("2026-12-03", first="2026-12-02T00:00:00Z", **self.SPORT)]})
        r = G.pool_rows(d)[0][1]
        self.assertTrue(r["est"])
        self.assertEqual((r["priced"]["odds"], r["priced"]["fair"], r["priced"]["opp"]), (1.4, 0.69, 3.1))

    def test_own_price_and_own_last_kept(self):
        d = pool({"2026-12-02": [row("2026-12-02", first="2026-12-01T00:00:00Z", priced=dict(self.PRICED),
                                     lastOdds=1.3, **self.SPORT)],
                  "2026-12-03": [row("2026-12-03", first="2026-12-02T00:00:00Z", est=False, odds=1.2, fair=0.8,
                                     lastOdds=1.22, **self.SPORT)]})
        r = G.pool_rows(d)[0][1]
        self.assertNotIn("priced", r)
        self.assertEqual((r["odds"], r["lastOdds"]), (1.2, 1.22))

    def test_no_priced_copy_stays_estimate(self):
        d = pool({"2026-12-02": [row("2026-12-02", first="2026-12-01T00:00:00Z", **self.SPORT)],
                  "2026-12-03": [row("2026-12-03", first="2026-12-02T00:00:00Z", **self.SPORT)]})
        r = G.pool_rows(d)[0][1]
        self.assertNotIn("priced", r)

    def test_rematch_never_lends_a_price(self):
        d = pool({"2026-11-20": [row("2026-11-20", priced=dict(self.PRICED), sport="nba")],
                  "2026-12-03": [row("2026-12-03", first="2026-12-02T00:00:00Z", sport="nba")]})
        self.assertTrue(all("priced" not in r or r["date"] == "2026-11-20" for _, r in G.pool_rows(d)))
