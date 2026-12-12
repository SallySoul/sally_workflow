"""Tests of ci.py: job selection, project jobs, and runs in a copy of example/."""

import json
import os
import subprocess
import sys
import unittest

from sync import helpers

ci = helpers.load_tool("ci")


def example_config():
    with open(os.path.join(helpers.EXAMPLE, "workflow.json")) as f:
        return json.load(f)


class SelectTest(unittest.TestCase):
    def setUp(self):
        self.jobs = ci.all_jobs(example_config(), python="python3")

    def names(self, changed, **kw):
        return [j.name for j in ci.select(self.jobs, changed, **kw)]

    def test_jobs_come_from_workflow_json_after_the_common_ones(self):
        self.assertEqual([j.name for j in self.jobs], ["workflow", "tests", "shell"])
        self.assertEqual(self.jobs[0].run, ["python3 tools/workflow/sync.py --check"])

    def test_no_change_runs_nothing(self):
        self.assertEqual(self.names([]), [])

    def test_workflow_runs_on_every_change(self):
        self.assertEqual(self.names(["design_docs/proposals/x.md"]), ["workflow"])
        self.assertEqual(self.names(["prompts/request.md"]), ["workflow"])

    def test_paths_and_except(self):
        self.assertEqual(self.names(["src/greet.py"]), ["workflow", "tests"])
        self.assertEqual(self.names(["scripts/greet.sh"]), ["workflow", "shell"])
        # README.md matches "." but also the exclusion "\.md$".
        self.assertEqual(self.names(["README.md"]), ["workflow"])
        self.assertEqual(self.names(["src/greet.py", "scripts/greet.sh"]),
                         ["workflow", "tests", "shell"])

    def test_a_change_to_the_runner_or_its_config_runs_everything(self):
        every = ["workflow", "tests", "shell"]
        self.assertEqual(self.names(["workflow.json"]), every)
        self.assertEqual(self.names(["tools/workflow/ci.py"]), every)
        self.assertEqual(self.names(["tools/workflow/sync.py"]), ["workflow", "tests"])

    def test_all_and_named(self):
        self.assertEqual(self.names([], run_all=True), ["workflow", "tests", "shell"])
        self.assertEqual(self.names(["src/greet.py"], named=["shell"]), ["shell"])
        with self.assertRaises(ci.Error):
            self.names([], named=["nonesuch"])

    def test_bad_project_jobs_are_rejected(self):
        for job in ({"name": "Bad Name", "paths": ["."], "run": ["true"]},
                    {"name": "x", "paths": ["("], "run": ["true"]},
                    {"name": "x", "paths": ["."], "run": "true"},
                    {"name": "x", "paths": ["."]},
                    {"name": "x", "paths": ["."], "run": ["true"], "when": "always"},
                    {"name": "workflow", "paths": ["."], "run": ["true"]}):
            with self.assertRaises(ci.Error, msg=job):
                ci.all_jobs({"ci": {"jobs": [job]}})


class RunTest(unittest.TestCase):
    """ci.py in a temporary git repository holding a copy of example/."""

    def repo(self, edit=None):
        root = helpers.copy_example(self)
        if edit:
            edit(root)
        env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.invalid",
                   GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.invalid")
        for args in (["init", "--quiet", "-b", "main"], ["add", "-A"],
                     ["commit", "--quiet", "-m", "example"]):
            subprocess.run(["git"] + args, cwd=root, env=env, check=True)
        return root

    def ci(self, root, *args):
        return helpers.run([sys.executable, os.path.join(root, "tools", "workflow", "ci.py")]
                           + list(args), cwd=root)

    def test_all_passes_in_a_copy_of_example(self):
        root = self.repo()
        code, out = self.ci(root, "--all")
        self.assertEqual(code, 0, out)
        last = out.strip().splitlines()[-1]
        self.assertRegex(last, r"^Local CI passed at [0-9a-f]{9} \(\S+ \S+\): "
                               r"workflow \(\d+ s\), tests \(\d+ s\), shell \(\d+ s\)\.$")
        for job in ("workflow", "tests", "shell"):
            self.assertTrue(os.path.exists(os.path.join(root, "build", "ci", job + ".log")))
        self.assertNotIn("changed the working tree", out)
        self.assertRegex(out, r"(?m)^workflow +pass ")

    def test_every_job_runs_when_one_fails(self):
        def edit(root):
            path = os.path.join(root, "workflow.json")
            with open(path) as f:
                cfg = json.load(f)
            cfg["ci"]["jobs"].insert(0, {"name": "broken", "paths": ["."],
                                         "run": ["echo about to fail", "false", "echo not reached"]})
            with open(path, "w") as f:
                json.dump(cfg, f)
        root = self.repo(edit)
        code, out = self.ci(root, "--all")
        self.assertEqual(code, 1, out)
        self.assertRegex(out, r"(?m)^broken +FAIL ")
        self.assertIn("    about to fail", out)  # the end of the log
        self.assertNotIn("not reached", out)
        last = out.strip().splitlines()[-1]
        self.assertIn("Local CI FAILED", last)
        self.assertIn("broken **FAILED**, tests (", last)
        self.assertIn("shell (", last)

    def test_workflow_job_fails_on_an_edited_managed_file(self):
        root = self.repo()
        with open(os.path.join(root, "workflow", "README.md"), "a") as f:
            f.write("edit\n")
        code, out = self.ci(root, "workflow")
        self.assertEqual(code, 1, out)
        self.assertIn("+ uncommitted changes", out)

    def test_changes_since_the_base_choose_the_jobs(self):
        root = self.repo()
        subprocess.run(["git", "branch", "base"], cwd=root, check=True)
        with open(os.path.join(root, "scripts", "new.sh"), "w") as f:
            f.write("true\n")
        code, out = self.ci(root, "--base", "base", "--list")
        self.assertEqual((code, out), (0, "workflow shell\n"))
        code, out = self.ci(root, "--base", "base")
        self.assertEqual(code, 0, out)
        self.assertIn("workflow (", out)

    def test_no_merge_base_is_a_usage_error(self):
        root = self.repo()
        code, out = self.ci(root)  # there is no origin/main
        self.assertEqual(code, 2, out)
        self.assertIn("no merge base with origin/main", out)

    def test_status_with_named_jobs_is_refused(self):
        root = self.repo()
        code, out = self.ci(root, "--status", "tests")
        self.assertEqual(code, 2, out)


if __name__ == "__main__":
    unittest.main()
