"""The Elo sports' 30 Nov 2026 additions (claude/model-improvements-2026-11-30.md):

- `oppMix`: the summer pull goes towards the mean rating of the sides a team
  played last season, not towards 1500. Without the key nothing changes.
- `hfaPool`: a pool's own home advantage, never applied at a neutral venue.
- `sport_extras`: what `--tune` writes into each sport's params, and the live
  `sports.json` carrying it."""
import json
import os
import unittest

import sports

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = {"k": 32, "hfa": 100, "regress": 0.5, "mov": 0}


def game(when, h, a, hs, as_, pool="p", neutral=False):
    return {"pool": pool, "h": h, "a": a, "when": when, "hs": hs, "as": as_, "neutral": neutral}


def season(elo, team, opps, month="01"):
    """`team` at home to each opponent in turn, one a day, each a draw so only the pre-set ratings matter."""
    for i, o in enumerate(opps, 1):
        elo.update(game(f"2025-{month}-{i:02d}", team, o, 50, 50))


class SummerPull(unittest.TestCase):
    def after_summer(self, p, team_rating, opp_rating, n=6):
        elo = sports.Elo({**p, "k": 0})          # k 0: ratings stay where they are set
        elo.r[("p", "T")] = [team_rating, "2024-12-31", 20]
        opps = []
        for i in range(n):
            elo.r[("p", f"O{i}")] = [opp_rating, "2024-12-31", 20]
            opps.append(f"O{i}")
        season(elo, "T", opps)
        return elo.get("p", "T", "2025-11-01")[0]

    def test_no_key_pulls_to_1500(self):
        self.assertAlmostEqual(self.after_summer(BASE, 1700, 1650), 1600.0)

    def test_pull_goes_to_the_opponents_level(self):
        # strong side in a strong league: half way to 1650, not half way to 1500
        self.assertAlmostEqual(self.after_summer({**BASE, "oppMix": 1.0}, 1700, 1650), 1675.0)
        # weak side in a weak league: half way to 1350
        self.assertAlmostEqual(self.after_summer({**BASE, "oppMix": 1.0}, 1300, 1350), 1325.0)

    def test_mix_scales_the_target(self):
        # mix 0.5: the target is half way between 1500 and the opponents' 1650
        self.assertAlmostEqual(self.after_summer({**BASE, "oppMix": 0.5}, 1700, 1650), (1700 + 1575) / 2)

    def test_too_few_games_pulls_to_1500(self):
        n = sports.OPP_MIN_GAMES - 1
        self.assertAlmostEqual(self.after_summer({**BASE, "oppMix": 1.0}, 1700, 1650, n=n), 1600.0)

    def test_pulled_once_and_tally_reset(self):
        elo = sports.Elo({**BASE, "k": 0, "oppMix": 1.0})
        elo.r[("p", "T")] = [1700.0, "2024-12-31", 20]
        for i in range(6):
            elo.r[("p", f"O{i}")] = [1650.0, "2024-12-31", 20]
        season(elo, "T", [f"O{i}" for i in range(6)])
        first = elo.get("p", "T", "2025-11-01")[0]
        self.assertEqual(elo.opp[("p", "T")], [0.0, 0])
        self.assertEqual(elo.get("p", "T", "2025-11-02")[0], first)   # predict() asks again: no second pull

    def test_no_key_keeps_every_number(self):
        """A sport without the key replays exactly as before: same quotes, no tally kept."""
        gs = [game(f"2025-0{m}-{d:02d}", f"T{d % 5}", f"T{(d + 1 + m) % 5}", 60 + d, 58 + (d * m) % 7)
              for m in (1, 2) for d in range(1, 15) if d % 5 != (d + 1 + m) % 5]
        gs += [game("2025-11-03", "T0", "T1", 70, 60), game("2025-11-04", "T2", "T3", 61, 66)]
        plain = sports.replay(gs, BASE)
        quotes = [round(ph, 9) for _, ph, _ in plain[1]]
        again = [round(ph, 9) for _, ph, _ in sports.replay(gs, dict(BASE))[1]]
        self.assertEqual(quotes, again)
        self.assertTrue(all(v == [0.0, 0] for v in plain[0].opp.values()))
        mixed = [round(ph, 9) for _, ph, _ in sports.replay(gs, {**BASE, "oppMix": 1.0})[1]]
        self.assertEqual(quotes[:-2], mixed[:-2])       # the same until the first summer
        self.assertNotEqual(quotes[-2:], mixed[-2:])


class HomeAdvantageByPool(unittest.TestCase):
    P = {**BASE, "hfaPool": {"club": 150}}

    def quote(self, p, pool, neutral=False):
        return sports.Elo(p).predict(game("2025-10-01", "A", "B", 0, 0, pool=pool, neutral=neutral))[0]

    def test_pool_takes_its_own(self):
        self.assertAlmostEqual(self.quote(self.P, "club"), sports.p_home(1500, 1500, 150, False))
        self.assertGreater(self.quote(self.P, "club"), self.quote(BASE, "club"))

    def test_other_pools_keep_the_sports_number(self):
        self.assertEqual(self.quote(self.P, "intl"), self.quote(BASE, "intl"))

    def test_never_at_a_neutral_venue(self):
        self.assertAlmostEqual(self.quote(self.P, "club", neutral=True), 0.5)

    def test_hfa_of(self):
        self.assertEqual(sports.hfa_of(self.P, "club"), 150)
        self.assertEqual(sports.hfa_of(self.P, "sr"), 100)
        self.assertEqual(sports.hfa_of(BASE, "club"), 100)


class Registered(unittest.TestCase):
    def test_extras(self):
        self.assertEqual(sports.sport_extras("ncaab"), {"earlyK": 1.5, "earlyN": 6, "oppMix": 1.0})
        self.assertEqual(sports.sport_extras("cfb"),
                         {"earlyK": 1.5, "earlyN": 4, "oppMix": 1.0, "points": sports.POINTS["cfb"]})
        self.assertEqual(sports.sport_extras("rugby"), {"earlyK": 2.0, "earlyN": 6, "hfaPool": {"club": 150}})
        for s in ("nfl", "nba", "mlb"):
            self.assertEqual(sports.sport_extras(s), {})

    def test_extras_are_copies(self):
        sports.sport_extras("rugby")["hfaPool"]["club"] = 0
        self.assertEqual(sports.HFA_POOL["rugby"]["club"], 150)

    def test_live_params_carry_them(self):
        """sports.json is written by --tune; a constant changed here without a refit leaves the page on the old model."""
        with open(os.path.join(ROOT, "sports.json")) as f:
            live = json.load(f)
        for s in ("ncaab", "cfb", "rugby"):
            for k, v in sports.sport_extras(s).items():
                self.assertEqual(live[s]["params"].get(k), v, f"{s} {k}: run sports.py --tune --only {s}")
        for s in ("nfl", "nba", "mlb"):
            if s in live:
                for k in ("oppMix", "hfaPool", "earlyK"):
                    self.assertNotIn(k, live[s]["params"])


if __name__ == "__main__":
    unittest.main()
