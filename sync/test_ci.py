"""Tests of ci.py: job selection, project jobs, and runs in a copy of example/."""

import json
import os
import shutil
import subprocess
import tempfile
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
        self.assertEqual([j.name for j in self.jobs], ["workflow", "tex", "tests", "shell"])
        self.assertEqual(self.jobs[0].run, ["python3 tools/workflow/sync.py --check"])

    def test_the_tex_component_brings_the_tex_job(self):
        tex = self.jobs[1]
        py = ci.SYSTEM_PYTHON if os.path.exists(ci.SYSTEM_PYTHON) else "python3"
        self.assertEqual(tex.run, ["%s -m unittest discover tools/bibtool" % py,
                                   "make -C tex check selftest",
                                   "make -C tex arxiv-smoke"])
        for path in ("tex/Makefile", "tex/shards/example/long.tex",
                     "tools/bibtool/bibtool.py", "tex/bib/example.bib"):
            self.assertTrue(tex.wants(path), path)
        self.assertFalse(tex.wants("src/greet.py"))

    def test_bibtool_without_tex_brings_the_bibtool_job(self):
        cfg = {"bib": "refs/main.bib", "components": ["process", "bibtool"],
               "bibtool": {"corrections": "refs/corrections.json"}}
        jobs = ci.all_jobs(cfg, python="python3")
        self.assertEqual([j.name for j in jobs], ["workflow", "bibtool"])
        self.assertEqual(jobs[1].run[1], "python3 tools/bibtool/bibtool.py check")
        for path in ("tools/bibtool/bibtool.py", "refs/main.bib", "refs/corrections.json"):
            self.assertTrue(jobs[1].wants(path), path)
        self.assertFalse(jobs[1].wants("refs/other.bib"))
        self.assertEqual([j.name for j in ci.all_jobs({"components": ["process"]})], ["workflow"])

    def test_a_project_job_named_like_a_common_job_must_go(self):
        for name in ("tex", "workflow"):
            cfg = example_config()
            cfg["ci"]["jobs"].append({"name": name, "paths": ["^tex/"], "run": ["true"]})
            with self.assertRaises(ci.Error) as e:
                ci.all_jobs(cfg)
            self.assertIn("delete the project's job of that name", str(e.exception))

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
        self.assertEqual(self.names(["tools/bibtool/bibtool.py"]), ["workflow", "tex"])
        self.assertEqual(self.names(["tex/bib/example.bib"]), ["workflow", "tex"])
        self.assertEqual(self.names(["tex/STYLE.md"]), ["workflow", "tex"])

    def test_a_change_to_the_runner_or_its_config_runs_everything(self):
        every = ["workflow", "tex", "tests", "shell"]
        self.assertEqual(self.names(["workflow.json"]), every)
        self.assertEqual(self.names(["tools/workflow/ci.py"]), every)
        self.assertEqual(self.names(["tools/workflow/sync.py"]), ["workflow", "tests"])

    def test_all_and_named(self):
        self.assertEqual(self.names([], run_all=True), ["workflow", "tex", "tests", "shell"])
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


GIT_ENV = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.invalid",
               GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.invalid")


