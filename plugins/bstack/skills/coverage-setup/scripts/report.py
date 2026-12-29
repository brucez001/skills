"""Read-only derivation. Draft review never probes watched files or evaluates product evidence."""
from collections import Counter, defaultdict
from pathlib import Path

from scope import STAGES, counts, due_at, enabled

PASS, FAIL, UNKNOWN, PART = "Demonstrated", "Failed", "Unverified", "Partial"


def relevant(reg, changed):
    def overlaps(a, b):
        return a == b or a in b.parents or b in a.parents

    checks = {k for k, c in reg.checks.items() if any(overlaps(Path(p), Path(f))
              for p in c["watch"] for f in changed)}
    refs = {k for k, c in reg.sources.items() if c["path"] in changed}
    cms = {k for k, c in reg.cms.items() if set(c["checks"]) & checks
           or (set(c["refs"]) | {c["parent"]}) & refs or c.get("when", {}).get("input") in changed}
    while True:
        more = {k for k, c in reg.cms.items() if set(c.get("requires", [])) & cms}
        if more <= cms:
            break
        cms |= more
    return dict(checks=sorted(checks), commitments=sorted(cms), sources=sorted(refs))


def same_contract(reg, e, cm, ck):
    old = reg.snapshots[e["scope"]]
    c = reg.cms[cm]
    refs = [c["parent"]] + c["refs"] + reg.checks[ck].get("fixtures", [])
    return (old["plan"]["checks"].get(ck) == reg.checks[ck]
            and old["plan"]["commitments"].get(cm) == c
            and old["triggers"].get(cm) == reg.spec["triggers"].get(cm)
            and all(old["sources"].get(k) == reg.sources[k] for k in refs))


def observation(reg, cm, ck):
    check = reg.checks[ck]
    try:
        build = reg.build(ck)
    except (ValueError, OSError) as err:
        build, problem = None, str(err)
    else:
        problem = ""
    failures, passes, issues, partials, trace = {}, set(), [], [], []
    if problem:
        issues.append(problem)
    for e in reg.events:
        if e["check"] != ck:
            continue
        for row in e["results"]:
            if row["cm"] != cm:
                continue
            ident = e["id"]
            trace.append(ident)
            outcome = row["outcome"]
            limit = reg.snapshots[e["scope"]]["plan"]["checks"][ck].get("limit")
            if "value" in row and limit is not None and row["value"] > limit:
                outcome = "fail"
            if outcome == "fail":
                failures[ident] = e["build"]
                continue
            if e["build"] != build or not same_contract(reg, e, cm, ck):
                issues.append(ident + " stale inputs or scope")
                continue
            try:
                valid = reg.artifact(e["artifact"]) == e["artifactHash"]
            except (OSError, ValueError):
                valid = False
            if not valid:
                issues.append(ident + " missing or changed artifact")
            elif "control" in check and e["control"] != "rejected":
                passes.clear()
                issues.append(ident + " control missing or ineffective")
            elif "metric" in check and "value" not in row:
                issues.append(ident + " measurement missing")
            elif "limit" in check and check["limit"] is None:
                issues.append(ident + " budget undecided")
            elif outcome == "partial":
                passes.clear()
                partials.append(ident + " " + row["observation"])
            elif outcome != "pass":
                issues.append(ident + " " + outcome)
            else:
                passes.add(e["run"])
                for old in e.get("corrects", []):
                    if failures.get(old) != build:
                        failures.pop(old, None)
    if failures:
        status, reason = FAIL, "open failures " + ", ".join(failures)
        if passes:
            reason += " · conflicting evidence or unlinked retest"
    elif len(passes) >= check["repeats"]:
        status, reason = PASS, "required runs observed"
    elif partials:
        status, reason = PART, ", ".join(partials)
    else:
        status, reason = UNKNOWN, f"{len(passes)}/{check['repeats']} valid runs"
    return dict(check=ck, status=status, reason=reason, issues=issues, attempts=trace, failures=sorted(failures))


def combine(states, parent=False):
    if FAIL in states:
        return FAIL
    if states and all(s == PASS for s in states):
        return PASS
    if (parent and PASS in states) or PART in states:
        return PART
    return UNKNOWN


def score(reg):
    cms, verdicts = reg.cms, {}

    def evaluate(cm):
        if cm not in verdicts:
            rows = [observation(reg, cm, ck) for ck in cms[cm]["checks"]]
            deps = {d: evaluate(d) for d in cms[cm].get("requires", [])}
            verdicts[cm] = dict(status=combine([r["status"] for r in rows] + list(deps.values())),
                                checks=rows, requires=deps)
        return verdicts[cm]["status"]

    for cm in cms:
        if enabled(cms[cm]):
            evaluate(cm)
    views = {}
    for stage in STAGES:
        due = due_at(cms, stage)
        guards = {k for k in due if cms[k]["role"] == "guard"}
        entry = {k for k in due if cms[k]["role"] == "entry"}
        results = {k for k in due if cms[k]["role"] == "result"}
        public = {k for k in due if cms[k]["role"] == "public"}

        def view(items, gates):
            missing = sorted(k for k in items if evaluate(k) != PASS)
            blocked = sorted(k for k in gates if evaluate(k) != PASS)
            return dict(demonstrated=len(items) - len(missing), total=len(items), missing=missing,
                        blockers=blocked, ready=bool(items) and not (missing or blocked))

        views[stage] = dict(entry=view(entry, guards), milestone=view(entry | results, guards),
                            public=view(public, guards | entry | results))
    groups = defaultdict(set)
    for k in due_at(cms, STAGES[-1]):
        if cms[k]["role"] != "guard":
            groups[cms[k]["parent"]].add(k)
    parents = {}
    for parent, ids in sorted(groups.items()):
        states = [evaluate(k) for k in ids]
        if PASS not in states and any(c["parent"] == parent and "subset" in c and enabled(c)
                                      and evaluate(k) == PASS for k, c in cms.items()):
            states.append(PART)
        parents[parent] = {"status": combine(states, True), "clauses": sorted(ids)}
    upcoming = {stage: sorted(k for k, c in cms.items() if enabled(c) and STAGES.index(c["stage"]) > i)
                for i, stage in enumerate(STAGES)}
    return dict(verdicts=verdicts, stages=views, parents=parents, deferred=upcoming, overall={
        "demonstrated": sum(x["status"] == PASS for x in parents.values()), "total": len(parents)})


