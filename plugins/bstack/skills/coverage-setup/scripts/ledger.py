"""Single-writer snapshots, accepted log prefix and per-check evidence contracts."""
import os
import re
import subprocess
import tempfile
from contextlib import contextmanager
from datetime import date, datetime
from pathlib import Path

from scope import counts, digest, encode, fields, inventory, local, parse, require, string, strings, validate

DIRECTORY = ".agents/bstack/register"


def git(root, *args):
    run = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True)
    return run.stdout.strip() if run.returncode == 0 else ""


def location(path):
    path = Path(path).resolve(strict=True)
    top = git(path, "rev-parse", "--show-toplevel")
    root = Path(top) if top else path
    common = git(root, "rev-parse", "--path-format=absolute", "--git-common-dir")
    main = Path(common).parent if common else root
    return root, main, local(main, DIRECTORY)


def atomic(path, data):
    with tempfile.NamedTemporaryFile("w", dir=path.parent, encoding="utf-8", delete=False) as tmp:
        tmp.write(data)
        tmp.flush()
        os.fsync(tmp.fileno())
    os.replace(tmp.name, path)


@contextmanager
def writer(folder):
    lock = folder / ".writer"
    lock.mkdir()
    try:
        yield
    finally:
        lock.rmdir()


def read(path):
    return parse(path.read_text(encoding="utf-8"))


def initialize(root, folder, plan):
    validate(plan, inventory(root, plan["sources"]))
    folder.mkdir(parents=True, exist_ok=False)
    atomic(folder / "register.json", encode(plan, True) + "\n")
    atomic(folder / "evidence.jsonl", "")
    atomic(folder / "anchor.json", encode({"snapshots": {}, "head": None, "log": digest("")}, True) + "\n")


def history(folder):
    anchor = read(local(folder, "anchor.json"))
    fields(anchor, "snapshots head log")
    records = local(folder, "evidence.jsonl").read_bytes().decode()
    require(digest(records) == anchor["log"], "evidence log differs from accepted prefix, reconcile with trusted history")
    files = local(folder, "snapshots")
    require(set(anchor["snapshots"]) == {x.stem for x in files.glob("*.json")}, "snapshot set changed")
    snapshots = {}
    key = anchor["head"]
    while key is not None:
        require(key in anchor["snapshots"] and key not in snapshots, "broken decision chain")
        snap = read(local(folder, f"snapshots/{key}.json"))
        require(digest(snap) == anchor["snapshots"][key], "accepted snapshot changed " + key)
        snapshots[key] = snap
        key = snap["decision"]["previous"]
    require(len(snapshots) == len(anchor["snapshots"]), "unreachable decision")
    events = [parse(line) for line in records.splitlines()]
    require(len({e["id"] for e in events}) == len(events), "duplicate attempt")
    require(all(e["scope"] in snapshots for e in events), "unknown evidence scope")
    return anchor, snapshots, events


