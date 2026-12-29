"""Source adapters and the invariants shared by setup, import and reporting."""
import hashlib
import json
import re
from pathlib import Path

STAGES = ("first_working", "initial_product", "long_term")
ROLES = ("entry", "result", "public", "guard")
REF = r"[a-z][a-z0-9_-]*:[A-Za-z0-9]+(?:[./_-][A-Za-z0-9]+)*"


def require(test, message):
    if not test:
        raise ValueError(message)


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "duplicate JSON key")
    return obj


def parse(data):
    return json.loads(data, object_pairs_hook=unique, parse_constant=lambda n: require(False, n))


def encode(value, pretty=False):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False,
                      indent=2 if pretty else None, separators=None if pretty else (",", ":"))


def digest(value):
    return hashlib.sha256(encode(value).encode()).hexdigest()


def string(x):
    return isinstance(x, str) and bool(x.strip())


def strings(items, label, empty=False):
    require(isinstance(items, list) and (items or empty) and all(map(string, items))
            and len(set(items)) == len(items), "expected unique strings in " + label)


def fields(obj, mandatory, optional="", label="record"):
    needed = set(mandatory.split())
    require(isinstance(obj, dict), f"expected object for {label}")
    missing = needed - obj.keys()
    extra = obj.keys() - needed - set(optional.split())
    require(not missing and not extra, f"{label} missing {sorted(missing)}, unexpected {sorted(extra)}")


def local(root, relative):
    require(string(relative) and not Path(relative).is_absolute() and ".." not in Path(relative).parts
            and Path(relative).parts and "\\" not in relative, f"unsafe path {relative}")
    target = root
    for part in Path(relative).parts:
        target = target / part
        require(not target.is_symlink(), f"symlink in {relative}")
    return target


def inventory(root, sources):
    """Keep source text in the frozen inventory, never in an editable status column."""
    result = {}
    require(isinstance(sources, list) and sources, "missing sources")
    for src in sources:
        fields(src, "path format")
        path, kind = src["path"], src["format"]
        raw = local(root, path).read_text(encoding="utf-8")
        before = len(result)

        def add(ref, title, text, context=False, basis=None):
            require(re.fullmatch(REF, ref) and ref not in result and string(title) and string(text),
                    f"invalid or duplicate source {ref}")
            result[ref] = dict(path=path, title=title, text=text, context=context, basis=basis or [])

        if kind == "json":
            data = parse(raw)
            require(isinstance(data, dict), "expected a map of qualified IDs to clauses")
            for ref, text in data.items():
                add(ref, text, text, ref.split(":")[0] in {"prin", "wf", "fix"})
        elif kind == "features":
            for row in raw.splitlines():
                cells = [s.strip() for s in row.strip().strip("|").split("|")]
                if len(cells) >= 2 and re.match(r"[A-Z]+\d+\s*[-,–—]", cells[0]):
                    raise ValueError(f"expand grouped feature ID {cells[0]}")
                if len(cells) >= 2 and re.fullmatch(r"[A-Z]+\d+", cells[0]):
                    add("feat:" + cells[0], cells[1], row)
        elif kind in ("principles", "goals"):
            sections = re.split(r"(?m)(?=^## )", raw)[1:]
            for section in sections:
                head = re.match(r"## ([GP]\d+) (.+)", section)
                if not head:
                    continue
                key, title = head.groups()
                if kind == "principles" and key.startswith("P"):
                    add("prin:" + key, title, section.strip(), True)
                if kind != "goals" or not key.startswith("G"):
                    continue
                metadata = re.search(r"(?m)^\*\*(?:Established|Proposed)\*\* (.+)", section)
                basis = ["prin:" + p for p in re.findall(r"\bP\d+\b", metadata[1])] if metadata else []
                clauses = re.findall(r"(?m)^(\d+)\. \*\*(G\d+\.\d+)\*\* (.+)$", section)
                require(clauses, f"no numbered criteria under {key}, use a JSON source for custom formats")
                for n, id_, text in clauses:
                    require(id_ == key + "." + n, f"criterion numbering {id_}")
                    add("crit:" + id_, text, section.strip(), basis=basis)
                for ident, label in re.findall(r"\| (W\d+) \| ([^|\n]+) ", section):
                    add("wf:" + ident, label, label, True)
                for ident, row in re.findall(r"(?m)^\| ([FR]\d+)\b(.+)$", section):
                    add("fix:" + key + "/" + ident, row.strip(" ·|"), row, True)
        else:
            raise ValueError(f"unknown source format {kind}")
        require(len(result) > before, f"no IDs read from {path}")
    if any(ref.startswith("prin:") for ref in result):
        for ref, item in result.items():
            for principle in item["basis"]:
                require(principle in result, f"{ref} unknown principle {principle}")
    return result


