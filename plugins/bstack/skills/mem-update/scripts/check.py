#!/usr/bin/env python3
"""Guard a mem-update run before anything reaches the memory files.

  check.py --run ID [--apply] [--repo PATH]

ID is the run_id changes.py printed. The model writes its proposed files under
that run's stage_dir, with the same relative paths as the live tree. This
script then

  1. stops (exit 2) when any live memory file changed since the run recorded
     its hashes, because Bruce or another session edited it. Inbox notes the
     run did not record do not count.
  2. checks the result as it would stand after the update, counting only the
     run's recorded notes: soft size limits (warnings), duplicate or malformed
     D and L IDs, broken relative links, superseded entries whose replacement
     is missing, and secret patterns. An error the live tree already had is a
     pre-existing warning; an error the update adds fails. Secrets always fail.
  3. with --apply and no errors, checks every destination, copies the staged
     files into place and marks the run ready for `changes.py --ack`. A failed
     write, or a failed mark, restores every file. Apply holds the memory lock.

Without --apply it never writes. Exit codes: 0 ok, 1 problems, 2 stale. The
JSON of a failure carries error_kind: staged (fix the staged files), stale,
runtime (a filesystem or setup failure; the staged files are not at fault) or
lock (another step holds the memory lock).
"""

import argparse
import contextlib
import os
import re
import shutil
import sys
from pathlib import Path, PurePosixPath
from urllib.parse import unquote

sys.path.insert(0, str(Path(__file__).resolve().parent))
import memlib  # noqa: E402

ALWAYS_NEW = ("secret", "inbox-link")
SIZE_LIMITS = {"MEMORY.md": 100, "state.md": 80, "decisions.md": 200, "lessons.md": 200}
TOPIC_LIMIT = 150

ID_VALID = re.compile(r"(?:[DL]\d{3,}|[DL]-\d{4}-\d{2}-\d{2}(?:-[a-z0-9]+)*)")
HEADING_ID = re.compile(r"^(#{2,4})\s+([DL](?:\d|-)[\w-]*)")
STATUS_LINE = re.compile(r"^\s*(?:[-*]\s+)?\**(Status|State)\**\s*:\**\s*(.*)$", re.IGNORECASE)
SUPERSEDED_BY = re.compile(r"superseded\s+by\s+[\[`*]*([DL](?:\d|-)[\w-]*)", re.IGNORECASE)
FENCE = re.compile(r"^\s*(```|~~~)")
INLINE_CODE = re.compile(r"`[^`\n]*`")
LINK = re.compile(r"\[[^\]]*\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)")
SCHEME = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.-]*:")

