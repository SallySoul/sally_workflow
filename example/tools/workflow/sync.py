#!/usr/bin/env python3
# Managed by sally_workflow (https://github.com/SallySoul/sally_workflow):
# do not edit it here; change it there and run tools/workflow/sync.py.
"""Keep a project's managed workflow files equal to sally_workflow's.

    python3 tools/workflow/sync.py --from <path or URL> [--rev <commit>]
    python3 tools/workflow/sync.py --check

--from renders every managed file for this project (workflow.json), writes
them and records them in workflow.lock: the source commit, a hash of the
settings that rendering reads, and a hash of every file as written. It
refuses to overwrite a managed file that no longer matches the lock (a
local edit) or an existing file it has not written before, and prints the
diff, so the edit is taken upstream first; --force overwrites them anyway,
which the first sync of an existing project needs.

--check is offline. It fails if workflow.json's rendering settings changed
since the last sync, if a managed file is missing or differs from the hash
in the lock, or if the lock's commit is not a clean commit of the source
("-dirty": rendered from uncommitted files). CI runs it
(tools/workflow/ci.py, job `workflow`).

Sync writes only the files the manifest names, and removes only files
that an earlier sync wrote and that are unedited. Every path, in the
manifest or in the lock, must be a plain relative path inside the project
and not workflow.json or workflow.lock; otherwise sync writes nothing,
even with --force. It never commits, pushes or opens a PR.

Standard library only; runs under macOS's /usr/bin/python3 (3.9).

Exit status: 0 on success, 1 if --check fails or a local edit blocks a
sync, 2 for a usage or configuration error.
"""

import argparse
import difflib
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

CONFIG = "workflow.json"
LOCK = "workflow.lock"
MANIFEST = "manifest.json"

# Placeholders take the form {{name}}, {{ex.slot}}; {{#key}}...{{/key}}
# renders its contents only if the key is set, {{^key}}...{{/key}} only
# if it is not. A section tag alone on its line takes the line with it.
# Only lower-case names are placeholders, and an unknown one is an error,
# so LaTeX in a rendered file never changes silently: {{A}}, {{\x}}, {{ a }}
# and {{}} pass through, and {{a}} stops the sync.
TAG = re.compile(r"\{\{([#^/]?)([a-z_][a-z0-9_]*(?:\.[a-z_][a-z0-9_]*)?)\}\}")
STANDALONE = re.compile(r"^[ \t]*(\{\{[#^/][a-z_][a-z0-9_.]*\}\})[ \t]*\n", re.M)

# Settings in workflow.json. "ci" is read by ci.py, and "bibtool" by
# tools/bibtool/bibtool.py at run time, apart from "bst", which chooses a
# managed file (a manifest entry's "if").
REQUIRED = ("name", "owner", "bib", "check_command", "components")
OPTIONAL = ("legacy_before", "examples", "ci", "bibtool")
BIBTOOL = {"user_agent": str, "gitlab_hosts": list, "corrections": str, "bst": bool}
RENDERING_BIBTOOL = ("bst",)
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
# The tex component names LaTeX macros after the project (\<name>@topic),
# and its build finds the bibliography as tex/bib/<stem>.bib.
TEX_NAME = re.compile(r"^[a-z]+$")
TEX_BIB = re.compile(r"^tex/bib/([A-Za-z0-9_-]+)\.bib$")


class Error(Exception):
    """A usage or configuration error (exit status 2)."""


def sha256(data):
    return "sha256:" + hashlib.sha256(data).hexdigest()


# --- Project -----------------------------------------------------------


def find_root(start):
    """The nearest directory at or above `start` holding workflow.json."""
    d = os.path.abspath(start)
    while True:
        if os.path.isfile(os.path.join(d, CONFIG)):
            return d
        parent = os.path.dirname(d)
        if parent == d:
            raise Error("no %s here or in a parent directory" % CONFIG)
        d = parent


def load_json(path, what):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        raise Error("%s not found: %s" % (what, path))
    except ValueError as e:
        raise Error("%s is not valid JSON (%s): %s" % (what, e, path))


def load_config(root):
    config = load_json(os.path.join(root, CONFIG), CONFIG)
    if not isinstance(config, dict):
        raise Error("%s must hold an object" % CONFIG)
    for key in REQUIRED:
        if key not in config:
            raise Error("%s lacks %r" % (CONFIG, key))
    for key in config:
        if key not in REQUIRED and key not in OPTIONAL:
            raise Error("%s: unknown setting %r" % (CONFIG, key))
    for key in ("name", "owner", "bib", "check_command"):
        if not isinstance(config[key], str) or not config[key]:
            raise Error("%s: %r must be a non-empty string" % (CONFIG, key))
    lb = config.get("legacy_before")
    if lb is not None and (not isinstance(lb, str) or not DATE.match(lb)):
        raise Error("%s: legacy_before must be a date, YYYY-MM-DD" % CONFIG)
    comps = config["components"]
    if not isinstance(comps, list) or not all(isinstance(c, str) for c in comps):
        raise Error("%s: components must be a list of names" % CONFIG)
    ex = config.get("examples", {})
    if not isinstance(ex, dict) or not all(isinstance(v, str) for v in ex.values()):
        raise Error("%s: examples must map slot names to text" % CONFIG)
    check_bibtool(config)
    check_tex(config)
    return config


