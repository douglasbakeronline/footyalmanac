"""A cup side is rated in the division it plays in this season (22 Dec 2026,
Douglas on Barnet v Leicester City: Leicester, relegated to League One, was
priced and shown on its Championship season alone). build.cup_division."""
import os, sys, unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import build as B
import engine as E


def table(*names, p=10):
    return {n: {"P": p} for n in names}


class CupDivision(unittest.TestCase):
    ok = staticmethod(lambda c: E.eligible_league(c, "efl.trophy"))

    def div(self, team, src, tables, prior=None):
        return B.cup_division(team, prior or team, src, tables, self.ok)

    def test_a_relegated_club_is_found_in_its_new_division(self):
        t = {"en.2": table("Derby County", "Watford"), "en.3": table("Leicester City", "Reading")}
        self.assertEqual(self.div("Leicester City", "en.2", t), "en.3")

    def test_a_promoted_club_is_found_in_its_new_division(self):
        t = {"en.4": table("Barnet"), "en.3": table("Bromley", "Reading")}
        self.assertEqual(self.div("Bromley", "en.4", t), "en.3")

    def test_a_club_that_stayed_stays(self):
        t = {"en.4": table("Barnet"), "en.3": table("Reading")}
        self.assertEqual(self.div("Barnet", "en.4", t), "en.4")

    def test_before_the_season_starts_nothing_moves(self):
        t = {"en.2": table("Derby County", p=0), "en.3": table("Leicester City")}
        self.assertEqual(self.div("Leicester City", "en.2", t), "en.2")
        self.assertEqual(self.div("Leicester City", "en.2", {"en.3": table("Leicester City")}), "en.2")

    def test_unclear_or_foreign_stays(self):
        two = {"en.2": table("Derby County"), "en.3": table("Leicester City"), "en.4": table("Leicester City")}
        self.assertEqual(self.div("Leicester City", "en.2", two), "en.2")
        abroad = {"en.2": table("Derby County"), "sco.1": table("Leicester City")}
        self.assertEqual(self.div("Leicester City", "en.2", abroad), "en.2")
        self.assertEqual(self.div("Leicester City", "en.2", {"en.2": table("Derby County")}), "en.2")


if __name__ == "__main__":
    unittest.main()