def git(cwd, *args):
    subprocess.run(["git"] + list(args), cwd=cwd, env=GIT_ENV, check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def commit_all(cwd, message="change"):
    git(cwd, "add", "-A")
    git(cwd, "commit", "--quiet", "-m", message)


class RunTest(unittest.TestCase):
    """ci.py in a temporary git repository holding a copy of example/."""

    def repo(self, edit=None):
        root = helpers.copy_example(self)
        if edit:
            edit(root)
        git(root, "init", "--quiet", "-b", "main")
        commit_all(root, "example")
        return root

    def ci(self, root, *args, **kw):
        return helpers.run([sys.executable, os.path.join(root, "tools", "workflow", "ci.py")]
                           + list(args), cwd=kw.get("cwd", root), env=kw.get("env"))

    def test_all_passes_in_a_copy_of_example(self):
        # The real tex build: TeX Live 2025, as tex/Makefile requires.
        if helpers.texlive_year() != "2025":
            self.skipTest("needs TeX Live 2025's pdflatex on PATH")
        root = self.repo()
        code, out = self.ci(root, "--all")
        self.assertEqual(code, 0, out)
        last = out.strip().splitlines()[-1]
        self.assertRegex(last, r"^Local CI passed at [0-9a-f]{9} \(\S+ \S+\): "
                               r"workflow \(\d+ s\), tex \(\d+ s\), tests \(\d+ s\), "
                               r"shell \(\d+ s\)\.$")
        with open(os.path.join(root, "build", "ci", "tex.log")) as f:
            log = f.read()
        self.assertIn("tex: all checks passed (2 shard files, 2 documents)", log)
        self.assertIn("tex: selftest passed", log)
        self.assertIn("ok   arxiv example-acm", log)
        for job in ("workflow", "tex", "tests", "shell"):
            self.assertTrue(os.path.exists(os.path.join(root, "build", "ci", job + ".log")))
        self.assertNotIn("changed the working tree", out)
        self.assertRegex(out, r"(?m)^workflow +pass ")

    def test_the_project_sty_reaches_every_build(self):
        # example-local.sty defines \\orient, which the example shard uses:
        # the isolation build, a document and the arXiv bundle all load it
        # through example.sty, and without it the shard does not compile.
        if helpers.texlive_year() != "2025":
            self.skipTest("needs TeX Live 2025's pdflatex on PATH")
        root = helpers.copy_example(self)
        tex = os.path.join(root, "tex")
        for target in ("check-shard SHARD=example/long", "check-doc DOC=example-article",
                       "arxiv-smoke"):
            code, out = helpers.run(["make", "-C", tex] + target.split())
            self.assertEqual(code, 0, target + "\n" + out)
        bundle = os.path.join(root, "build", "tex", "arxiv-smoke", "example-acm")
        self.assertTrue(os.path.exists(os.path.join(bundle, "example-local.sty")))
        with open(os.path.join(bundle, "main.log"), errors="replace") as f:
            self.assertIn("example-local.sty", f.read())
        os.remove(os.path.join(tex, "preamble", "example-local.sty"))
        # A fresh build directory: deleting a file leaves make's targets current.
        code, out = helpers.run(["make", "-C", tex, "check-shard", "SHARD=example/long",
                                 "BUILD=" + os.path.join(root, "build", "without-local")])
        self.assertNotEqual(code, 0, out)
        self.assertIn("Undefined control sequence", out)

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
        code, out = self.ci(root, "--all", env=helpers.stub_make_env(self))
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

    def test_all_with_named_jobs_is_refused(self):
        root = self.repo()
        code, out = self.ci(root, "--all", "tests")
        self.assertEqual(code, 2, out)
        self.assertIn("--all cannot be used with named jobs", out)

    def test_runs_from_a_subdirectory_of_the_project(self):
        root = self.repo()
        code, out = self.ci(root, "--all", cwd=os.path.join(root, "src"),
                            env=helpers.stub_make_env(self))
        self.assertEqual(code, 0, out)

    def pushed(self):
        """A copy of example/ committed and pushed to a bare origin."""
        root = self.repo()
        origin = os.path.join(os.path.dirname(root), "origin.git")
        git(root, "init", "--quiet", "--bare", origin)
        git(root, "remote", "add", "origin", origin)
        git(root, "push", "--quiet", "-u", "origin", "main")
        return root

    def test_status_without_gh_is_a_clear_error(self):
        root = self.pushed()
        env = dict(os.environ, PATH="/usr/bin:/bin")
        if shutil.which("gh", path=env["PATH"]):
            self.skipTest("gh is in /usr/bin or /bin")
        code, out = self.ci(root, "--status", env=env)
        self.assertEqual(code, 2, out)
        self.assertIn("--status needs gh", out)
        self.assertNotIn("Traceback", out)

    def test_status_when_gh_fails_is_a_clear_error(self):
        root = self.pushed()
        bin_dir = tempfile.mkdtemp(prefix="sally-bin-")
        self.addCleanup(shutil.rmtree, bin_dir, True)
        gh = os.path.join(bin_dir, "gh")
        with open(gh, "w") as f:
            f.write("#!/bin/sh\necho 'HTTP 404: Not Found' >&2\nexit 1\n")
        os.chmod(gh, 0o755)
        env = dict(os.environ, PATH=bin_dir + os.pathsep + os.environ["PATH"])
        code, out = self.ci(root, "--status", env=env)
        self.assertEqual(code, 2, out)
        self.assertIn("gh could not post the commit status local-ci (exit 1): HTTP 404", out)
        self.assertNotIn("Traceback", out)

    def test_status_with_named_jobs_is_refused(self):
        root = self.repo()
        code, out = self.ci(root, "--status", "tests")
        self.assertEqual(code, 2, out)


class SubdirectoryTest(unittest.TestCase):
    """The project is example/ in place, a subdirectory of its git repository."""

    def setUp(self):
        tmp = tempfile.mkdtemp(prefix="sally-test-")
        self.addCleanup(shutil.rmtree, tmp, True)
        self.repo = os.path.join(tmp, "repo")
        os.mkdir(self.repo)
        shutil.copytree(helpers.EXAMPLE, os.path.join(self.repo, "example"),
                        ignore=shutil.ignore_patterns("build", "__pycache__"))
        with open(os.path.join(self.repo, "other.txt"), "w") as f:
            f.write("outside the project\n")
        git(self.repo, "init", "--quiet", "-b", "main")
        commit_all(self.repo, "repo")
        git(self.repo, "branch", "base")
        self.project = os.path.join(self.repo, "example")

    def ci(self, *args, **kw):
        # The command of example/README.md, run in example/.
        return helpers.run([sys.executable, "tools/workflow/ci.py"] + list(args),
                           cwd=self.project, env=kw.get("env"))

    def test_all_in_place(self):
        code, out = self.ci("--all", env=helpers.stub_make_env(self))
        self.assertEqual(code, 0, out)
        self.assertIn("Local CI passed", out.strip().splitlines()[-1])
        self.assertTrue(os.path.exists(os.path.join(self.project, "build", "ci", "tests.log")))

    def test_changes_are_relative_to_the_project_and_inside_it(self):
        with open(os.path.join(self.project, "src", "greet.py"), "a") as f:
            f.write("# changed\n")
        with open(os.path.join(self.repo, "other.txt"), "a") as f:
            f.write("changed too\n")
        with open(os.path.join(self.repo, "workflow.json"), "w") as f:
            f.write("{}\n")  # outside the project: must not run everything
        commit_all(self.repo)
        with open(os.path.join(self.project, "scripts", "new.sh"), "w") as f:
            f.write("true\n")  # untracked, inside
        code, out = self.ci("--base", "base", "--list")
        self.assertEqual((code, out), (0, "workflow tests shell\n"))

    def test_only_changes_outside_the_project_run_nothing(self):
        with open(os.path.join(self.repo, "other.txt"), "a") as f:
            f.write("changed\n")
        code, out = self.ci("--base", "base", "--list")
        self.assertEqual((code, out), (0, "\n"))


if __name__ == "__main__":
    unittest.main()