PLACEHOLDER_SECRET = re.compile(r"^(\$|\{|<|%7B|\*+$|x+$|\.\.\.)", re.IGNORECASE)
SECRET_PATTERNS = [
    ("private key", re.compile(r"-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY(?: BLOCK)?-----")),
    ("AWS access key", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("GitHub token", re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,})")),
    ("Slack token", re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}")),
    ("Stripe key", re.compile(r"\b[sr]k_(?:live|test)_[A-Za-z0-9]{16,}")),
    ("Google API key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("API key", re.compile(r"(?<![A-Za-z0-9])sk-(?=[A-Za-z0-9_-]*\d)[A-Za-z0-9_-]{20,}")),
    ("JWT", re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}")),
]
URL_PASSWORD = re.compile(r"\b[a-zA-Z][a-zA-Z0-9+.-]*://[^\s/:@]+:([^\s/@]{3,})@")
CREDENTIAL_ASSIGNMENT = re.compile(
    r"\b(?:pass(?:word|wd)?|secret|api[_-]?key|access[_-]?key|auth[_-]?token|token)\b[\"']?\s*[:=]\s*[\"']?([A-Za-z0-9/+_=.\-]{16,})"
)


def strip_code(text):
    """Blank fenced blocks and inline code, keeping line numbers."""
    out, fenced = [], False
    for line in text.split("\n"):
        if FENCE.match(line):
            fenced = not fenced
            out.append("")
        elif fenced:
            out.append("")
        else:
            out.append(INLINE_CODE.sub("", line))
    return out


def counted(rel, run):
    """Inbox notes the run did not record arrived later and are not this run's business."""
    return not rel.startswith("inbox/") or rel in run["inbox"]


def live_tree(mem, run):
    return {rel: (mem / rel, False) for rel in memlib.memory_files(mem) if counted(rel, run)}


def overlay(mem, run, stage):
    """Map relative path to (source path, is_staged) for the tree after the update."""
    tree = live_tree(mem, run)
    staged = []
    if stage.is_dir():
        for dirpath, _dirs, names in os.walk(stage):
            for name in names:
                full = Path(dirpath) / name
                rel = full.relative_to(stage).as_posix()
                staged.append(rel)
                tree[rel] = (full, True)
    return tree, sorted(staged)


def find_stale(mem, run):
    recorded = run["hashes"]
    current = memlib.memory_files(mem)
    stale = {"changed": [], "removed": [], "added": []}
    for rel in current:
        if rel in recorded:
            if memlib.sha256(mem / rel) != recorded[rel]:
                stale["changed"].append(rel)
        elif not rel.startswith("inbox/"):
            stale["added"].append(rel)
    present = set(current)
    stale["removed"] = [rel for rel in recorded if rel not in present]
    return stale


def problem(check, file, message, line=None):
    item = {"check": check, "file": file, "message": message}
    if line:
        item["line"] = line
    return item


def check_staged_paths(staged):
    errors = []
    for rel in staged:
        parts = PurePosixPath(rel).parts
        if ".." in parts or rel.startswith("/") or parts[0] == memlib.STATE_DIR:
            errors.append(problem("stage", rel, "staged path escapes the memory folder"))
        elif parts[0] == "inbox":
            errors.append(problem("stage", rel, "inbox notes are never edited; ack deletes them"))
    return errors


def check_sizes(texts):
    warnings = []
    for rel, text in texts.items():
        if not rel.endswith(".md"):
            continue
        limit = SIZE_LIMITS.get(rel)
        if limit is None and rel.startswith("topics/"):
            limit = TOPIC_LIMIT
        if limit is None:
            continue
        count = len(text.split("\n")) - (1 if text.endswith("\n") else 0)
        if count > limit:
            warnings.append(
                {"check": "size", "file": rel, "lines": count, "limit": limit,
                 "message": f"{count} lines, soft limit {limit}; split a topic, never drop an entry that still applies"}
            )
    return warnings


def parse_entries(rel, text):
    """Yield dicts for every ID-shaped heading: id, line, level, body lines."""
    lines = strip_code(text)
    raw = text.split("\n")
    heads = []
    for i, line in enumerate(lines):
        match = HEADING_ID.match(line)
        if match:
            heads.append((i, len(match.group(1)), match.group(2)))
    any_heading = [i for i, line in enumerate(lines) if re.match(r"^#{1,6}\s", line)]
    entries = []
    for i, level, ident in heads:
        end = len(raw)
        for j in any_heading:
            if j > i and len(re.match(r"^#+", lines[j]).group(0)) <= level:
                end = j
                break
        entries.append({"file": rel, "id": ident, "line": i + 1, "block": raw[i:end]})
    return entries


def check_ids(texts):
    errors, warnings = [], []
    entries = []
    for rel, text in texts.items():
        if not rel.endswith(".md"):
            continue
        base = rel.rsplit("/", 1)[-1]
        if base not in ("decisions.md", "lessons.md") and not rel.startswith("archive/"):
            continue
        entries.extend(parse_entries(rel, text))

    seen = {}
    for entry in entries:
        ident, rel = entry["id"], entry["file"]
        base = rel.rsplit("/", 1)[-1]
        if not ID_VALID.fullmatch(ident):
            errors.append(problem("id", rel, f"malformed ID {ident}", entry["line"]))
            continue
        if "decisions" in base and not ident.startswith("D"):
            errors.append(problem("id", rel, f"{ident} does not belong in a decisions file", entry["line"]))
        if "lessons" in base and not ident.startswith("L"):
            errors.append(problem("id", rel, f"{ident} does not belong in a lessons file", entry["line"]))
        seen.setdefault(ident, []).append(entry)

    for ident, group in seen.items():
        if len(group) > 1:
            where = ", ".join(f"{e['file']}:{e['line']}" for e in group)
            errors.append(problem("id", group[0]["file"], f"duplicate ID {ident} at {where}", group[0]["line"]))

    for ident, group in seen.items():
        for entry in group:
            for offset, line in enumerate(strip_code("\n".join(entry["block"]))):
                status = STATUS_LINE.match(line)
                if not status or not status.group(2).lstrip("*_ `").lower().startswith("superseded"):
                    continue
                at = entry["line"] + offset
                target = SUPERSEDED_BY.search(status.group(2))
                if not target:
                    if not LINK.search(entry["block"][offset]):
                        errors.append(problem("supersede", entry["file"], f"{ident} is superseded but names no replacement", at))
                    continue
                new_id = target.group(1)
                if not ID_VALID.fullmatch(new_id) or new_id not in seen:
                    errors.append(problem("supersede", entry["file"], f"{ident} is superseded by {new_id}, which does not exist", at))
                    continue
                replacement = "\n".join(seen[new_id][0]["block"])
                if ident not in replacement:
                    warnings.append(problem("supersede", seen[new_id][0]["file"], f"{new_id} replaces {ident} but does not link back to it", seen[new_id][0]["line"]))
    return errors, warnings


def check_links(mem, tree, texts, doomed=()):
    """Broken links, and links into inbox/.

    `doomed` lists the notes the run's ack will delete. A link to one fails
    whatever the baseline says, wherever it points from, by relative or absolute path.
    """
    errors = []
    mem_real = os.path.realpath(mem)
    inbox_real = os.path.join(mem_real, "inbox")
    doomed_real = {os.path.join(mem_real, rel) for rel in doomed}
    dirs = {""}
    for rel in tree:
        parent = PurePosixPath(rel).parent
        while True:
            dirs.add(parent.as_posix() if parent.as_posix() != "." else "")
            if parent.as_posix() == ".":
                break
            parent = parent.parent
    for rel, text in texts.items():
        if not rel.endswith(".md"):
            continue
        for number, line in enumerate(strip_code(text), start=1):
            for match in LINK.finditer(line):
                target = match.group(1)
                if SCHEME.match(target) or target.startswith("#") or target.startswith("//"):
                    continue
                path = unquote(target.split("#", 1)[0].split("?", 1)[0])
                if not path:
                    continue
                if path.startswith("/"):
                    resolved = os.path.realpath(path)
                else:
                    resolved = os.path.realpath(os.path.join(mem_real, os.path.dirname(rel), path))
                if resolved.startswith(inbox_real + os.sep):
                    source_doomed = os.path.join(mem_real, rel) in doomed_real
                    if resolved in doomed_real and not source_doomed:
                        errors.append(problem("inbox-link", rel, f"link to a note this ack deletes; cite the note's evidence instead: {target}", number))
                        continue
                    if not rel.startswith("inbox/"):
                        errors.append(problem("link", rel, f"link into inbox/ will dangle when ack deletes the note: {target}", number))
                        continue
                if path.startswith("/"):
                    exists = os.path.exists(path)
                else:
                    joined = os.path.normpath(os.path.join(os.path.dirname(rel), path))
                    if joined.startswith(".."):
                        exists = os.path.exists(os.path.normpath(os.path.join(mem, os.path.dirname(rel), path)))
                    else:
                        key = joined.replace(os.sep, "/")
                        exists = key in tree or key in dirs
                if not exists:
                    errors.append(problem("link", rel, f"broken relative link {target}", number))
    return errors


def check_secrets(texts):
    errors = []
    for rel, text in texts.items():
        for number, line in enumerate(text.split("\n"), start=1):
            hit = None
            for name, pattern in SECRET_PATTERNS:
                if pattern.search(line):
                    hit = name
                    break
            if hit is None:
                m = URL_PASSWORD.search(line)
                if m and not PLACEHOLDER_SECRET.match(m.group(1)):
                    hit = "password in URL"
            if hit is None:
                m = CREDENTIAL_ASSIGNMENT.search(line)
                if m:
                    value = m.group(1)
                    if re.search(r"[A-Za-z]", value) and re.search(r"\d", value) and not PLACEHOLDER_SECRET.match(value):
                        hit = "credential assignment"
            if hit:
                # Never echo the matched text.
                errors.append(problem("secret", rel, f"possible {hit}; remove it and keep only a pointer to where it is stored", number))
    return errors


def analyse(mem, tree, doomed):
    """Errors and warnings of one tree; sizes are left to the caller."""
    texts = {rel: memlib.read_text(src) for rel, (src, _s) in tree.items()}
    id_errors, id_warnings = check_ids(texts)
    errors = id_errors + check_links(mem, tree, texts, doomed) + check_secrets(texts)
    return texts, errors, id_warnings


def error_key(item):
    """Identify an error without its line numbers, so an edit above it does not make it new."""
    return (item["check"], item["file"], re.sub(r":\d+", "", item["message"]))


def split_new_errors(before, after):
    """Return (new errors, pre-existing errors). Secrets and links to doomed notes are always new."""
    remaining = {}
    for item in before:
        remaining[error_key(item)] = remaining.get(error_key(item), 0) + 1
    new, old = [], []
    for item in after:
        key = error_key(item)
        if item["check"] not in ALWAYS_NEW and remaining.get(key, 0) > 0:
            remaining[key] -= 1
            old.append({**item, "pre_existing": True, "message": f"pre-existing: {item['message']}"})
        else:
            new.append(item)
    return new, old


def preflight(mem, staged):
    """Find destinations a write cannot reach, before the first write."""
    errors = []
    for rel in staged:
        parts = PurePosixPath(rel).parts
        if ".." in parts or rel.startswith("/") or parts[0] == memlib.STATE_DIR:
            continue
        dest = mem / rel
        if dest.is_dir():
            errors.append(problem("promote", rel, f"{rel} is a folder in memory; a staged file cannot replace it"))
            continue
        for depth in range(1, len(parts)):
            parent = mem.joinpath(*parts[:depth])
            if os.path.lexists(parent) and not parent.is_dir():
                errors.append(problem("promote", rel, f"{'/'.join(parts[:depth])} is a file in memory; it cannot hold {rel}"))
                break
    return errors


class PromoteError(Exception):
    def __init__(self, rel, reason, restore_failures):
        super().__init__(reason)
        self.rel, self.reason, self.restore_failures = rel, reason, restore_failures


def copy_into_place(source, dest):
    out, tmp = memlib.new_temp(dest)
    try:
        with out, open(source, "rb") as src:
            shutil.copyfileobj(src, out)
        os.replace(tmp, dest)
    finally:
        memlib.discard_temp(tmp)


def promote(mem, stage, staged, publish):
    """Copy staged files into memory, then call publish().

    A failed write or a failed publish puts every file back as it was.
    """
    done = []
    current = None
    try:
        for rel in staged:
            current = rel
            dest = mem / rel
            original = dest.read_bytes() if dest.is_file() else None
            missing = []
            parent = dest.parent
            while parent != mem and not parent.exists():
                missing.append(parent)
                parent = parent.parent
            done.append((rel, dest, original, missing))
            copy_into_place(stage / rel, dest)
        current = memlib.RUN
        publish()
    except OSError as exc:
        failures = []
        for rel, dest, original, missing in reversed(done):
            try:
                if original is None:
                    with contextlib.suppress(FileNotFoundError):
                        dest.unlink()
                else:
                    dest.write_bytes(original)
                for folder in missing:
                    with contextlib.suppress(OSError):
                        folder.rmdir()
            except OSError:
                failures.append(rel)
        raise PromoteError(current, str(exc), failures) from exc
    return list(staged)


def evaluate(mem, run_id, apply):
    state = memlib.state_dir(mem)
    run_info = memlib.load_run(mem, run_id)
    stage = memlib.stage_path(mem, run_id)

    stale = find_stale(mem, run_info)
    if any(stale.values()):
        memlib.emit(
            {
                "ok": False,
                "error_kind": "stale",
                "run_id": run_id,
                "stale": stale,
                "message": "memory changed since changes.py recorded it; nothing written. Start again with changes.py.",
            }
        )
        return 2

    tree, staged = overlay(mem, run_info, stage)
    errors = check_staged_paths(staged)
    doomed = [rel for rel in run_info["inbox"] if rel not in set(run_info.get("malformed", []))]
    texts, after_errors, id_warnings = analyse(mem, tree, doomed)
    _texts, before_errors, _w = analyse(mem, live_tree(mem, run_info), doomed)
    new_errors, old_errors = split_new_errors(before_errors, after_errors)
    errors += new_errors
    errors += preflight(mem, staged)
    warnings = check_sizes(texts) + id_warnings + old_errors

    if errors:
        memlib.emit({"ok": False, "error_kind": "staged", "run_id": run_id, "errors": errors, "warnings": warnings, "applied": []})
        return 1

    applied = []
    if apply:
        run_info["applied"] = True

        def publish():
            memlib.write_json(memlib.run_dir(mem, run_id) / memlib.RUN, run_info)

        try:
            applied = promote(mem, stage, staged, publish)
        except PromoteError as exc:
            run_info["applied"] = False
            message = f"could not write {exc.rel}: {exc.reason}; files already written were restored"
            if exc.restore_failures:
                message = f"could not write {exc.rel}: {exc.reason}; could not restore {', '.join(exc.restore_failures)}"
            memlib.emit(
                {
                    "ok": False,
                    "error_kind": "runtime",
                    "run_id": run_id,
                    "errors": [problem("promote", exc.rel, message)],
                    "warnings": warnings,
                    "applied": [],
                }
            )
            return 1
        shutil.rmtree(stage, ignore_errors=True)
    memlib.emit({"ok": True, "run_id": run_id, "errors": [], "warnings": warnings, "applied": applied, "staged": staged})
    return 0


def run(start, run_id, apply):
    _main, mem = memlib.require_memory(start)
    memlib.run_dir(mem, run_id)
    guard = memlib.lock(mem) if apply else contextlib.nullcontext()
    with guard:
        return evaluate(mem, run_id, apply)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--repo", default=".", help="any path inside the repository or a worktree of it")
    parser.add_argument("--run", metavar="RUN_ID", help="the run_id changes.py printed")
    parser.add_argument("--apply", action="store_true", help="copy staged files into place when every check passes")
    args = parser.parse_args(argv)
    try:
        return run(args.repo, args.run, args.apply)
    except memlib.MemError as exc:
        print(f"check.py: {exc}", file=sys.stderr)
        memlib.emit_error(exc)
        return 1


if __name__ == "__main__":
    sys.exit(main())
