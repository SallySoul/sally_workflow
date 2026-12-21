"""Tests of sync.py: rendering, --check and the refusal to overwrite."""

import json
import os
import re
import shutil
import unittest

from sync import helpers

sync_mod = helpers.load_tool("sync")


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def write(path, text):
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


class RenderExampleTest(unittest.TestCase):
    def test_sync_renders_example_identically(self):
        root = helpers.copy_example(self)
        lock = load(os.path.join(root, "workflow.lock"))
        for path in lock["files"]:
            os.remove(os.path.join(root, path))
        os.remove(os.path.join(root, "workflow.lock"))

        code, out = helpers.sync(root, "--from", helpers.REPO)
        self.assertEqual(code, 0, out)

        want = helpers.tree(helpers.EXAMPLE)
        got = helpers.tree(root)
        self.assertEqual(sorted(got), sorted(want))
        for path in want:
            if path == "workflow.lock":
                continue
            self.assertEqual(got[path], want[path], path)
        # The lock agrees too, apart from the source commit.
        new = load(os.path.join(root, "workflow.lock"))
        self.assertEqual(new["files"], lock["files"])
        self.assertEqual(new["config"], lock["config"])

    def test_sync_on_example_changes_nothing(self):
        root = helpers.copy_example(self)
        before = helpers.tree(root)
        code, out = helpers.sync(root, "--from", helpers.REPO)
        self.assertEqual(code, 0, out)
        self.assertIn("0 written, 0 removed", out)
        after = helpers.tree(root)
        del before["workflow.lock"], after["workflow.lock"]
        self.assertEqual(after, before)

    def test_rendered_example_names_no_private_project(self):
        private = re.compile(r"\b(saltar|ernst|russell|tealab|stencil_proposal|nsf|grant)\b", re.I)
        # Public text saved as fetched: one of pystencils' authors.
        public = {"tools/bibtool/fixtures/cff-pystencils.cff":
                  ("family-names: Ernst", "dominik.ernst@fau.de")}
        for path, data in helpers.tree(helpers.EXAMPLE).items():
            text = data.decode("utf-8")
            for ok in public.get(path, ()):
                self.assertIn(ok, text, path)
                text = text.replace(ok, "")
            self.assertIsNone(private.search(text), path)


class CheckTest(unittest.TestCase):
    def test_check_passes_on_example(self):
        code, out = helpers.sync(helpers.EXAMPLE, "--check")
        self.assertEqual(code, 0, out)
        self.assertIn("106 managed file(s) match", out)  # 72 + the tex component's 34

    def test_check_fails_after_a_managed_file_is_edited(self):
        root = helpers.copy_example(self)
        with open(os.path.join(root, "workflow", "AGENTS.md"), "a") as f:
            f.write("A local rule.\n")
        code, out = helpers.sync(root, "--check")
        self.assertEqual(code, 1, out)
        self.assertIn("workflow/AGENTS.md: edited here", out)

    def test_check_fails_when_a_managed_file_is_missing(self):
        root = helpers.copy_example(self)
        os.remove(os.path.join(root, ".claude", "skills", "tex-topic", "SKILL.md"))
        code, out = helpers.sync(root, "--check")
        self.assertEqual(code, 1, out)
        self.assertIn("tex-topic/SKILL.md: missing", out)

    def test_check_fails_when_rendering_settings_change(self):
        root = helpers.copy_example(self)
        cfg = load(os.path.join(root, "workflow.json"))
        cfg["name"] = "other"
        write(os.path.join(root, "workflow.json"), json.dumps(cfg))
        code, out = helpers.sync(root, "--check")
        self.assertEqual(code, 1, out)
        self.assertIn("settings changed since the last sync", out)

    def test_check_fails_on_a_lock_from_uncommitted_source(self):
        root = helpers.copy_example(self)
        lock = load(os.path.join(root, "workflow.lock"))
        lock["rev"] += "-dirty"
        write(os.path.join(root, "workflow.lock"), json.dumps(lock))
        code, out = helpers.sync(root, "--check")
        self.assertEqual(code, 1, out)
        self.assertIn("is not a commit of sally_workflow", out)

    def test_example_lock_names_a_clean_commit(self):
        lock = load(os.path.join(helpers.EXAMPLE, "workflow.lock"))
        self.assertRegex(lock["rev"], r"^[0-9a-f]{40}$")

    def test_check_ignores_ci_jobs(self):
        root = helpers.copy_example(self)
        cfg = load(os.path.join(root, "workflow.json"))
        cfg["ci"]["jobs"].append({"name": "extra", "paths": ["^x/"], "run": ["true"]})
        write(os.path.join(root, "workflow.json"), json.dumps(cfg))
        code, out = helpers.sync(root, "--check")
        self.assertEqual(code, 0, out)

    def test_check_ignores_unmanaged_files(self):
        root = helpers.copy_example(self)
        with open(os.path.join(root, "AGENTS.md"), "a") as f:
            f.write("A project rule.\n")
        code, out = helpers.sync(root, "--check")
        self.assertEqual(code, 0, out)


