#!/usr/bin/env python3
"""Collect what is new for mem-update and manage its checkpoint.

  changes.py [--repo PATH]   print JSON of what is new since the checkpoint.
                             Starts a run of its own: prints run_id and the
                             run's stage_dir, and records a hash of every
                             memory file plus the inbox notes seen. Other
                             runs are never touched.
  changes.py --ack --run ID  after check.py --apply passed for that run: move
                             the checkpoint to the run's head, delete the
                             run's recorded notes that parsed cleanly and are
                             unchanged, update the last-update line, remove
                             the run
  changes.py --fail REASON [--run ID]
                             write "Memory update failing since <date>: REASON"
                             into MEMORY.md, keeping an existing date, and
                             remove run ID
  changes.py --discard --run ID
                             remove run ID without writing anything
  changes.py --init          record the current head (or the empty history of a
                             repository with no commit) as the checkpoint when
                             there is none yet

Exit codes: 0 work to do (or the other mode succeeded), 10 nothing new,
1 error. Memory lives in the main checkout, also when run from a worktree.
"""

import argparse
import datetime
import hashlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import memlib  # noqa: E402

COMMIT_LIMIT = 100
ROOT = "root"
MEMORY_PATHSPEC = [".", ":(exclude).agents/memory"]

DEPENDENCY_NAMES = {
    "package.json", "package-lock.json", "pnpm-lock.yaml", "pnpm-workspace.yaml",
    "yarn.lock", "bun.lock", "bun.lockb", "pyproject.toml", "poetry.lock", "uv.lock",
    "Pipfile", "Pipfile.lock", "setup.py", "setup.cfg", "Cargo.toml", "Cargo.lock",
    "go.mod", "go.sum", "Gemfile", "Gemfile.lock", "Podfile", "Podfile.lock",
    "Package.swift", "Package.resolved", "build.gradle", "build.gradle.kts",
    "settings.gradle", "settings.gradle.kts", "pom.xml", "composer.json",
    "composer.lock", "mix.exs", "mix.lock", "pubspec.yaml", "pubspec.lock",
}
CONFIG_NAMES = {
    "justfile", "Justfile", "Makefile", "Dockerfile", "docker-compose.yml",
    "docker-compose.yaml", "compose.yml", "compose.yaml", ".env.example",
    ".nvmrc", ".node-version", ".tool-versions", ".npmrc", ".editorconfig",
    "biome.json", "biome.jsonc", "turbo.json", "mprocs.yaml", "knip.json",
    "codegen.ts", "relay.config.js", "app.json", "eas.json", "vercel.json",
    "netlify.toml", "fly.toml", "wrangler.toml", "supabase/config.toml",
}
CONFIG_PREFIXES = ("tsconfig", "jsconfig", ".eslintrc", ".prettierrc", "Dockerfile.")
CONFIG_SUFFIXES = (
    ".config.js", ".config.ts", ".config.mjs", ".config.cjs", ".config.json",
)
CI_PREFIXES = (
    ".github/workflows/", ".github/actions/", ".buildkite/", ".circleci/",
    ".gitlab/", ".azure-pipelines/",
)
CI_NAMES = {
    ".gitlab-ci.yml", "Jenkinsfile", "azure-pipelines.yml", "bitbucket-pipelines.yml",
    ".travis.yml", "cloudbuild.yaml", "cloudbuild.yml",
}


def classify(path):
    name = path.rsplit("/", 1)[-1]
    if path.startswith(CI_PREFIXES) or name in CI_NAMES:
        return "ci"
    if name in DEPENDENCY_NAMES or (name.startswith("requirements") and name.endswith(".txt")):
        return "dependency"
    if (
        name in CONFIG_NAMES
        or path in CONFIG_NAMES
        or name.startswith(CONFIG_PREFIXES)
        or name.endswith(CONFIG_SUFFIXES)
    ):
        return "config"
    return None


def head_of(main):
    proc = memlib.git(main, "rev-parse", "--verify", "-q", "HEAD", check=False)
    return proc.stdout.strip() if proc.returncode == 0 else None


def empty_tree(main):
    return memlib.git(main, "hash-object", "-t", "tree", "/dev/null").stdout.strip()


