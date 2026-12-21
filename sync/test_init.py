"""Tests of sync.py --init: a new project in one command (G4), and example/
as init's output."""

import json
import os
import re
import shutil
import sys
import tempfile
import unittest

from sync import helpers

sync_mod = helpers.load_tool("sync")

# example/ is init's output for the name example and the owner
# example-owner, plus a stand-in for a project's code, which its two
# project CI jobs (workflow.json's ci.jobs) run.
EXAMPLE_CODE = {"src/__init__.py", "src/greet.py", "tests/__init__.py",
                "tests/test_greet.py", "scripts/greet.sh"}

PRIVATE = re.compile(r"\b(saltar|ernst|russell|tealab|stencil_proposal|nsf|grant)\b", re.I)
# Public text saved as fetched: one of pystencils' authors.
PUBLIC = {"tools/bibtool/fixtures/cff-pystencils.cff": ("family-names: Ernst", "dominik.ernst@fau.de")}

SOURCE = None


def setUpModule():
    global SOURCE
    SOURCE = helpers.committed_source()


def tearDownModule():
    shutil.rmtree(SOURCE, ignore_errors=True)


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def tmpdir(test):
    d = tempfile.mkdtemp(prefix="sally-init-")
    test.addCleanup(shutil.rmtree, d, True)
    return d


def bibtool_python():
    return "/usr/bin/python3" if os.path.exists("/usr/bin/python3") else sys.executable


class ExampleIsInitTest(unittest.TestCase):
    def test_init_with_example_values_reproduces_example(self):
        root = os.path.join(tmpdir(self), "example")
        code, out = helpers.init(root, SOURCE, "--name", "example", "--owner", "example-owner")
        self.assertEqual(code, 0, out)
        got, want = helpers.tree(root), helpers.tree(helpers.EXAMPLE)
        self.assertEqual(set(want) - set(got), EXAMPLE_CODE)
        self.assertEqual(set(got) - set(want), set())
        for path in sorted(got):
            if path not in ("workflow.json", "workflow.lock"):
                self.assertEqual(got[path], want[path], path)
        # workflow.json: the example's, with its project jobs taken out.
        config = load(os.path.join(helpers.EXAMPLE, "workflow.json"))
        config["ci"]["jobs"] = []
        self.assertEqual(json.loads(got["workflow.json"].decode("utf-8")), config)
        new = json.loads(got["workflow.lock"].decode("utf-8"))
        lock = load(os.path.join(helpers.EXAMPLE, "workflow.lock"))
        self.assertEqual((new["files"], new["config"]), (lock["files"], lock["config"]))


