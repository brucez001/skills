"""Helpers shared by the test_mem_* tests. Builds throwaway git repositories."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "plugins" / "bstack" / "skills" / "mem-update"
SCRIPTS = SKILL / "scripts"

GIT_ENV = {
    "GIT_AUTHOR_NAME": "Test",
    "GIT_AUTHOR_EMAIL": "test@example.com",
    "GIT_COMMITTER_NAME": "Test",
    "GIT_COMMITTER_EMAIL": "test@example.com",
}


def git(repo, *args):
    env = {**os.environ, **GIT_ENV}
    proc = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, env=env)
    if proc.returncode != 0:
        raise AssertionError(f"git {' '.join(args)} failed: {proc.stderr}")
    return proc.stdout.strip()


def write(repo, rel, text):
    path = Path(repo) / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def commit(repo, rel, text, message="change"):
    write(repo, rel, text)
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", message)
    return git(repo, "rev-parse", "HEAD")


def make_repo(root):
    """A repository with a committed, minimal memory folder."""
    repo = Path(root) / "project"
    repo.mkdir()
    git(repo, "init", "-q", "-b", "main")
    write(repo, "README.md", "# Project\n")
    write(repo, ".agents/memory/MEMORY.md", "# Project memory\n\n## Read first\n\n1. This file.\n")
    write(repo, ".agents/memory/.gitignore", ".state/\n")
    write(repo, ".agents/memory/state.md", "# State\n\nNothing yet.\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "init")
    return repo


def note(kind="state", date="2026-11-18", source="the chat", body="Something happened."):
    return f"---\nkind: {kind}\ndate: {date}\nsource: {source}\n---\n{body}\n"


def run_script(name, repo, *args, env=None):
    full_env = {**os.environ, **GIT_ENV, **(env or {})}
    proc = subprocess.run(
        [sys.executable, str(SCRIPTS / name), "--repo", str(repo), *args],
        capture_output=True,
        text=True,
        env=full_env,
    )
    data = None
    if proc.stdout.strip():
        data = json.loads(proc.stdout)
    return proc.returncode, data, proc.stderr


_last_run = {}


def changes(repo, *args, env=None):
    """Run changes.py. A plain collect remembers its run ID; --ack, --discard
    and --fail reuse the latest one for the repo unless the test passes --run."""
    if "--run" not in args and any(a in args for a in ("--ack", "--discard")):
        args = (*args, "--run", _last_run.get(str(repo), ""))
    code, data, err = run_script("changes.py", repo, *args, env=env)
    if not args and data and "run_id" in data:
        _last_run[str(repo)] = data["run_id"]
    return code, data, err


def check(repo, *args, env=None):
    """Run check.py against the latest run for the repo unless the test passes --run."""
    if "--run" not in args:
        args = ("--run", _last_run.get(str(repo), ""), *args)
    return run_script("check.py", repo, *args, env=env)


def mem_path(repo, *parts):
    return Path(repo, ".agents", "memory", *parts)


def stage(repo, rel, text, run_id=None):
    run_id = run_id or _last_run[str(repo)]
    return write(repo, f".agents/memory/.state/runs/{run_id}/stage/{rel}", text)


class RepoCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name).resolve()
        self.repo = make_repo(self.tmp)
        self.mem = self.repo / ".agents" / "memory"

    def start_run(self):
        code, data, err = changes(self.repo)
        self.assertIn(code, (0, 10), err)
        return data