def effective_base(main, checkpoint, head):
    """Return (base, fresh, rewritten).

    base is a commit, ROOT (the checkpoint recorded an empty history, so every
    commit is new) or None (nothing to compare).
    """
    if head is None:
        return None, checkpoint is None, False
    if checkpoint is None:
        return head, True, False
    recorded = checkpoint.get("head")
    if not recorded:
        return ROOT, False, False
    exists = memlib.git(main, "cat-file", "-e", f"{recorded}^{{commit}}", check=False)
    if exists.returncode != 0:
        return head, True, True
    merge_base = memlib.git(main, "merge-base", recorded, head, check=False)
    if merge_base.returncode != 0:
        return head, True, True
    base = merge_base.stdout.strip()
    return base, False, base != recorded


def collect_commits(main, base, head):
    if base is None or head is None or base == head:
        return 0, []
    span = head if base == ROOT else f"{base}..{head}"
    total = int(memlib.git(main, "rev-list", "--count", span, "--", *MEMORY_PATHSPEC).stdout.strip() or 0)
    log = memlib.git(
        main, "log", f"--max-count={COMMIT_LIMIT}", "--date=short",
        "--format=%H%x1f%ad%x1f%s", span, "--", *MEMORY_PATHSPEC,
    ).stdout
    commits = []
    for line in log.splitlines():
        sha, date, subject = (line.split("\x1f") + ["", ""])[:3]
        commits.append({"sha": sha[:10], "date": date, "subject": subject})
    return total, commits


def changed_paths(main, base, head):
    """Every path a change touched, both sides of a rename or copy included."""
    left = empty_tree(main) if base == ROOT else base
    raw = memlib.git(main, "diff", "--name-status", "-z", "-M", left, head, "--", *MEMORY_PATHSPEC).stdout
    tokens = raw.split("\0")
    paths, i = [], 0
    while i < len(tokens) and tokens[i]:
        width = 2 if tokens[i][0] in "RC" else 1
        paths.extend(tokens[i + 1 : i + 1 + width])
        i += 1 + width
    return paths


def collect_files(main, base, head):
    out = {"dependency": [], "config": [], "ci": []}
    if base is None or head is None or base == head:
        return out
    for name in changed_paths(main, base, head):
        kind = classify(name)
        if kind and name not in out[kind]:
            out[kind].append(name)
    return out


def run_collect(start):
    main, mem = memlib.require_memory(start)
    state = memlib.state_dir(mem)
    head = head_of(main)
    checkpoint = memlib.load_json(state / memlib.CHECKPOINT)
    base, fresh, rewritten = effective_base(main, checkpoint, head)

    total, commits = collect_commits(main, base, head)
    files = collect_files(main, base, head)

    inbox, malformed, digests = [], [], {}
    for rel in memlib.note_files(mem):
        try:
            raw = (mem / rel).read_bytes()
        except FileNotFoundError:
            continue
        digests[rel] = hashlib.sha256(raw).hexdigest()
        meta, _body, problems = memlib.parse_note(raw.decode("utf-8", errors="replace"))
        entry = {"file": rel, "kind": meta.get("kind"), "date": meta.get("date"), "source": meta.get("source")}
        if problems:
            entry["problems"] = problems
            malformed.append(rel)
        inbox.append(entry)
    notes = sorted(digests)

    hashes = dict(digests)
    for rel in memlib.memory_files(mem):
        if rel in hashes:
            continue
        try:
            hashes[rel] = memlib.sha256(mem / rel)
        except FileNotFoundError:
            continue

    run_id = memlib.new_run_id()
    memlib.write_json(
        memlib.run_dir(mem, run_id) / memlib.RUN,
        {
            "run_id": run_id,
            "at": datetime.datetime.now().isoformat(timespec="seconds"),
            "head": head,
            "base": None if base == ROOT else base,
            "hashes": hashes,
            "inbox": notes,
            "malformed": malformed,
            "applied": False,
        },
    )

    work = bool(inbox or total or any(files.values()))
    memlib.emit(
        {
            "run_id": run_id,
            "work": work,
            "memory_root": str(mem),
            "main_checkout": str(main),
            "head": head,
            "base": None if base == ROOT else base,
            "from_root": base == ROOT,
            "fresh_checkpoint": fresh,
            "history_rewritten": rewritten,
            "inbox": inbox,
            "commits": {"total": total, "shown": commits},
            "files": files,
            "files_recorded": len(hashes),
            "stage_dir": str(memlib.stage_path(mem, run_id)),
        }
    )
    return 0 if work else 10