class RefuseTest(unittest.TestCase):
    def test_sync_refuses_to_overwrite_a_local_edit(self):
        root = helpers.copy_example(self)
        path = os.path.join(root, "design_docs", "_template.md")
        with open(path, "a") as f:
            f.write("A local edit.\n")
        before = helpers.tree(root)

        code, out = helpers.sync(root, "--from", helpers.REPO)
        self.assertEqual(code, 1, out)
        self.assertIn("design_docs/_template.md: edited here", out)
        self.assertIn("-A local edit.", out)  # the diff
        self.assertIn("Nothing written", out)
        self.assertEqual(helpers.tree(root), before)

    def test_force_overwrites_the_local_edit(self):
        root = helpers.copy_example(self)
        path = os.path.join(root, "design_docs", "_template.md")
        with open(path, "a") as f:
            f.write("A local edit.\n")
        code, out = helpers.sync(root, "--from", helpers.REPO, "--force")
        self.assertEqual(code, 0, out)
        self.assertEqual(helpers.tree(root)["design_docs/_template.md"],
                         helpers.tree(helpers.EXAMPLE)["design_docs/_template.md"])

    def test_sync_refuses_to_overwrite_a_file_it_did_not_write(self):
        root = helpers.copy_example(self)
        os.remove(os.path.join(root, "workflow.lock"))
        path = os.path.join(root, "workflow", "README.md")
        write(path, "The project's own cheat sheet.\n")
        code, out = helpers.sync(root, "--from", helpers.REPO)
        self.assertEqual(code, 1, out)
        self.assertIn("workflow/README.md: not written by sync", out)
        with open(path) as f:
            self.assertEqual(f.read(), "The project's own cheat sheet.\n")

    def test_sync_never_touches_unmanaged_files(self):
        root = helpers.copy_example(self)
        lock = load(os.path.join(root, "workflow.lock"))
        # Make every managed file stale (as if sally_workflow had changed),
        # with the lock agreeing, so that sync rewrites all of them.
        for path in lock["files"]:
            full = os.path.join(root, path)
            with open(full, "ab") as f:
                f.write(b"stale\n")
            with open(full, "rb") as f:
                lock["files"][path] = sync_mod.sha256(f.read())
        write(os.path.join(root, "workflow.lock"), json.dumps(lock))
        write(os.path.join(root, "notes.txt"), "mine\n")
        unmanaged = {p: d for p, d in helpers.tree(root).items()
                     if p not in lock["files"] and p != "workflow.lock"}

        code, out = helpers.sync(root, "--from", helpers.REPO)
        self.assertEqual(code, 0, out)
        self.assertIn("%d written" % len(lock["files"]), out)
        after = helpers.tree(root)
        for path, data in unmanaged.items():
            self.assertEqual(after[path], data, path)

    def test_sync_removes_a_file_no_longer_managed_only_if_unedited(self):
        root = helpers.copy_example(self)
        lock = load(os.path.join(root, "workflow.lock"))
        for name, text in (("old.md", "old\n"), ("edited.md", "edited\n")):
            write(os.path.join(root, "workflow", name), text)
            lock["files"]["workflow/" + name] = sync_mod.sha256(b"old\n")
        write(os.path.join(root, "workflow.lock"), json.dumps(lock))

        code, out = helpers.sync(root, "--from", helpers.REPO)
        self.assertEqual(code, 1, out)  # edited.md blocks the sync
        self.assertTrue(os.path.exists(os.path.join(root, "workflow", "old.md")))
        os.remove(os.path.join(root, "workflow", "edited.md"))
        code, out = helpers.sync(root, "--from", helpers.REPO)
        self.assertEqual(code, 0, out)
        self.assertFalse(os.path.exists(os.path.join(root, "workflow", "old.md")))

    def test_sync_from_a_url_at_a_revision(self):
        # A clone of this repository's HEAD stands in for the URL.
        code, head = helpers.run(["git", "rev-parse", "HEAD"], cwd=helpers.REPO)
        if code != 0:
            self.skipTest("not a git checkout")
        code, _ = helpers.run(["git", "cat-file", "-e", "HEAD:manifest.json"], cwd=helpers.REPO)
        if code != 0:
            self.skipTest("HEAD has no manifest.json yet")
        root = helpers.copy_example(self)
        url = "file://" + helpers.REPO
        code, out = helpers.sync(root, "--from", url, "--rev", head.strip(), "--force")
        self.assertEqual(code, 0, out)
        self.assertIn(head.strip(), out)
        lock = load(os.path.join(root, "workflow.lock"))
        self.assertEqual(lock["rev"], head.strip())


