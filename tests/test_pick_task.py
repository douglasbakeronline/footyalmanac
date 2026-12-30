"""Regression tests for the office sprint's task picker (agents/pick_task.py).

    python3 -m unittest tests.test_pick_task -v

Standard library only, no network: the HQ backlog is read from a temporary file.
"""
import json, os, subprocess, sys, tempfile, unittest
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "agents"))
import pick_task as T


def backlog_file(tasks, age_h=1):
    made = (datetime.now(timezone.utc) - timedelta(hours=age_h)).isoformat(timespec="minutes")
    f = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False)
    json.dump({"generated": made, "tasks": tasks}, f); f.close()
    return "file://" + f.name


class TestHQBacklog(unittest.TestCase):
    def tearDown(self): T.HQ_BACKLOG = os.environ.get("HQ_BACKLOG", T.HQ_BACKLOG)

    def test_reads_valid_tasks(self):
        T.HQ_BACKLOG = backlog_file([{"key": "hq-list-cfb", "owner": "sports", "title": "CFB", "brief": "b"}])
        got = T.hq_backlog()
        self.assertEqual([c[0] for c in got], ["hq-list-cfb"]); self.assertEqual(got[0][1], "sports")

    def test_drops_unknown_owner_and_foreign_keys(self):
        T.HQ_BACKLOG = backlog_file([{"key": "hq-x", "owner": "nobody", "title": "t", "brief": "b"},
                                     {"key": "build-failure", "owner": "engineer", "title": "t", "brief": "b"}])
        self.assertEqual(T.hq_backlog(), [])

    def test_key_with_a_space_makes_a_valid_branch(self):
        # 22 to 30 Dec 2026: this key failed nine sprints with "not a valid branch name"
        T.HQ_BACKLOG = backlog_file([{"key": "hq-band-groups-card 2x", "owner": "accas", "title": "t", "brief": "b"}])
        key = T.hq_backlog()[0][0]
        self.assertEqual(key, "hq-band-groups-card-2x")
        self.assertEqual(T.branch_objectives([{"headRefName": f"office-agent/2026-12-30-{key}"}]), {key})
        self.assertIsNone(T.agent_pick("accas", [(key, "accas", "t", "b")], {key, T.STANDING["accas"][0]})[1])

    def test_safe_key_is_always_a_valid_ref(self):
        for raw in ("hq-a b", "hq-a..b", "hq-a~b^c:d?e*f[g", "hq-a.lock", "hq-a.", 'hq-a"$(x)`', "hq-a@{b"):
            ref = f"office-agent/2026-12-30-{T.safe_key(raw)}"
            self.assertEqual(subprocess.run(["git", "check-ref-format", "--branch", ref], capture_output=True).returncode, 0, ref)
        for ok in ("hq-card-price-1.3", "hq-league-en.7sc", "hq-league-af.387"):
            self.assertEqual(T.safe_key(ok), ok)

    def test_stale_backlog_is_ignored(self):
        T.HQ_BACKLOG = backlog_file([{"key": "hq-a", "owner": "calib", "title": "t", "brief": "b"}], age_h=72)
        self.assertEqual(T.hq_backlog(), [])

    def test_missing_backlog_is_ignored(self):
        T.HQ_BACKLOG = "file:///nonexistent/backlog.json"
        self.assertEqual(T.hq_backlog(), [])


class TestAgentPick(unittest.TestCase):
    CANDS = [("hq-a", "sports", "A", "a"), ("hq-b", "sports", "B", "b"), ("hq-c", "calib", "C", "c")]

    def test_first_free_task_in_order(self):
        self.assertEqual(T.agent_pick("sports", self.CANDS, set())[1][0], "hq-a")
        self.assertEqual(T.agent_pick("sports", self.CANDS, {"hq-a"})[1][0], "hq-b")

    def test_standing_task_ranks_after_live_work(self):
        i, c = T.agent_pick("engineer", self.CANDS, set())
        self.assertEqual(c[0], T.STANDING["engineer"][0]); self.assertGreaterEqual(i, len(self.CANDS))

    def test_nothing_free(self):
        self.assertEqual(T.agent_pick("engineer", [], {T.STANDING["engineer"][0]}), (None, None))


class TestSprintAgents(unittest.TestCase):
    def test_desk_always_gets_a_place(self):
        cands = [(f"hq-{i}", ag, "t", "b") for i, ag in enumerate(["sports", "curator", "scout", "calib", "ratings", "experiment"])]
        got = T.sprint_agents(cands, set())
        self.assertEqual(got[:T.SPRINT_SIZE], ["sports", "curator", "scout", "calib", "ratings"][:T.SPRINT_SIZE])
        self.assertTrue(any(a in T.DESK for a in got)); self.assertEqual(len(got), T.SPRINT_SIZE + 1)

    def test_no_extra_place_when_desk_already_in(self):
        cands = [("hq-a", "accas", "t", "b"), ("hq-b", "sports", "t", "b")]
        got = T.sprint_agents(cands, set())
        self.assertEqual(got[:2], ["accas", "sports"]); self.assertEqual(len(got), T.SPRINT_SIZE)




class TestBranchObjectives(unittest.TestCase):
    def test_unlabelled_pr_holds_its_objective(self):
        prs = [{"headRefName": "office-agent/2026-11-13-hq-sport-ncaab"},
               {"headRefName": "office-agent/2026-11-11-issue-245"},
               {"headRefName": "claude/shared-skills"}, {"headRefName": None}]
        self.assertEqual(T.branch_objectives(prs), {"hq-sport-ncaab", "issue-245"})

    def test_no_prs(self):
        self.assertEqual(T.branch_objectives([]), set())


if __name__ == "__main__":
    unittest.main()