def validate(plan, catalog):
    fields(plan, "schema owner sources rules checks commitments open")
    require(plan["schema"] == 1 and string(plan["owner"]), "expected schema 1 and named owner")
    strings(plan["open"], "open decisions", True)
    checks, cms, rules = plan["checks"], plan["commitments"], plan["rules"]
    require(all(isinstance(t, dict) for t in (checks, cms, rules)), "expected ID maps")
    for ref, reason in rules.items():
        require(ref in catalog and string(reason) and not catalog[ref]["context"], f"invalid rule {ref}")
    for ck, c in checks.items():
        require(re.fullmatch(r"CK-[A-Za-z0-9_-]+", ck), f"invalid check {ck}")
        fields(c, "version method procedure environment input operator watch repeats",
               "control fixtures metric limit", ck)
        for k in ("version", "method", "procedure", "environment", "input", "operator", "control"):
            require(k not in c or string(c[k]), f"{ck} needs {k}")
        strings(c["watch"], ck)
        for p in c["watch"]:
            require(Path(p).as_posix() == p and not Path(p).is_absolute() and ".." not in Path(p).parts
                    and Path(p).parts and "\\" not in p and not p.startswith(".agents/bstack/register"),
                    f"invalid watch {p}")
        strings(c.get("fixtures", []), ck, True)
        for f in c.get("fixtures", []):
            require(f in catalog and catalog[f]["context"], f"unknown fixture {f}")
        require(type(c["repeats"]) is int and c["repeats"] >= 1, f"invalid repeats {ck}")
        if "metric" in c or "limit" in c:
            require(string(c.get("metric")) and ("limit" not in c or c["limit"] is None
                    or type(c["limit"]) in (int, float)), f"invalid measurement {ck}")
    used, refs, identities = set(), set(rules), set()
    for cm, item in cms.items():
        require(re.fullmatch(r"CM-[A-Za-z0-9_-]+", cm), f"invalid commitment {cm}")
        fields(item, "parent refs assertion stage role checks", "lenses requires when reason replaces subset", cm)
        for k in ("refs", "checks", "lenses", "requires", "replaces"):
            strings(item.get(k, []), f"{cm} {k}", k != "checks")
        parent = item["parent"]
        require(parent in catalog and not catalog[parent]["context"] and parent not in rules,
                f"{cm} invalid parent {parent}")
        require(item["stage"] in STAGES and item["role"] in ROLES and string(item["assertion"]),
                f"{cm} invalid stage, role or assertion")
        key = (parent, item["assertion"].strip().casefold())
        require(key not in identities, f"duplicate clause {cm}")
        identities.add(key)
        for ref in [parent] + item["refs"]:
            require(ref in catalog and (ref not in rules or item["role"] == "guard"),
                    f"{cm} unknown or self-counted rule {ref}")
            refs.add(ref)
        for ck in item["checks"]:
            require(ck in checks, f"{cm} unknown check {ck}")
            used.add(ck)
        if "when" in item:
            fields(item["when"], "trigger active", "input")
            cond = item["when"]
            require(string(cond["trigger"]) and type(cond["active"]) in (bool, type(None)),
                    f"{cm} invalid activation")
        if "reason" in item:
            require(string(item["reason"]), f"{cm} missing reason")
        if "subset" in item:
            require(item["stage"] == STAGES[0] and item["role"] in ("entry", "result")
                    and string(item["subset"]), f"{cm} subset needs a named remainder")
        for old in item.get("replaces", []):
            require(old in cms and cms[old]["parent"] == parent
                    and STAGES.index(cms[old]["stage"]) < STAGES.index(item["stage"])
                    and item["role"] == cms[old]["role"], f"{cm} invalid replacement {old}")
    done = set()

    def visit(cm, stack):
        require(cm in cms and cm not in stack, f"missing or circular prerequisite {cm}")
        if cm in done:
            return
        for other in cms[cm].get("requires", []):
            visit(other, stack | {cm})
        done.add(cm)

    for cm in cms:
        visit(cm, set())
    missing = sorted(r for r, c in catalog.items() if not c["context"] and r not in refs)
    blockers = list(plan["open"]) + ["unmapped " + r for r in missing]
    blockers += ["orphan " + ck for ck in sorted(checks.keys() - used)]
    for cm, item in cms.items():
        if item.get("when", {}).get("active", True) is None:
            blockers.append(cm + " · trigger undecided · " + item["when"]["trigger"])
        if "subset" in item and not any(cm in c.get("replaces", []) and c["stage"] == STAGES[1]
                                       and enabled(c) for c in cms.values()):
            blockers.append(cm + " needs a full initial-product replacement")
    for stage in STAGES:
        due = due_at(cms, stage)
        for cm in sorted(due):
            for dep in cms[cm].get("requires", []):
                if dep not in due or (cms[cm]["role"] in ("entry", "guard") and cms[dep]["role"] in ("result", "public")) or (
                        cms[cm]["role"] == "result" and cms[dep]["role"] == "public"):
                    blockers.append(f"{stage} {cm} unmet prerequisite {dep}")
        if not any(cms[c]["role"] == "entry" for c in due):
            blockers.append(stage + " has no entry commitments")
    return blockers


def enabled(item):
    return item.get("when", {}).get("active", True) is True


def due_at(cms, stage):
    included = {k for k, c in cms.items() if enabled(c) and STAGES.index(c["stage"]) <= STAGES.index(stage)}
    return included - {old for k in included for old in cms[k].get("replaces", [])}


def counts(plan):
    cms = plan["commitments"]
    return {stage: {role: sum(cms[k]["role"] == role for k in due_at(cms, stage))
                    for role in ROLES} for stage in STAGES}