class UnsafeLockTest(unittest.TestCase):
    """A lock naming a path outside the managed tree stops sync cold."""

    def bad_lock(self, dest):
        """A copy of example/ whose lock also lists `dest`, with the hash
        of what is there now, so that only the path check stops sync from
        removing it as a file no longer managed."""
        root = helpers.copy_example(self)
        outside = os.path.join(os.path.dirname(root), "outside.txt")
        write(outside, "not the project's\n")
        with open(os.path.normpath(os.path.join(root, dest)), "rb") as f:
            digest = sync_mod.sha256(f.read())
        lock = load(os.path.join(root, "workflow.lock"))
        lock["files"][dest] = digest
        write(os.path.join(root, "workflow.lock"), json.dumps(lock))
        return root, outside

    def test_lock_paths_are_validated(self):
        for dest in ("../outside.txt", "workflow.json"):
            for force in ((), ("--force",)):
                root, outside = self.bad_lock(dest)
                before = helpers.tree(os.path.dirname(root))
                code, out = helpers.sync(root, "--from", helpers.REPO, *force)
                self.assertEqual(code, 2, (dest, force, out))
                self.assertIn("workflow.lock names a path sync may not write", out)
                self.assertEqual(helpers.tree(os.path.dirname(root)), before, (dest, force))
                self.assertTrue(os.path.exists(outside))
                code, out = helpers.sync(root, "--check")
                self.assertEqual(code, 2, (dest, out))

    def test_a_directory_where_a_managed_file_belongs_is_an_error(self):
        root = helpers.copy_example(self)
        path = os.path.join(root, "workflow", "README.md")
        os.remove(path)
        os.mkdir(path)
        code, out = helpers.sync(root, "--from", helpers.REPO)
        self.assertEqual(code, 2, out)
        self.assertIn("is a directory, where a managed file belongs", out)
        self.assertNotIn("Traceback", out)
        code, out = helpers.sync(root, "--check")
        self.assertEqual(code, 2, out)
        self.assertNotIn("Traceback", out)

    def test_a_symbolic_link_out_of_the_project_is_refused(self):
        root = helpers.copy_example(self)
        elsewhere = os.path.join(os.path.dirname(root), "elsewhere")
        os.mkdir(elsewhere)
        shutil.rmtree(os.path.join(root, "workflow"))
        os.symlink(elsewhere, os.path.join(root, "workflow"))
        code, out = helpers.sync(root, "--from", helpers.REPO, "--force")
        self.assertEqual(code, 2, out)
        self.assertIn("leads outside the project", out)
        self.assertEqual(os.listdir(elsewhere), [])