def review(reg):
    lenses = defaultdict(set)
    for cm, item in reg.cms.items():
        for tag in [item["parent"]] + item["refs"] + item.get("lenses", []):
            lenses[tag].add(cm)
            if tag.startswith("crit:"):
                lenses[tag.split(".")[0]].add(cm)
            for principle in reg.sources.get(tag, {}).get("basis", []):
                lenses[principle].add(cm)
        for ck in item["checks"]:
            for fixture in reg.checks[ck].get("fixtures", []):
                lenses[fixture].add(cm)
            lenses["input:" + reg.checks[ck]["input"]].add(cm)
            lenses["environment:" + reg.checks[ck]["environment"]].add(cm)
    return dict(state="frozen" if reg.frozen else "changed" if reg.head else "draft",
                digest=reg.token, head=reg.head, open=reg.pending, changes=reg.delta(),
                decisions=[s["decision"] for s in reg.snapshots.values()],
                sourceCounts=Counter(k.split(":")[0] for k in reg.sources),
                counts=counts(reg.plan), previousCounts=reg.baseline["counts"] if reg.head else None,
                inactive=sorted(k for k, c in reg.cms.items() if not enabled(c)), attempts=len(reg.events),
                lenses={k: sorted(v) for k, v in lenses.items()}, scores=score(reg) if reg.frozen else None)


def markdown(reg, report):
    lines = ["# Milestone coverage", "", "Generated from [scope](register.json) and [attempts](evidence.jsonl). "
             "Edit the source records and regenerate this view.", ""]
    scores = report["scores"]
    if not scores:
        lines += ["**Unmeasured** · " + report["state"] + " · no readiness decision.", ""]
    else:
        lines += ["Approved scope [" + reg.head + "](snapshots/" + reg.head + ".json)", ""]
    lines += ["Scope digest `" + reg.token + "`", "", " · ".join(f"{v} {k}" for k, v in report["sourceCounts"].items()),
              "", "## Scope by stage", "", "Counts include earlier commitments still in force. Undecided triggers are listed separately.", "",
              "| Stage | Entry | Trial results | Safeguards | Public obligations |",
              "| --- | ---: | ---: | ---: | ---: |"]
    for stage, c in report["counts"].items():
        lines.append(f"| {stage} | {c['entry']} | {c['result']} | {c['guard']} | {c['public']} |")
    if scores:
        lines += ["", "## Decisions", ""]
        for stage, views in scores["stages"].items():
            for view, result in views.items():
                status = "ready" if result["ready"] else "blocked" if result["total"] else "unmeasured"
                blockers = ", ".join(result["blockers"])
                lines.append(f"- {stage} · {view} · {result['demonstrated']}/{result['total']} · {status}"
                             + (" · blocked by " + blockers if blockers else ""))
        lines += ["", "Overall full requirements · {demonstrated}/{total}".format(**scores["overall"]), ""]
        for parent, p in scores["parents"].items():
            lines.append(f"- {parent} · {p['status']} · " + ", ".join(p["clauses"]))
    if reg.pending:
        lines += ["", "## Open scope questions", ""] + ["- " + item for item in reg.pending]
    if report["decisions"]:
        lines += ["", "## Scope history", ""]
        for d in report["decisions"]:
            lines.append(f"- [{d['id']}](snapshots/{d['id']}.json) · {d['date']} · {d['owner']} · {d['reason']}")
    lines += ["", "## Commitments", "", "| ID | Full requirement | Stage and role | Assertion | Related sources | Checks | Evidence |",
              "| --- | --- | --- | --- | --- | --- | --- |"]
    for k, c in reg.cms.items():
        v = scores["verdicts"].get(k) if scores else None
        detail = c["assertion"] + "".join(" · " + c[tag] for tag in ("subset", "reason") if tag in c)
        if "when" in c:
            detail += " · " + c["when"]["trigger"]
        if "replaces" in c:
            detail += " · Replaces " + ", ".join(c["replaces"])
        label = v["status"] if v else "Unmeasured" if enabled(c) else "Conditional"
        lines.append(f"| {k} | {c['parent']} | {c['stage']} · {c['role']} | {cell(detail)} | "
                     + ", ".join(c["refs"]) + " | " + ", ".join(c["checks"]) + " | " + label + " |")
    lines += ["", "## Procedures", ""]
    for k, c in reg.checks.items():
        lines.append(f"- {k} · {c['method']} · {c['environment']} · {c['operator']} · {c['procedure']}"
                     + (" Control · " + c["control"] if "control" in c else ""))
    if reg.plan["rules"]:
        lines += ["", "## Governance", ""] + [f"- {k} · {v}" for k, v in reg.plan["rules"].items()]
    if scores:
        lines += ["", "## Evidence detail", ""]
        for k, v in scores["verdicts"].items():
            for r in v["checks"]:
                lines.append(f"- {k} · {r['check']} · {r['reason']} · " + ", ".join(r["attempts"] + r["issues"]))
    return "\n".join(lines) + "\n"


def cell(value):
    return value.replace("|", "\\|").replace("\n", " ")
