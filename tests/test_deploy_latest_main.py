"""16 Dec 2026: a deploy run queued behind another (the `pages` concurrency
group) builds on the tip of main, not on the commit that triggered it.

On 13 Dec the 00:57 push run waited for the 00:50 run, started at 01:02 and
checked out its push commit, so it built on a publication log from before the
00:50 run's 00:59 archive commit; its archive step overlaid that stale log on
main and wiped two withdrawn Card groups' reasons. 4 of the 100 builds from
9 to 16 Dec built on a base already behind main.
claude/deploy-stale-base-2026-12-16.md"""
import os
import re
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
WF = os.path.join(os.path.dirname(HERE), ".github", "workflows", "deploy.yml")


def build_steps():
    wf = open(WF, encoding="utf-8").read()
    start = wf.index("\n  build:\n")
    m = re.search(r"\n  [a-z][a-z-]*:\n", wf[start + 1:])
    return wf[start: start + 1 + m.start()] if m else wf[start:]


class LatestMainTest(unittest.TestCase):
    def test_build_syncs_to_main_after_checkout(self):
        job = build_steps()
        co = job.index("actions/checkout@v4")
        sync = job.index("Build on the tip of main")
        self.assertLess(co, sync, "the sync must follow the checkout")
        # before anything is built or read from the tree
        self.assertLess(sync, job.index("Check the club-name matcher"))
        block = job[sync: sync + 900]
        self.assertIn("git fetch", block)
        self.assertIn("origin main", block)
        self.assertIn("FETCH_HEAD", block)
        # only on main: a dispatch from another branch builds that branch
        self.assertIn("refs/heads/main", block)

    def test_archive_step_still_starts_from_origin_main(self):
        # the archive commit's own retry loop is unchanged
        self.assertIn("git reset --hard origin/main", open(WF, encoding="utf-8").read())


if __name__ == "__main__":
    unittest.main()