def check_tex(config):
    """What the tex component's files assume of the project."""
    if "tex" not in config["components"]:
        return
    if "bibtool" not in config["components"]:
        raise Error("%s: the tex component needs the bibtool component (its Makefile runs bibtool)" % CONFIG)
    if not TEX_NAME.match(config["name"]):
        raise Error(
            "%s: with the tex component, name must be lower-case letters only "
            "(it names LaTeX macros), not %r" % (CONFIG, config["name"])
        )
    if not TEX_BIB.match(config["bib"]):
        raise Error(
            "%s: with the tex component, bib must be tex/bib/<stem>.bib (the "
            "build finds it there), not %r" % (CONFIG, config["bib"])
        )


def check_bibtool(config):
    """The shape of the bibtool settings; bibtool checks their values too."""
    if "bibtool" not in config:
        return
    bt = config["bibtool"]
    if "bibtool" not in config["components"]:
        raise Error("%s: bibtool settings without the bibtool component" % CONFIG)
    if not isinstance(bt, dict):
        raise Error("%s: bibtool must be an object" % CONFIG)
    for key, value in bt.items():
        if key not in BIBTOOL:
            raise Error(
                "%s: unknown bibtool setting %r (settings: %s)"
                % (CONFIG, key, ", ".join(BIBTOOL))
            )
        if not isinstance(value, BIBTOOL[key]):
            raise Error("%s: bibtool.%s must be a %s" % (CONFIG, key, BIBTOOL[key].__name__))
    hosts = bt.get("gitlab_hosts", [])
    if not all(isinstance(h, str) and h for h in hosts):
        raise Error("%s: bibtool.gitlab_hosts must be a list of host names" % CONFIG)
    if "corrections" in bt:
        check_dest(bt["corrections"], CONFIG + " (bibtool.corrections)")


def config_hash(config):
    """Hash of the settings rendering reads: ci is left out, and of bibtool
    only what chooses files (bibtool reads the rest at run time)."""
    rendering = {k: v for k, v in config.items() if k not in ("ci", "bibtool")}
    bt = {k: v for k, v in config.get("bibtool", {}).items() if k in RENDERING_BIBTOOL}
    if bt:
        rendering["bibtool"] = bt
    text = json.dumps(rendering, sort_keys=True, separators=(",", ":"))
    return sha256(text.encode("utf-8"))


def load_lock(root):
    path = os.path.join(root, LOCK)
    if not os.path.exists(path):
        return None
    lock = load_json(path, LOCK)
    if not isinstance(lock, dict) or not isinstance(lock.get("files"), dict):
        raise Error("%s has no files table" % LOCK)
    for dest, digest in lock["files"].items():
        check_dest(dest, LOCK)
        if not isinstance(digest, str):
            raise Error("%s: the hash of %s is not a string" % (LOCK, dest))
    return lock


def dump_lock(lock):
    return (json.dumps(lock, indent=2, sort_keys=True) + "\n").encode("utf-8")


def read_bytes(path):
    """The file's bytes, None if there is none; a directory is an error."""
    if os.path.isdir(path):
        raise Error("%s is a directory, where a managed file belongs" % path)
    try:
        with open(path, "rb") as f:
            return f.read()
    except FileNotFoundError:
        return None
    except NotADirectoryError:
        raise Error("a parent of %s is a file, where a directory belongs" % path)


def inside(root, dest):
    """Refuse a path that leaves the project through a symbolic link."""
    real_root = os.path.realpath(root)
    real = os.path.realpath(os.path.join(root, dest))
    if not real.startswith(real_root + os.sep):
        raise Error("%s leads outside the project (%s)" % (dest, real))


def check_dest(dest, where="the manifest"):
    """A managed path must stay inside the project and off its settings."""
    if not isinstance(dest, str) or not dest:
        raise Error("%s names a path sync may not write: %r" % (where, dest))
    norm = os.path.normpath(dest)
    if (
        os.path.isabs(dest)
        or norm != dest
        or norm.startswith("..")
        or "\\" in dest
        or dest in (CONFIG, LOCK)
    ):
        raise Error("%s names a path sync may not write: %r" % (where, dest))


# --- Rendering ---------------------------------------------------------


