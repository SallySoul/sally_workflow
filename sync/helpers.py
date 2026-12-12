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
        args, cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True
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