class G4Test(unittest.TestCase):
    """init in an empty git repository makes a project whose checks pass
    with no further edit (shared-workflow proposal, G4 and Validation)."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="sally-g4-")
        cls.root = os.path.join(cls.tmp, "demo")
        cls.code, cls.out = helpers.init(cls.root, SOURCE, "--name", "demo", "--owner", "demo-owner")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def setUp(self):
        self.assertEqual(self.code, 0, self.out)

    def test_init_prints_the_checks_and_how_to_add_jobs(self):
        self.assertIn("python3 tools/workflow/sync.py --check", self.out)
        self.assertIn("python3 tools/workflow/ci.py --all", self.out)
        self.assertIn("ci.jobs in workflow.json is empty", self.out)
        self.assertNotIn("-dirty", self.out)

    def test_workflow_json(self):
        self.assertEqual(load(os.path.join(self.root, "workflow.json")), {
            "name": "demo",
            "owner": "demo-owner",
            "bib": "tex/bib/demo.bib",
            "check_command": "python3 tools/workflow/ci.py",
            "components": ["process", "bibtool", "tex"],
            "examples": {},
            "bibtool": {"user_agent": "demo-bibtool/1 (Python urllib)",
                        "corrections": "tex/bib/corrections.json", "bst": True},
            "ci": {"jobs": []},
        })

    def test_sync_check_passes(self):
        code, out = helpers.run([sys.executable, "tools/workflow/sync.py", "--check"], cwd=self.root)
        self.assertEqual(code, 0, out)

    def test_bibtool_tests_pass(self):
        code, out = helpers.run([bibtool_python(), "-m", "unittest", "discover", "tools/bibtool"],
                                cwd=self.root)
        self.assertEqual(code, 0, out)

    def test_the_files_take_the_projects_names(self):
        files = helpers.tree(self.root)
        for path in ("tex/bib/demo.bib", "tex/preamble/demo.sty", "tex/preamble/demo-local.sty",
                     "AGENTS.md", "CLAUDE.md", "README.md", "tex/bib/corrections.json"):
            self.assertIn(path, files)
        stale = re.compile(r"example-owner|example\.bib|example\.sty|example-local|"
                           r"\\usepackage\{example\}|\\bibliography\{example\}")
        for path, data in files.items():
            text = data.decode("utf-8")
            self.assertIsNone(stale.search(text), path)
            for ok in PUBLIC.get(path, ()):
                text = text.replace(ok, "")
            self.assertIsNone(PRIVATE.search(text), path)
        self.assertEqual(files["CLAUDE.md"], b"@AGENTS.md\n@workflow/AGENTS.md\n")
        self.assertIn(b"read `workflow/AGENTS.md`", files["AGENTS.md"])

    def test_tex_check_selftest_and_ci_all_pass(self):
        # ci.py --all runs sync --check, bibtool's tests, make -C tex check
        # selftest and make -C tex arxiv-smoke: the TeX Live 2025 build.
        if helpers.texlive_year() != "2025":
            self.skipTest("G4's tex part needs TeX Live 2025's pdflatex on PATH; "
                          "only sync --check and bibtool's tests ran")
        code, out = helpers.run([sys.executable, "tools/workflow/ci.py", "--all"], cwd=self.root)
        self.assertEqual(code, 0, out)
        self.assertRegex(out.strip().splitlines()[-1],
                         r"^Local CI passed at no-commit \+ uncommitted changes \(\S+ \S+\): "
                         r"workflow \(\d+ s\), tex \(\d+ s\)\.$")
        with open(os.path.join(self.root, "build", "ci", "tex.log")) as f:
            log = f.read()
        self.assertRegex(log, r"Ran \d+ tests")
        self.assertIn("tex: all checks passed (2 shard files, 2 documents)", log)
        self.assertIn("tex: selftest passed", log)
        self.assertIn("ok   arxiv example-acm", log)


class ComponentsTest(unittest.TestCase):
    def init(self, *args):
        root = os.path.join(tmpdir(self), "proj")
        code, out = helpers.init(root, SOURCE, "--name", "proj", "--owner", "someone", *args)
        self.assertEqual(code, 0, out)
        return root

    def ci_all(self, root):
        return helpers.run([sys.executable, "tools/workflow/ci.py", "--all"], cwd=root)

    def test_process_only(self):
        root = self.init("--components", "process")
        files = helpers.tree(root)
        self.assertFalse([p for p in files if p.startswith(("tex/", "tools/bibtool/"))])
        self.assertNotIn(b"tex/", files["AGENTS.md"])
        self.assertIn(b"and `tools/workflow/`.", files["AGENTS.md"])
        config = load(os.path.join(root, "workflow.json"))
        self.assertNotIn("bibtool", config)
        self.assertNotIn("bib", config)
        # Nothing about writing: no file, and no mention outside the tools,
        # which are the same in every project.
        writing = re.compile(r"\btex\b|latex|writing|related.work|\.bib\b", re.I)
        for path, data in files.items():
            self.assertIsNone(re.search(r"tex-topic|_writing|_related-work", path), path)
            if not path.startswith("tools/workflow/") and "implement-proposal" not in path:
                self.assertIsNone(writing.search(data.decode("utf-8")), path)
        code, out = self.ci_all(root)
        self.assertEqual(code, 0, out)
        self.assertRegex(out.strip().splitlines()[-1], r": workflow \(\d+ s\)\.$")

    def test_bibtool_without_tex(self):
        root = self.init("--components", "process,bibtool", "--bib", "refs/proj.bib")
        files = helpers.tree(root)
        self.assertEqual(files["refs/proj.bib"], b"")
        self.assertEqual(files["refs/corrections.json"], b"[]\n")
        self.assertFalse([p for p in files if p.startswith("tex/")])
        self.assertNotIn(".claude/skills/tex-topic/SKILL.md", files)
        self.assertIn(b"`refs/proj.bib`: the one bibliography", files["AGENTS.md"])
        self.assertEqual(load(os.path.join(root, "workflow.json"))["bibtool"],
                         {"user_agent": "proj-bibtool/1 (Python urllib)",
                          "corrections": "refs/corrections.json"})
        code, out = self.ci_all(root)
        self.assertEqual(code, 0, out)
        self.assertRegex(out.strip().splitlines()[-1], r": workflow \(\d+ s\), bibtool \(\d+ s\)\.$")

    def test_example_slots(self):
        root = self.init("--example", "design_kinds=a parser, a code generator")
        self.assertEqual(load(os.path.join(root, "workflow.json"))["examples"],
                         {"design_kinds": "a parser, a code generator"})
        with open(os.path.join(root, "workflow", "README.md"), encoding="utf-8") as f:
            self.assertIn("a parser, a code generator", f.read())


class RefuseTest(unittest.TestCase):
    """init writes nothing unless every file it writes is new."""

    def refused(self, root, *args, **kw):
        before = helpers.tree(root) if os.path.isdir(root) else None
        code, out = helpers.init(root, helpers.REPO, *args) if kw.get("git", True) else \
            helpers.run([sys.executable, helpers.SYNC, "--init", "--from", helpers.REPO,
                         "--root", root] + list(args))
        self.assertEqual(code, 2, out)
        if before is not None:
            self.assertEqual(helpers.tree(root), before)
        return out

    def test_not_a_git_repository(self):
        root = tmpdir(self)
        out = self.refused(root, "--name", "demo", "--owner", "o", git=False)
        self.assertIn("top of a git repository", out)

    def test_a_subdirectory_of_a_repository(self):
        top = tmpdir(self)
        helpers.run(["git", "init", "--quiet", top])
        root = os.path.join(top, "sub")
        os.makedirs(root)
        out = self.refused(root, "--name", "demo", "--owner", "o", git=False)
        self.assertIn("top of a git repository", out)

    def test_an_existing_project(self):
        root = os.path.join(tmpdir(self), "p")
        os.makedirs(root)
        with open(os.path.join(root, "workflow.json"), "w") as f:
            f.write("{}\n")
        self.assertIn("sync --from updates", self.refused(root, "--name", "demo", "--owner", "o"))

    def test_an_existing_file_it_would_write(self):
        root = os.path.join(tmpdir(self), "p")
        os.makedirs(root)
        with open(os.path.join(root, "README.md"), "w") as f:
            f.write("mine\n")
        out = self.refused(root, "--name", "demo", "--owner", "o")
        self.assertIn("these exist: README.md. Nothing written.", out)

    def test_a_file_where_a_directory_belongs(self):
        root = os.path.join(tmpdir(self), "p")
        os.makedirs(root)
        with open(os.path.join(root, "tex"), "w") as f:
            f.write("mine\n")
        out = self.refused(root, "--name", "demo", "--owner", "o")
        self.assertIn("these exist: tex (a file where a directory belongs). Nothing written.", out)
        self.assertNotIn("Traceback", out)
        self.assertEqual(sorted(os.listdir(root)), [".git", "tex"])

    def test_settings_are_checked_as_sync_checks_them(self):
        cases = [
            (["--name", "Demo", "--owner", "o"], "lower-case letters only"),
            (["--name", "demo", "--owner", "o", "--bib", "demo.bib"], "tex/bib/<stem>.bib"),
            (["--name", "demo", "--owner", "o", "--components", "process,tex"],
             "needs the bibtool component"),
            (["--name", "demo", "--owner", "o", "--components", "process,nope"], "unknown component"),
            (["--name", "demo", "--owner", "o", "--components", "bibtool"],
             "with the process component"),
            (["--name", "demo", "--owner", "o", "--example", "nope=x"], "unknown example slot"),
            (["--name", "demo", "--owner", "o", "--example", "nope"], "SLOT=TEXT"),
            (["--name", "demo"], "init needs --owner"),
        ]
        for args, message in cases:
            root = os.path.join(tmpdir(self), "p")
            os.makedirs(root)
            out = self.refused(root, *args)
            self.assertIn(message, out, args)
            self.assertEqual(sorted(os.listdir(root)), [".git"], args)

    def test_settings_flags_go_with_init(self):
        code, out = helpers.run([sys.executable, helpers.SYNC, "--check", "--name", "x"])
        self.assertEqual(code, 2, out)
        self.assertIn("go with --init", out)


class AskTest(unittest.TestCase):
    def test_init_asks_for_what_the_flags_do_not_give(self):
        answers = iter(["demo", "demo-owner", "", ""])
        prompts = []

        def ask(prompt):
            prompts.append(prompt)
            return next(answers)

        config = sync_mod.init_config({"examples": {}}, ask)
        self.assertEqual(len(prompts), 4)
        self.assertIn("[process,bibtool,tex]", prompts[2])
        self.assertIn("[tex/bib/demo.bib]", prompts[3])
        self.assertEqual((config["name"], config["owner"], config["bib"], config["components"]),
                         ("demo", "demo-owner", "tex/bib/demo.bib", ["process", "bibtool", "tex"]))

    def test_init_asks_for_no_bib_without_bibtool(self):
        answers = iter(["demo", "demo-owner", "process"])
        config = sync_mod.init_config({"examples": {}}, lambda prompt: next(answers))
        self.assertNotIn("bib", config)

    def test_flags_are_not_asked_for(self):
        config = sync_mod.init_config({"name": "demo", "owner": "o"}, lambda p: self.fail(p) if
                                      "name" in p.lower() or "owner" in p.lower() else "")
        self.assertEqual(config["name"], "demo")


if __name__ == "__main__":
    unittest.main()