class Register:
    def __init__(self, root, main, folder):
        self.root, self.main, self.folder = root, main, folder
        self.plan = read(local(folder, "register.json"))
        self.checks, self.cms = self.plan["checks"], self.plan["commitments"]
        self.sources = inventory(root, self.plan["sources"])
        self.pending = validate(self.plan, self.sources)
        self.spec = {"plan": self.plan, "sources": self.sources,
                     "documents": {s["path"]: file_hash(local(root, s["path"])) for s in self.plan["sources"]},
                     "triggers": {k: file_hash(local(root, c["when"]["input"])) for k, c in self.cms.items()
                                  if "input" in c.get("when", {})}}
        self.token = digest(self.spec)
        self.anchor, self.snapshots, self.events = history(folder)
        self.head = self.anchor["head"]
        self.baseline = self.snapshots.get(self.head)
        self.frozen = bool(self.baseline and self.token == self.baseline["decision"]["digest"] and not self.pending)
        self.cache = {}

    def delta(self):
        before = self.baseline or {"plan": {"commitments": {}, "checks": {}}, "sources": {}}
        changes = {}
        for name, old, new in (("commitments", before["plan"]["commitments"], self.cms),
                               ("checks", before["plan"]["checks"], self.checks),
                               ("sources", before["sources"], self.sources)):
            changes[name] = {"added": sorted(new.keys() - old.keys()), "removed": sorted(old.keys() - new.keys()),
                             "changed": sorted(k for k in new.keys() & old.keys() if new[k] != old[k])}
        for name in ("documents", "triggers"):
            old, new = before.get(name, {}), self.spec[name]
            changes[name] = sorted(k for k in old.keys() | new.keys() if old.get(k) != new.get(k))
        return changes

    def freeze(self, decision):
        require(self.root == self.main, "freeze only in the main checkout")
        require(not self.pending, "resolve scope first " + ", ".join(self.pending[:5]))
        require(not self.frozen, "scope already frozen")
        fields(decision, "id date owner authority reason review previous digest")
        key = decision["id"]
        require(re.fullmatch(r"DC-[A-Za-z0-9_-]+", key) and key not in self.snapshots, "invalid decision ID")
        date.fromisoformat(decision["date"])
        require((not self.baseline or decision["owner"] == self.baseline["plan"]["owner"])
                and decision["owner"] == self.plan["owner"] and all(string(decision[k]) for k in
                ("authority", "reason", "review")), "owner approval and review trigger required")
        require(decision["previous"] == self.head and decision["digest"] == self.token, "approval does not match draft")
        snap = dict(self.spec, decision=decision, changes=self.delta(), counts=counts(self.plan),
                    previousCounts=self.baseline["counts"] if self.baseline else None)
        local(self.folder, "snapshots").mkdir(exist_ok=True)
        with local(self.folder, "snapshots/" + key + ".json").open("x", encoding="utf-8") as f:
            f.write(encode(snap, True) + "\n")
        self.anchor["snapshots"][key] = digest(snap)
        self.anchor["head"] = key
        self.save_anchor()

    def save_anchor(self):
        atomic(self.folder / "anchor.json", encode(self.anchor, True) + "\n")

    def fingerprint(self, path):
        if path not in self.cache:
            target = local(self.root, path)
            require(target.exists(), f"missing watched input {path}")
            files = [target] if target.is_file() else sorted(target.rglob("*"))
            values = {}
            for f in files:
                rel = f.relative_to(self.root)
                require(not f.is_symlink() and ".git" not in rel.parts and not str(rel).startswith(DIRECTORY)
                        and not f.name.startswith(".env"), f"narrow watch path {path}")
                if f.is_file():
                    values[str(rel)] = file_hash(f)
            require(values, f"empty watched input {path}")
            self.cache[path] = digest(values)
        return self.cache[path]

    def build(self, check):
        return digest({p: self.fingerprint(p) for p in self.checks[check]["watch"]})

    def template(self, ck):
        require(self.frozen and ck in self.checks, "need frozen scope and a known check")
        c = self.checks[ck]
        return dict(id="EV-", scope=self.head, timestamp="", check=ck, procedureVersion=c["version"],
                    build=self.build(ck), revision=git(self.root, "rev-parse", "HEAD") or "uncommitted",
                    environment=c["environment"], operator=c["operator"], input=c["input"], method=c["method"],
                    run="", configuration="", artifact="", control=None, results=[
                        dict(cm=k, outcome="", observation="") for k, cm in self.cms.items() if ck in cm["checks"]])

    def artifact(self, path):
        f = local(self.main, path)
        require(f.is_file() and f.stat().st_size and not f.name.startswith(".env")
                and ".git" not in f.parts and not str(f.relative_to(self.main)).startswith(DIRECTORY),
                f"need nonempty safe evidence outside register {path}")
        return file_hash(f)

    def record(self, ev):
        require(self.frozen, "scope unmeasured, approval required")
        fields(ev, "id scope timestamp check procedureVersion build revision environment operator input method "
               "run configuration artifact control results", "corrects reason")
        prior = {e["id"]: e for e in self.events}
        require(re.fullmatch(r"EV-[A-Za-z0-9_-]+", ev["id"]) and ev["id"] not in prior, "invalid or duplicate attempt")
        require(datetime.fromisoformat(ev["timestamp"].replace("Z", "+00:00")).tzinfo, "need timestamp with zone")
        ck = ev["check"]
        template = self.template(ck)
        for key in ("scope", "procedureVersion", "build", "environment", "operator", "input", "method"):
            require(template[key] == ev[key], "mismatched " + key)
        require(all(string(ev[k]) for k in ("run", "configuration", "revision")), "missing run or configuration")
        require(not any(e["check"] == ck and e["run"] == ev["run"] for e in self.events), "duplicate run")
        require(not any(e["artifact"] == ev["artifact"] and e["artifactHash"] != self.artifact(ev["artifact"])
                        for e in self.events), "preserve earlier artifacts, use a new path")
        require(ev["control"] in (None, "rejected", "accepted", "skipped"), "invalid control result")
        require(isinstance(ev["results"], list) and ev["results"], "empty observations")
        strings([r["cm"] for r in ev["results"]], "observations")
        corrects = ev.get("corrects", [])
        strings(corrects, "corrections", True)
        for id_ in corrects:
            require(id_ in prior and prior[id_]["check"] == ck and string(ev.get("reason")),
                    f"invalid correction {id_}")
        for r in ev["results"]:
            fields(r, "cm outcome observation", "value", ev["id"])
            require(r["cm"] in self.cms and ck in self.cms[r["cm"]]["checks"], "unrelated commitment")
            require(r["outcome"] in ("pass", "fail", "partial", "inconclusive", "aborted")
                    and string(r["observation"]), "invalid observation")
            if "value" in r:
                require(type(r["value"]) in (int, float), "expected numeric observation")
        ev["artifactHash"] = self.artifact(ev["artifact"])
        with (self.folder / "evidence.jsonl").open("a", encoding="utf-8") as f:
            f.write(encode(ev) + "\n")
            f.flush()
            os.fsync(f.fileno())
        self.anchor["log"] = digest((self.folder / "evidence.jsonl").read_bytes().decode())
        self.save_anchor()


def file_hash(path):
    from hashlib import sha256
    h = sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()
