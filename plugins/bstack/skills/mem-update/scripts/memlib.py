"""Shared helpers for changes.py and check.py. Python 3 standard library only."""

import contextlib
import datetime
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import uuid
from pathlib import Path

STATE_DIR = ".state"
CHECKPOINT = "checkpoint.json"
RUN = "run.json"
RUNS = "runs"
STAGE = "stage"
LOCK = "lock"
RUN_ID_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9-]{0,63}")

NOTE_KINDS = ("decision", "correction", "state", "lesson")
NOTE_SKIP = {"TEMPLATE.md", "README.md"}

FAILING_RE = re.compile(r"^Memory update failing since (\d{4}-\d{2}-\d{2}): (.*)$")
LAST_UPDATE_RE = re.compile(r"^Last update: .*$")


class MemError(Exception):
    """A problem the caller should read, not a crash."""

    kind = "runtime"


class LockHeld(MemError):
    """Another step holds the memory lock."""

    kind = "lock"

    def __init__(self, path, holder):
        super().__init__(
            f"another mem-update step holds {path} ({holder}); retry once later, "
            "and delete the file only when Bruce confirms no other session is running"
        )
        self.path, self.holder = str(path), holder


def today():
    # BSTACK_MEM_DATE pins the date so tests can cover date handling.
    return os.environ.get("BSTACK_MEM_DATE") or datetime.date.today().isoformat()