def values(config, defaults):
    examples = dict(defaults)
    for slot, text in config.get("examples", {}).items():
        if slot not in defaults:
            raise Error(
                "%s: unknown example slot %r (slots: %s)"
                % (CONFIG, slot, ", ".join(sorted(defaults)))
            )
        examples[slot] = text
    v = {k: config[k] for k in ("name", "owner", "bib", "check_command")}
    v["legacy_before"] = config.get("legacy_before") or ""
    # Derived values: the .bib's name without directory or extension (as
    # \bibliography names it), and the bibliography style the tex files use.
    v["bib_stem"] = os.path.splitext(os.path.basename(config["bib"]))[0]
    bst = config.get("bibtool", {}).get("bst") is True
    v["bibtool.bst"] = "true" if bst else ""
    v["bib_style"] = "workflow-plainnat" if bst else "plainnat"
    for slot, text in examples.items():
        v["ex." + slot] = text
    return v


def render(text, v, where):
    """Fill the placeholders of `text`; an unknown one is an error."""
    text = STANDALONE.sub(r"\1", text)
    out = []
    # Stack of (key, inverted, rendering-before-this-section).
    stack = []
    emitting = [True]
    pos = 0
    for m in TAG.finditer(text):
        if emitting[-1]:
            out.append(text[pos : m.start()])
        pos = m.end()
        kind, key = m.group(1), m.group(2)
        if key not in v:
            raise Error("%s: unknown placeholder {{%s%s}}" % (where, kind, key))
        if kind in ("#", "^"):
            shown = bool(v[key]) if kind == "#" else not v[key]
            stack.append(key)
            emitting.append(emitting[-1] and shown)
        elif kind == "/":
            if not stack or stack[-1] != key:
                raise Error("%s: {{/%s}} closes no open section" % (where, key))
            stack.pop()
            emitting.pop()
        elif emitting[-1]:
            out.append(v[key])
    if stack:
        raise Error("%s: section {{#%s}} is not closed" % (where, stack[-1]))
    out.append(text[pos:])
    return "".join(out)


def render_all(source, config):
    """Every managed file for this project: {dest: bytes}."""
    manifest = load_json(os.path.join(source, MANIFEST), "the source's " + MANIFEST)
    comps = manifest["components"]
    for c in config["components"]:
        if c not in comps or comps[c].get("always"):
            raise Error(
                "%s: unknown component %r (components: %s)"
                % (CONFIG, c, ", ".join(k for k in comps if not comps[k].get("always")))
            )
    v = values(config, manifest.get("examples", {}))
    files, sources = {}, [MANIFEST]
    for name, comp in comps.items():
        if not comp.get("always") and name not in config["components"]:
            continue
        for entry in comp["files"]:
            # A destination may hold a placeholder: tex/preamble/{{name}}.sty.
            dest = render(entry["dest"], v, MANIFEST)
            check_dest(dest)
            if "if" in entry and not setting(config, entry["if"]):
                continue
            sources.append(entry["src"])
            data = read_bytes(os.path.join(source, entry["src"]))
            if data is None:
                raise Error("the source lacks %s" % entry["src"])
            if entry.get("render", True):
                data = render(data.decode("utf-8"), v, entry["src"]).encode("utf-8")
            files[dest] = data
    corrections = config.get("bibtool", {}).get("corrections")
    if corrections in files:
        raise Error("%s: bibtool.corrections names a managed file, %s" % (CONFIG, corrections))
    return files, sources


def setting(config, name):
    """The value of a manifest entry's "if": a setting such as bibtool.bst,
    which a project sets to true to receive the file."""
    section, _, key = name.partition(".")
    if section != "bibtool" or key not in RENDERING_BIBTOOL:
        raise Error("the manifest's \"if\" names no setting that chooses files: %r" % name)
    return config.get(section, {}).get(key, False) is True


# --- Source ------------------------------------------------------------


def git(args, cwd=None):
    return subprocess.run(
        ["git"] + args, cwd=cwd, check=True, capture_output=True, text=True
    ).stdout.strip()


def fetch_source(src, rev, tmp):
    """Return (directory, commit, local) for --from and --rev.

    A local checkout without --rev is read as it is; its commit is that of
    HEAD, marked "-dirty" later if a file rendering read is uncommitted.
    """
    if os.path.isdir(src) and rev is None:
        try:
            commit = git(["rev-parse", "HEAD"], cwd=src)
        except (subprocess.CalledProcessError, FileNotFoundError):
            commit = "unknown"
        return src, commit, True
    dest = os.path.join(tmp, "source")
    try:
        git(["clone", "--quiet", "--no-checkout", src, dest])
        git(["checkout", "--quiet", "--detach", rev or "HEAD"], cwd=dest)
        return dest, git(["rev-parse", "HEAD"], cwd=dest), False
    except subprocess.CalledProcessError as e:
        raise Error("cannot get %s at %s: %s" % (src, rev or "HEAD", e.stderr.strip()))