class RenderTest(unittest.TestCase):
    def setUp(self):
        self.v = {"name": "proj", "legacy_before": "", "ex.slot": "an example"}

    def test_placeholders(self):
        self.assertEqual(sync_mod.render("{{name}}: {{ex.slot}}", self.v, "t"),
                         "proj: an example")

    def test_sections(self):
        text = "a{{#legacy_before}} old{{/legacy_before}}{{^legacy_before}} new{{/legacy_before}}\n"
        self.assertEqual(sync_mod.render(text, self.v, "t"), "a new\n")
        self.v["legacy_before"] = "2026-01-01"
        self.assertEqual(sync_mod.render(text, self.v, "t"), "a old\n")

    def test_a_standalone_section_tag_takes_its_line(self):
        text = "a\n{{#legacy_before}}\nold\n{{/legacy_before}}\nb\n"
        self.assertEqual(sync_mod.render(text, self.v, "t"), "a\nb\n")
        self.v["legacy_before"] = "x"
        self.assertEqual(sync_mod.render(text, self.v, "t"), "a\nold\nb\n")

    def test_a_slot_with_no_value_hides_its_section(self):
        text = "a\n{{#ex.opt}}\nin {{ex.opt}}\n{{/ex.opt}}\nb\n"
        self.v["ex.opt"] = ""
        self.assertEqual(sync_mod.render(text, self.v, "t"), "a\nb\n")
        self.v["ex.opt"] = "out/"
        self.assertEqual(sync_mod.render(text, self.v, "t"), "a\nin out/\nb\n")

    def test_unknown_placeholder_is_an_error(self):
        with self.assertRaises(sync_mod.Error):
            sync_mod.render("{{nmae}}", self.v, "t")
        with self.assertRaises(sync_mod.Error):
            sync_mod.render("{{#name}}x", self.v, "t")

    def test_text_that_is_not_a_placeholder_is_kept(self):
        text = "{{ name }} {{Name}} {x} \\cmd{{a}{b}}"
        # Only lower-case identifiers are placeholders; `{{a}` is not closed.
        self.assertEqual(sync_mod.render(text, self.v, "t"), text)

    def test_legacy_sentences_render_only_with_legacy_before(self):
        root = helpers.copy_example(self)
        cfg = load(os.path.join(root, "workflow.json"))
        cfg["legacy_before"] = "2026-12-11"
        write(os.path.join(root, "workflow.json"), json.dumps(cfg))
        code, out = helpers.sync(root, "--from", helpers.REPO)
        self.assertEqual(code, 0, out)
        with open(os.path.join(root, "workflow", "AGENTS.md")) as f:
            self.assertIn("A proposal written before 2026-12-11", f.read())
        for path, data in helpers.tree(helpers.EXAMPLE).items():
            self.assertNotIn(b"Decision log", data, path)

    def test_example_slots_take_project_text(self):
        root = helpers.copy_example(self)
        cfg = load(os.path.join(root, "workflow.json"))
        cfg["examples"] = {"design_kinds": "a solver, a mesh"}
        write(os.path.join(root, "workflow.json"), json.dumps(cfg))
        code, out = helpers.sync(root, "--from", helpers.REPO)
        self.assertEqual(code, 0, out)
        with open(os.path.join(root, "workflow", "README.md")) as f:
            self.assertIn("Something to build: a solver, a mesh", f.read())

    def test_investigation_slots(self):
        path = os.path.join("design_docs", "_investigation-template.md")
        with open(os.path.join(helpers.EXAMPLE, path), encoding="utf-8") as f:
            text = f.read()
        self.assertIn("starting with\nthe proposal or step that needs it;", text)
        self.assertNotIn("measurement meant to be kept", text)
        root = helpers.copy_example(self)
        cfg = load(os.path.join(root, "workflow.json"))
        cfg["examples"] = {"investigation_source": "the roadmap item",
                           "results_dir": "out/"}
        write(os.path.join(root, "workflow.json"), json.dumps(cfg))
        code, out = helpers.sync(root, "--from", helpers.REPO)
        self.assertEqual(code, 0, out)
        with open(os.path.join(root, path), encoding="utf-8") as f:
            text = f.read()
        self.assertIn("- **Related:**\n  the roadmap item;\n", text)
        self.assertIn("goes in\n`out/`,\nby the rules", text)
        self.assertNotIn("{{", text)

    def test_bad_settings_are_rejected(self):
        for change in ({"examples": {"no_such_slot": "x"}},
                       {"components": ["process", "nonesuch"]},
                       {"legacy_before": "December"},
                       {"bib": ""},
                       {"unknown": 1}):
            root = helpers.copy_example(self)
            cfg = load(os.path.join(root, "workflow.json"))
            cfg.update(change)
            write(os.path.join(root, "workflow.json"), json.dumps(cfg))
            code, out = helpers.sync(root, "--from", helpers.REPO)
            self.assertEqual(code, 2, (change, out))

    def test_bib_is_required_only_with_bibtool(self):
        cfg = {"name": "n", "owner": "o", "check_command": "c", "components": ["process"]}
        sync_mod.check_config(cfg)
        sync_mod.check_config(dict(cfg, bib="tex/bib/n.bib"))
        with self.assertRaisesRegex(sync_mod.Error, "lacks 'bib'"):
            sync_mod.check_config(dict(cfg, components=["process", "bibtool"]))

    def test_dropping_tex_removes_the_writing_files(self):
        root = helpers.copy_example(self)
        cfg = load(os.path.join(root, "workflow.json"))
        cfg["components"] = ["process"]
        del cfg["bib"], cfg["bibtool"]
        write(os.path.join(root, "workflow.json"), json.dumps(cfg))
        code, out = helpers.sync(root, "--from", helpers.REPO)
        self.assertEqual(code, 0, out)
        for path in (".claude/skills/tex-topic/SKILL.md", "design_docs/_writing-template.md",
                     "design_docs/_related-work-template.md"):
            self.assertFalse(os.path.exists(os.path.join(root, path)), path)
        with open(os.path.join(root, "workflow", "README.md"), encoding="utf-8") as f:
            self.assertNotRegex(f.read(), r"\btex\b|LaTeX|_writing|_related-work")

    def test_bad_bibtool_settings_are_rejected(self):
        for change in ({"bibtool": {"gitlab_host": ["gitlab.example.org"]}},
                       {"bibtool": {"gitlab_hosts": "gitlab.example.org"}},
                       {"bibtool": {"gitlab_hosts": [""]}},
                       {"bibtool": {"bst": "yes"}},
                       {"bibtool": {"user_agent": 1}},
                       {"bibtool": {"corrections": "/etc/corrections.json"}},
                       {"bibtool": {"corrections": "../corrections.json"}},
                       {"bibtool": {"corrections": "tools/bibtool/bibtool.py"}},
                       {"bibtool": []},
                       {"components": ["process"]}):  # settings without the component
            root = helpers.copy_example(self)
            cfg = load(os.path.join(root, "workflow.json"))
            cfg.update(change)
            write(os.path.join(root, "workflow.json"), json.dumps(cfg))
            code, out = helpers.sync(root, "--from", helpers.REPO)
            self.assertEqual(code, 2, (change, out))

    def test_manifest_paths_stay_inside_the_project(self):
        for dest in ("../x", "/etc/x", "a/../../x", "workflow.json", "workflow.lock"):
            with self.assertRaises(sync_mod.Error, msg=dest):
                sync_mod.check_dest(dest)
        sync_mod.check_dest("workflow/AGENTS.md")


