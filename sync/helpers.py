"""Shared by the tests: paths, running the tools, copying example/."""

import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXAMPLE = os.path.join(REPO, "example")
SYNC = os.path.join(REPO, "sync", "sync.py")
CI = os.path.join(REPO, "sync", "ci.py")


def run(args, cwd=None, env=None):
    """Run a command; return (exit status, stdout + stderr)."""
    r = subprocess.run(
        args, cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT, text=True
    )
    return r.returncode, r.stdout


def sync(root, *args):
    return run([sys.executable, SYNC, "--root", root] + list(args))


def copy_example(test):
    """A copy of example/ in a temporary directory removed after `test`."""
    tmp = tempfile.mkdtemp(prefix="sally-test-")
    test.addCleanup(shutil.rmtree, tmp, True)
    dest = os.path.join(tmp, "example")
    shutil.copytree(EXAMPLE, dest, ignore=shutil.ignore_patterns("build", "__pycache__"))
    return dest


def committed_source():
    """A temporary git repository holding this checkout's files, uncommitted
    edits included, in one commit: a source whose lock names a clean commit.
    The caller removes it."""
    tmp = tempfile.mkdtemp(prefix="sally-source-")
    listed = subprocess.run(["git", "ls-files", "-co", "--exclude-standard", "-z"], cwd=REPO,
                            check=True, stdout=subprocess.PIPE).stdout.decode("utf-8")
    for rel in filter(None, listed.split("\0")):
        src = os.path.join(REPO, rel)
        if not os.path.isfile(src):
            continue
        dest = os.path.join(tmp, rel)
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        shutil.copy2(src, dest)
    for args in (["init", "--quiet", "-b", "main"], ["add", "-A"],
                 ["-c", "user.name=test", "-c", "user.email=test@example.org",
                  "commit", "--quiet", "-m", "source"]):
        subprocess.run(["git"] + args, cwd=tmp, check=True)
    return tmp


def init(root, source, *args):
    """sync.py --init in `root`, a new git repository."""
    os.makedirs(root, exist_ok=True)
    subprocess.run(["git", "init", "--quiet", "-b", "main"], cwd=root, check=True)
    return run([sys.executable, SYNC, "--init", "--from", source, "--root", root] + list(args))


def stub_make_env(test):
    """An environment whose `make` succeeds at once, for runs of ci.py that
    test the runner rather than the tex build (the tex job calls make)."""
    bin_dir = tempfile.mkdtemp(prefix="sally-bin-")
    test.addCleanup(shutil.rmtree, bin_dir, True)
    path = os.path.join(bin_dir, "make")
    with open(path, "w") as f:
        f.write("#!/bin/sh\nexit 0\n")
    os.chmod(path, 0o755)
    return dict(os.environ, PATH=bin_dir + os.pathsep + os.environ.get("PATH", ""))


def texlive_year():
    """The TeX Live year of the pdflatex on PATH, or None."""
    try:
        r = subprocess.run(["pdflatex", "--version"], stdout=subprocess.PIPE,
                           stderr=subprocess.DEVNULL, text=True)
    except OSError:
        return None
    import re
    m = re.search(r"\(TeX Live (\d+)", r.stdout)
    return m.group(1) if m else None


def tree(root):
    """{relative path: bytes} of every file under root."""
    files = {}
    for d, dirs, names in os.walk(root):
        dirs[:] = [x for x in dirs if x not in ("build", "__pycache__", ".git")]
        for n in names:
            path = os.path.join(d, n)
            with open(path, "rb") as f:
                files[os.path.relpath(path, root)] = f.read()
    return files


def load_tool(name):
    """Import sync/<name>.py as a module (the package is also called sync)."""
    spec = importlib.util.spec_from_file_location(
        "sally_" + name, os.path.join(REPO, "sync", name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module