def run_init(start):
    main, mem = memlib.require_memory(start)
    state = memlib.state_dir(mem)
    path = state / memlib.CHECKPOINT
    created = False
    if memlib.load_json(path) is None:
        head = head_of(main)
        memlib.write_json(path, {"head": head, "updated": memlib.today()})
        created = True
    memlib.emit({"checkpoint_created": created, "memory_root": str(mem)})
    return 0


def advance_checkpoint(main, state, head):
    """Move the checkpoint to head, unless a run that finished first already went further."""
    current = memlib.load_json(state / memlib.CHECKPOINT) or {}
    recorded = current.get("head")
    if head and recorded and recorded != head:
        ahead = memlib.git(main, "merge-base", "--is-ancestor", head, recorded, check=False)
        if ahead.returncode == 0:
            return False
    memlib.write_json(state / memlib.CHECKPOINT, {"head": head, "updated": memlib.today()})
    return True


def run_ack(start, run_id):
    main, mem = memlib.require_memory(start)
    state = memlib.state_dir(mem)
    with memlib.lock(mem):
        run = memlib.load_run(mem, run_id)
        if not run.get("applied"):
            raise memlib.MemError(f"check.py --apply has not passed for run {run_id}; nothing acknowledged")

        malformed = set(run.get("malformed", []))
        deleted, kept = [], []
        for rel in run.get("inbox", []):
            path = mem / rel
            recorded = run["hashes"].get(rel)
            if rel not in malformed and path.is_file() and recorded and memlib.sha256(path) == recorded:
                path.unlink()
                deleted.append(rel)
            else:
                kept.append(rel)

        moved = advance_checkpoint(main, state, run.get("head"))
        effective = (memlib.load_json(state / memlib.CHECKPOINT) or {}).get("head")
        memlib.set_last_update(mem, memlib.today(), effective or "")
        cleared = memlib.clear_failing(mem)
        memlib.remove_run(mem, run_id)
    memlib.emit(
        {
            "run_id": run_id,
            "acknowledged_head": run.get("head"),
            "checkpoint_moved": moved,
            "deleted_notes": deleted,
            "kept_notes": kept,
            "malformed_notes": sorted(malformed),
            "cleared_failing_line": cleared,
        }
    )
    return 0


def run_fail(start, reason, run_id):
    _main, mem = memlib.require_memory(start)
    with memlib.lock(mem):
        memlib.set_failing(mem, memlib.today(), reason)
        if run_id:
            memlib.remove_run(mem, run_id)
    memlib.emit({"failing_line_written": True, "reason": reason})
    return 0


def run_discard(start, run_id):
    _main, mem = memlib.require_memory(start)
    memlib.load_run(mem, run_id)
    memlib.remove_run(mem, run_id)
    memlib.emit({"discarded": run_id})
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--repo", default=".", help="any path inside the repository or a worktree of it")
    parser.add_argument("--run", metavar="RUN_ID", help="the run_id a collect printed; --ack and --discard need it, --fail drops that run")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--ack", action="store_true")
    mode.add_argument("--discard", action="store_true")
    mode.add_argument("--init", action="store_true")
    mode.add_argument("--fail", metavar="REASON")
    args = parser.parse_args(argv)
    try:
        if args.ack:
            return run_ack(args.repo, args.run)
        if args.discard:
            return run_discard(args.repo, args.run)
        if args.init:
            return run_init(args.repo)
        if args.fail is not None:
            return run_fail(args.repo, args.fail, args.run)
        return run_collect(args.repo)
    except memlib.MemError as exc:
        print(f"changes.py: {exc}", file=sys.stderr)
        memlib.emit_error(exc)
        return 1


if __name__ == "__main__":
    sys.exit(main())