class BibtoolComponentTest(unittest.TestCase):
    def config(self, root):
        return load(os.path.join(root, "workflow.json"))

    def resync(self, root, cfg):
        write(os.path.join(root, "workflow.json"), json.dumps(cfg))
        return helpers.sync(root, "--from", helpers.REPO)

    def test_tool_is_copied_verbatim(self):
        for name in ("bibtool.py", "test_bibtool.py"):
            with open(os.path.join(helpers.REPO, "bibtool", name), "rb") as f:
                want = f.read()
            with open(os.path.join(helpers.EXAMPLE, "tools", "bibtool", name), "rb") as f:
                self.assertEqual(f.read(), want, name)

    def test_bst_only_when_the_project_asks(self):
        root = helpers.copy_example(self)
        bst = os.path.join(root, "tex", "bib", "workflow-plainnat.bst")
        self.assertTrue(os.path.exists(bst))
        cfg = self.config(root)
        cfg["bibtool"]["bst"] = False
        code, out = self.resync(root, cfg)
        self.assertEqual(code, 0, out)
        # The tex files name the style, so they change too (TexComponentTest).
        self.assertRegex(out, r"\d+ written, 1 removed")
        self.assertFalse(os.path.exists(bst))
        del cfg["bibtool"]["bst"]
        code, out = self.resync(root, cfg)
        self.assertIn("0 written, 0 removed", out)
        code, out = helpers.sync(root, "--check")
        self.assertEqual(code, 0, out)

    def test_run_time_settings_need_no_sync(self):
        # bibtool reads them itself; only bst changes what sync writes.
        root = helpers.copy_example(self)
        cfg = self.config(root)
        cfg["bibtool"]["gitlab_hosts"] = ["gitlab.example.org"]
        cfg["bibtool"]["user_agent"] = "other-bibtool/1"
        cfg["bibtool"]["corrections"] = "tex/bib/other.json"
        write(os.path.join(root, "workflow.json"), json.dumps(cfg))
        code, out = helpers.sync(root, "--check")
        self.assertEqual(code, 0, out)
        cfg["bibtool"]["bst"] = False
        write(os.path.join(root, "workflow.json"), json.dumps(cfg))
        code, out = helpers.sync(root, "--check")
        self.assertEqual(code, 1, out)
        self.assertIn("settings changed since the last sync", out)

    def test_config_hash_unchanged_without_bibtool_settings(self):
        # Projects that synced before the bibtool settings existed keep their lock.
        cfg = {"name": "n", "owner": "o", "bib": "b.bib", "check_command": "c",
               "components": ["process"], "ci": {"jobs": []}}
        rendering = {k: v for k, v in cfg.items() if k != "ci"}
        text = json.dumps(rendering, sort_keys=True, separators=(",", ":"))
        self.assertEqual(sync_mod.config_hash(cfg), sync_mod.sha256(text.encode("utf-8")))

    def test_if_names_a_setting_that_chooses_files(self):
        self.assertTrue(sync_mod.setting({"bibtool": {"bst": True}}, "bibtool.bst"))
        self.assertFalse(sync_mod.setting({}, "bibtool.bst"))
        for name in ("bibtool.corrections", "name", "examples.topic"):
            with self.assertRaises(sync_mod.Error, msg=name):
                sync_mod.setting({}, name)