# --- Commands ----------------------------------------------------------


def diff(path, old, new):
    lines = difflib.unified_diff(
        old.decode("utf-8", "replace").splitlines(True),
        new.decode("utf-8", "replace").splitlines(True),
        "a/" + path + " (this project)",
        "b/" + path + " (sally_workflow)",
    )
    return "".join(lines)


def sync(root, src, rev, force, out=sys.stdout):
    config = load_config(root)
    lock = load_lock(root) or {"files": {}}
    locked = lock["files"]
    tmp = tempfile.mkdtemp(prefix="sally-sync-")
    try:
        source, commit, local = fetch_source(src, rev, tmp)
        rendered, sources = render_all(source, config)
        if local and commit != "unknown":
            if git(["status", "--porcelain", "--"] + sources, cwd=source):
                commit += "-dirty"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    for dest in set(rendered) | set(locked):
        inside(root, dest)
    writes, removes, blocked = [], [], []
    for dest in sorted(rendered):
        new = rendered[dest]
        old = read_bytes(os.path.join(root, dest))
        if old == new:
            continue
        if old is not None and sha256(old) != locked.get(dest):
            blocked.append((dest, old, new))
        writes.append(dest)
    for dest in sorted(set(locked) - set(rendered)):
        old = read_bytes(os.path.join(root, dest))
        if old is None:
            continue
        if sha256(old) != locked[dest]:
            blocked.append((dest, old, b""))
        removes.append(dest)

    if blocked:
        for dest, old, new in blocked:
            why = "edited here" if dest in locked else "not written by sync"
            out.write("%s: %s\n%s\n" % (dest, why, diff(dest, old, new)))
        if not force:
            out.write(
                "sync: %d file(s) would lose local text; take the change to "
                "sally_workflow first, or pass --force. Nothing written.\n"
                % len(blocked)
            )
            return 1

    for dest in writes:
        path = os.path.join(root, dest)
        os.makedirs(os.path.dirname(path) or root, exist_ok=True)
        with open(path, "wb") as f:
            f.write(rendered[dest])
    for dest in removes:
        os.remove(os.path.join(root, dest))
    new_lock = {
        "rev": commit,
        "config": config_hash(config),
        "files": {d: sha256(rendered[d]) for d in sorted(rendered)},
    }
    with open(os.path.join(root, LOCK), "wb") as f:
        f.write(dump_lock(new_lock))
    out.write(
        "sync: %d managed file(s) at %s; %d written, %d removed.\n"
        % (len(rendered), commit, len(writes), len(removes))
    )
    return 0


def check(root, out=sys.stdout):
    config = load_config(root)
    lock = load_lock(root)
    if lock is None:
        out.write("sync --check: no %s; run sync --from first.\n" % LOCK)
        return 1
    problems = []
    rev = str(lock.get("rev", ""))
    if not rev or rev.endswith("-dirty") or rev == "unknown":
        problems.append(
            "%s: rev %r is not a commit of sally_workflow; sync again from a "
            "committed source" % (LOCK, rev)
        )
    if lock.get("config") != config_hash(config):
        problems.append(
            "%s: settings changed since the last sync; run sync --from" % CONFIG
        )
    for dest, want in sorted(lock["files"].items()):
        inside(root, dest)
        data = read_bytes(os.path.join(root, dest))
        if data is None:
            problems.append("%s: missing" % dest)
        elif sha256(data) != want:
            problems.append(
                "%s: edited here; managed files change only in sally_workflow" % dest
            )
    if problems:
        for p in problems:
            out.write("sync --check: %s\n" % p)
        return 1
    out.write(
        "sync --check: %d managed file(s) match %s (%s).\n"
        % (len(lock["files"]), LOCK, lock.get("rev", "?"))
    )
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(
        prog="sync.py",
        description=__doc__.split("\n\n")[0],
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__.split("\n\n", 1)[1],
    )
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--from", dest="src", metavar="PATH_OR_URL",
                      help="sally_workflow checkout or clone URL to sync from")
    mode.add_argument("--check", action="store_true",
                      help="check the managed files against workflow.lock (offline)")
    p.add_argument("--rev", help="commit of the source to use (default: its HEAD)")
    p.add_argument("--force", action="store_true",
                   help="overwrite managed files even where edited here")
    p.add_argument("--root", help="project root (default: nearest directory with workflow.json)")
    args = p.parse_args(argv)
    if args.check and (args.rev or args.force):
        p.error("--rev and --force go with --from")
    try:
        root = os.path.abspath(args.root) if args.root else find_root(os.getcwd())
        if args.check:
            return check(root)
        return sync(root, args.src, args.rev, args.force)
    except Error as e:
        sys.stderr.write("sync: %s\n" % e)
        return 2


if __name__ == "__main__":
    sys.exit(main())