def git(root, *args, check=True):
    proc = subprocess.run(
        ["git", "-C", str(root), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if check and proc.returncode != 0:
        raise MemError(f"git {' '.join(args)} failed: {proc.stderr.strip()}")
    return proc


def main_checkout(start):
    """The main checkout of the repository that contains `start`.

    A linked worktree reports the main checkout's .git directory as its
    common dir, so the main checkout is that directory's parent.
    """
    proc = git(start, "rev-parse", "--path-format=absolute", "--git-common-dir", check=False)
    if proc.returncode != 0:
        raise MemError(f"{start} is not inside a git repository")
    common = Path(proc.stdout.strip())
    if common.name == ".git":
        return common.parent
    # Bare repositories and submodules have no .git folder to take the parent of.
    top = git(start, "rev-parse", "--show-toplevel").stdout.strip()
    return Path(top)


def memory_root(start):
    main = main_checkout(start)
    return main, main / ".agents" / "memory"


def require_memory(start):
    main, mem = memory_root(start)
    if not mem.is_dir():
        raise MemError(f"no memory folder at {mem}; run $bstack:mem-setup first")
    return main, mem


def memory_files(mem):
    """Relative posix paths of every memory file except .state/."""
    out = []
    for dirpath, dirnames, filenames in os.walk(mem):
        rel_dir = Path(dirpath).relative_to(mem)
        if rel_dir == Path("."):
            dirnames[:] = [d for d in dirnames if d != STATE_DIR]
        for name in filenames:
            if name == ".DS_Store":
                continue
            out.append((rel_dir / name).as_posix())
    return sorted(out)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def state_dir(mem):
    return mem / STATE_DIR


def load_json(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except FileNotFoundError:
        return None
    except json.JSONDecodeError as exc:
        raise MemError(f"{path} is not valid JSON ({exc}); delete it to reset") from exc


def new_run_id():
    return datetime.datetime.now().strftime("%Y%m%d-%H%M%S") + "-" + uuid.uuid4().hex[:6]


def run_dir(mem, run_id):
    if not run_id:
        raise MemError("--run is required; changes.py printed the run_id when it collected")
    if not RUN_ID_RE.fullmatch(run_id):
        raise MemError(f"{run_id!r} is not a run ID")
    return state_dir(mem) / RUNS / run_id


def stage_path(mem, run_id):
    return run_dir(mem, run_id) / STAGE


def load_run(mem, run_id):
    data = load_json(run_dir(mem, run_id) / RUN)
    if data is None:
        raise MemError(f"no recorded run {run_id}; run changes.py first")
    return data


def remove_run(mem, run_id):
    shutil.rmtree(run_dir(mem, run_id), ignore_errors=True)


@contextlib.contextmanager
def lock(mem):
    """Hold .state/lock, created exclusively, for the length of the block.

    A crashed process leaves the file behind; the error names it so Bruce can
    delete it once no other session is running.
    """
    state = state_dir(mem)
    state.mkdir(parents=True, exist_ok=True)
    path = state / LOCK
    deadline = time.monotonic() + float(os.environ.get("BSTACK_MEM_LOCK_WAIT", "5"))
    while True:
        try:
            fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o644)
            break
        except FileExistsError:
            if time.monotonic() >= deadline:
                try:
                    holder = path.read_text(encoding="utf-8").strip()
                except OSError:
                    holder = "unknown"
                raise LockHeld(path, holder)
            time.sleep(0.1)
    try:
        os.write(fd, f"pid {os.getpid()} since {datetime.datetime.now().isoformat(timespec='seconds')}\n".encode())
    finally:
        os.close(fd)
    try:
        yield
    finally:
        with contextlib.suppress(FileNotFoundError):
            path.unlink()


def new_temp(dest):
    """Create a uniquely named temp file beside dest, exclusively, and return (file object, path).

    The name never equals a memory file, so cleaning it up cannot delete one.
    The file takes dest's mode, or the umask default for a new file.
    """
    dest.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(dir=dest.parent, prefix=f".{dest.name}.", suffix=".tmp")
    if dest.is_file():
        mode = dest.stat().st_mode & 0o777
    else:
        umask = os.umask(0)
        os.umask(umask)
        mode = 0o666 & ~umask
    os.chmod(name, mode)
    return os.fdopen(fd, "wb"), Path(name)


def discard_temp(tmp):
    with contextlib.suppress(FileNotFoundError):
        tmp.unlink()


def atomic_write_bytes(path, data):
    out, tmp = new_temp(path)
    try:
        with out:
            out.write(data)
        os.replace(tmp, path)
    finally:
        discard_temp(tmp)


def atomic_write(path, text):
    atomic_write_bytes(path, text.encode("utf-8"))


def write_json(path, data):
    atomic_write(path, json.dumps(data, indent=2, sort_keys=True) + "\n")


def note_files(mem):
    inbox = mem / "inbox"
    if not inbox.is_dir():
        return []
    return sorted(
        f"inbox/{p.name}"
        for p in inbox.iterdir()
        if p.is_file()
        and p.suffix == ".md"
        and not p.name.startswith(".")
        and p.name not in NOTE_SKIP
    )


def parse_note(text):
    """Return (front matter dict, body, problems) for an inbox note."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, text, ["missing front matter"]
    try:
        end = next(i for i in range(1, len(lines)) if lines[i].strip() == "---")
    except StopIteration:
        return {}, text, ["front matter is not closed"]
    meta = {}
    for line in lines[1:end]:
        if ":" in line:
            key, _, value = line.partition(":")
            meta[key.strip()] = value.strip()
    body = "\n".join(lines[end + 1 :]).strip()
    problems = []
    if meta.get("kind") not in NOTE_KINDS:
        problems.append(f"kind must be one of {', '.join(NOTE_KINDS)}")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", meta.get("date", "")):
        problems.append("date must be YYYY-MM-DD")
    if not meta.get("source"):
        problems.append("source is empty")
    if not body:
        problems.append("body is empty")
    return meta, body, problems


def read_text(path):
    return Path(path).read_text(encoding="utf-8", errors="replace")


def _split(text):
    """Split into [content, terminator] pairs, keeping each line's own terminator."""
    out = []
    for piece in re.split(r"(?<=\n)", text):
        if piece == "":
            continue
        content = piece.rstrip("\r\n")
        out.append([content, piece[len(content):]])
    return out


def _join(lines):
    return "".join(content + eol for content, eol in lines)


def _dominant_eol(lines):
    for _content, eol in lines:
        if eol:
            return eol
    return "\n"


def _after_title(lines):
    for i, (content, _eol) in enumerate(lines):
        if content.startswith("# "):
            return i + 1
    return 0


def _insert_after_title(lines, new_contents):
    eol = _dominant_eol(lines)
    at = _after_title(lines)
    if at and not lines[at - 1][1]:
        lines[at - 1][1] = eol
    lines[at:at] = [[content, eol] for content in new_contents]


def _memory_md(mem):
    path = mem / "MEMORY.md"
    raw = path.read_bytes().decode("utf-8", errors="surrogateescape") if path.exists() else "# Memory\n"
    return path, _split(raw)


def _write_memory_md(path, lines):
    atomic_write_bytes(path, _join(lines).encode("utf-8", errors="surrogateescape"))


def set_last_update(mem, date, head):
    """Write the `Last update:` line, adding it under the title when absent."""
    path, lines = _memory_md(mem)
    line = f"Last update: {date}, head {head[:7]}" if head else f"Last update: {date}"
    for entry in lines:
        if LAST_UPDATE_RE.match(entry[0]):
            entry[0] = line
            break
    else:
        _insert_after_title(lines, ["", line])
    _write_memory_md(path, lines)


def set_failing(mem, date, reason):
    """Write `Memory update failing since <date>: <reason>`, keeping an existing date."""
    path, lines = _memory_md(mem)
    reason = " ".join(reason.split())
    for entry in lines:
        match = FAILING_RE.match(entry[0])
        if match:
            entry[0] = f"Memory update failing since {match.group(1)}: {reason}"
            break
    else:
        _insert_after_title(lines, ["", f"Memory update failing since {date}: {reason}"])
    _write_memory_md(path, lines)


def clear_failing(mem):
    path = mem / "MEMORY.md"
    if not path.exists():
        return False
    _path, lines = _memory_md(mem)
    out, removed = [], False
    for i, entry in enumerate(lines):
        if entry is None:
            continue
        if FAILING_RE.match(entry[0]):
            removed = True
            # Keep one blank line where the removed line sat between blanks.
            blank_before = bool(out) and out[-1][0] == ""
            blank_after = i + 1 < len(lines) and lines[i + 1][0] == ""
            if blank_before and blank_after:
                lines[i + 1] = None
            continue
        out.append(entry)
    if not removed:
        return False
    _write_memory_md(path, out)
    return True


def emit_error(exc):
    """Print a MemError as JSON so a caller can tell it from a problem in staged files."""
    data = {"ok": False, "error_kind": exc.kind, "message": str(exc)}
    for field in ("path", "holder"):
        if hasattr(exc, field):
            data[field] = getattr(exc, field)
    emit(data)


def emit(data):
    json.dump(data, sys.stdout, indent=2, sort_keys=True)
    sys.stdout.write("\n")