class TexComponentTest(unittest.TestCase):
    def setUp(self):
        self.manifest = load(os.path.join(helpers.REPO, "manifest.json"))
        self.entries = self.manifest["components"]["tex"]["files"]

    def config(self, **change):
        cfg = load(os.path.join(helpers.EXAMPLE, "workflow.json"))
        cfg.update(change)
        return cfg

    def render(self, cfg):
        return sync_mod.render_all(helpers.REPO, cfg)[0]

    def test_the_sty_takes_the_project_name(self):
        files = self.render(self.config(name="proj", bib="tex/bib/refs.bib"))
        self.assertIn("tex/preamble/proj.sty", files)
        self.assertNotIn("tex/preamble/example.sty", files)
        sty = files["tex/preamble/proj.sty"].decode("utf-8")
        self.assertIn("\\ProvidesPackage{proj}", sty)
        self.assertIn("\\newcommand\\proj@topic[1]", sty)
        self.assertIn("\\IfFileExists{proj-local.sty}{\\RequirePackage{proj-local}}{}", sty)
        driver = files["tex/preamble/shard-driver.tex"].decode("utf-8")
        self.assertIn("\\usepackage{proj}\n", driver)
        self.assertIn("\\bibliography{refs}\n", driver)
        self.assertIn("BIB     := bib/refs.bib\n", files["tex/Makefile"].decode("utf-8"))

    def test_the_bibliography_style_follows_bst(self):
        cfg = self.config()
        files = self.render(cfg)
        self.assertIn(b"\\bibliographystyle{workflow-plainnat}",
                      files["tex/preamble/shard-driver.tex"])
        self.assertIn(b"`bib/workflow-plainnat.bst` is `plainnat`", files["tex/AGENTS.md"])
        cfg["bibtool"]["bst"] = False
        files = self.render(cfg)
        self.assertIn(b"\\bibliographystyle{plainnat}", files["tex/preamble/shard-driver.tex"])
        self.assertIn(b"'\\bibliographystyle{plainnat}'", files["tex/Makefile"])
        self.assertNotIn(b"workflow-plainnat.bst` is", files["tex/AGENTS.md"])
        self.assertIn(b"gives\n`workflow-plainnat`", files["tex/AGENTS.md"])
        self.assertNotIn("tex/bib/workflow-plainnat.bst", files)

    def test_tex_settings_are_checked(self):
        for change in ({"components": ["process", "tex"], "bibtool": None},  # without bibtool
                       {"name": "my-project"}, {"name": "proj2"},    # LaTeX macro names
                       {"bib": "refs/example.bib"}, {"bib": "tex/bib/sub/example.bib"}):
            root = helpers.copy_example(self)
            cfg = load(os.path.join(root, "workflow.json"))
            cfg.update(change)
            cfg = {k: v for k, v in cfg.items() if v is not None}
            write(os.path.join(root, "workflow.json"), json.dumps(cfg))
            code, out = helpers.sync(root, "--from", helpers.REPO)
            self.assertEqual(code, 2, (change, out))
            self.assertIn("tex component", out, change)

    def test_latex_braces_are_never_substituted_silently(self):
        v = sync_mod.values(self.config(), self.manifest)
        latex = "\\def\\x{{A}}\\def\\y{{\\z}}\\def\\w{{ a }}\\def\\v{{}}\\def\\u{{1}}"
        self.assertEqual(sync_mod.render(latex + "\\usepackage{{{name}}}", v, "t"),
                         latex + "\\usepackage{example}")
        # A lower-case word in double braces would be a placeholder: an unknown
        # one stops the sync rather than being filled or dropped.
        with self.assertRaises(sync_mod.Error):
            sync_mod.render("\\def\\x{{a}}", v, "t")

    def test_rendered_files_are_their_source_with_placeholders_filled(self):
        # LaTeX, Make, awk and Perl files hold only these placeholders and no
        # sections, so the rendered file is the source with each replaced, and
        # nothing else changed. Files with render false hold none at all.
        simple = {"name": "example", "bib_stem": "example", "bib_style": "workflow-plainnat"}
        files = self.render(self.config())
        for entry in self.entries:
            with open(os.path.join(helpers.REPO, entry["src"]), encoding="utf-8") as f:
                src = f.read()
            tags = set(m.group(0) for m in sync_mod.TAG.finditer(src))
            if entry.get("render", True) is False:
                self.assertEqual(tags, set(), entry["src"])
                continue
            self.assertTrue(tags, entry["src"] + ": no placeholder; use render false")
            if entry["src"].endswith(".md"):
                continue
            self.assertLessEqual(tags, set("{{%s}}" % k for k in simple), entry["src"])
            want = src
            for k, val in simple.items():
                want = want.replace("{{%s}}" % k, val)
            dest = sync_mod.render(entry["dest"], {"name": "example"}, "t")
            self.assertEqual(files[dest].decode("utf-8"), want, entry["src"])

    GUIDES = ("AGENTS.md", "STYLE.md", "WORKFLOW.md", "REFERENCES.md")

    def guides(self, files):
        return {g: files["tex/" + g].decode("utf-8") for g in self.GUIDES}

    def test_the_guides_read_without_companions(self):
        # The guides are the same text whether or not a project has seeded
        # its companions, so each names them as optional and leaves no
        # placeholder or empty slot.
        guides = self.guides(self.render(self.config()))
        for name, text in guides.items():
            self.assertNotIn("{{", text, name)
            self.assertNotIn("()", text, name)
        self.assertIn("`tex/STYLE-project.md` when it has one", guides["STYLE.md"])
        self.assertIn("`tex/WORKFLOW-project.md` when it has one", guides["WORKFLOW.md"])
        self.assertIn("`STYLE-project.md`, `WORKFLOW-project.md`, if present", guides["AGENTS.md"])
        self.assertIn("`preamble/example-local.sty`, if\n  present", guides["AGENTS.md"])
        self.assertIn("`texlive-packages-project.txt`, if present", guides["AGENTS.md"])
        sty = self.render(self.config())["tex/preamble/example.sty"].decode("utf-8")
        self.assertIn("\\IfFileExists{example-local.sty}", sty)

    def test_the_guides_point_to_the_companions(self):
        # example/ seeds each companion the guides name, at the path they
        # give, and sync's output names them all.
        tex = os.path.join(helpers.EXAMPLE, "tex")
        files = self.render(self.config())
        guides = self.guides(files)
        for path, guide in (("STYLE-project.md", "STYLE.md"),
                            ("WORKFLOW-project.md", "WORKFLOW.md"),
                            ("preamble/example-local.sty", "AGENTS.md"),
                            ("texlive-packages-project.txt", "AGENTS.md")):
            self.assertIn(path, guides[guide], path)
            self.assertNotIn("tex/" + path, files, "a companion is never managed: " + path)
        for path in ("STYLE-project.md", "WORKFLOW-project.md", "preamble/example-local.sty"):
            self.assertTrue(os.path.exists(os.path.join(tex, path)), path)
        with open(os.path.join(tex, "preamble", "example-local.sty")) as f:
            self.assertIn("\\newcommand{\\orient}", f.read())
        with open(os.path.join(tex, "shards", "example", "long.tex")) as f:
            self.assertIn("\\orient(a, b, c)", f.read())
        self.assertIn("texlive-packages-project.txt",
                      files["tex/texlive-packages.txt"].decode("utf-8"))

    def test_the_moved_repository_slot_takes_a_bare_example(self):
        cfg = self.config()
        cfg["examples"] = {"moved_repository": "`{Old}`, now at `github.com/x/y`",
                           "two_names": "Bowyer and Watson"}
        files = self.render(cfg)
        refs = files["tex/REFERENCES.md"].decode("utf-8")
        self.assertIn("  carries its history (for example,\n"
                      "  `{Old}`, now at `github.com/x/y`).\n"
                      "  Without a `CITATION.cff`", refs)
        self.assertIn('"Bowyer and Watson"', files["tex/STYLE.md"].decode("utf-8"))
        default = self.render(self.config())["tex/REFERENCES.md"].decode("utf-8")
        self.assertIn("  carries its history.\n  Without a `CITATION.cff`", default)
        self.assertNotIn("history (for example", default)


class ManifestTest(unittest.TestCase):
    def test_every_managed_markdown_file_says_it_is_managed(self):
        # Fixtures are exempt: they are responses saved as fetched.
        manifest = load(os.path.join(helpers.REPO, "manifest.json"))
        for comp in manifest["components"].values():
            for entry in comp["files"]:
                if "/fixtures/" in entry["src"]:
                    continue
                with open(os.path.join(helpers.REPO, entry["src"]), encoding="utf-8") as f:
                    head = f.read(2000)
                self.assertIn("managed by sally_workflow", head.lower(), entry["src"])


if __name__ == "__main__":
    unittest.main()
