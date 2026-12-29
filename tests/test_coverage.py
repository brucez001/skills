"""Public command tests run on fictional records, including real git worktrees."""
import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TOOL = Path(__file__).resolve().parents[1] / "plugins/bstack/skills/coverage-setup/scripts/register.py"
FIRST = "first_working"
NEXT = "initial_product"


def put(path, obj):
    path.write_text(json.dumps(obj))
    return path


def clause(parent, ck, role="entry", stage=FIRST, **extra):
    return dict(parent=parent, checks=[ck], refs=[], assertion="Observe " + ck,
                role=role, stage=stage, **extra)


def fixture():
    checks = {}
    for key, env, op in [("open", "local", "agent"), ("keys", "local", "agent"),
                         ("person", "tablet", "human"), ("host", "hosted", "agent"),
                         ("guard", "local", "agent"), ("full", "local", "agent")]:
        checks["CK-" + key] = dict(environment=env, operator=op, version="1", input="keyboard",
                                  method="journey", procedure="Inspect " + key, repeats=1, watch=["app"])
    checks["CK-open"].update(watch=["app", "binder", "scorer"], control="Reject a missing row")
    cms = {
        "CM-open": clause("feat:P01", "CK-open", subset="Full export follows"),
        "CM-reader": clause("crit:G01.1", "CK-person", "result"),
        "CM-web": clause("req:web", "CK-host", "public"),
        "CM-safe": clause("req:safety", "CK-guard", "guard"),
        "CM-full": clause("feat:P01", "CK-full", stage=NEXT, replaces=["CM-open"]),
    }
    cms["CM-open"].update(refs=["prin:P01", "req:alias"], checks=["CK-open", "CK-keys"])
    return dict(schema=1, owner="Casey", sources=[dict(format="json", path="tasks.json")], open=[],
                rules={"crit:G04.1": "scope policy"}, checks=checks, commitments=cms)


class Coverage(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve() / "project"
        self.root.mkdir()
        self.folder = self.root / ".agents/bstack/register"
        self.scope = self.folder / "register.json"
        self.plan = fixture()
        self.catalog = {k: k + " must hold" for k in ["feat:P01", "crit:G01.1", "prin:P01",
                        "req:web", "req:safety", "req:alias", "crit:G04.1"]}
        put(self.root / "tasks.json", self.catalog)
        self.seq = 0
        (self.root / "app").mkdir()
        for p in ("app/code", "binder", "scorer"):
            (self.root / p).write_text("original")
        self.cli("init", "--plan", put(self.root / "input", self.plan))

    def cli(self, *args, bad=False, root=None):
        p = subprocess.run([sys.executable, str(TOOL), "--project", str(root or self.root), *map(str, args)],
                           capture_output=True, text=True)
        if bad:
            self.assertNotEqual(0, p.returncode, args)
            self.assertNotIn("Traceback", p.stderr)
            return p.stderr
        self.assertEqual(0, p.returncode, p.stderr)
        return json.loads(p.stdout)

    def approve(self, key="DC-1", bad=False):
        state = self.cli("review")
        dec = dict(id=key, owner="Casey", authority="mock approval", reason="pilot", review="next build",
                   previous=state["head"], digest=state["digest"], date="2026-01-02")
        self.cli("freeze", put(self.root / "decision", dec), bad=bad)

    def receipt(self, ck, outcome="pass"):
        self.seq += 1
        ev = self.cli("prepare", "CK-" + ck)
        artifact = "summary" + str(self.seq)
        (self.root / artifact).write_text("safe evidence")
        ev.update(id="EV-" + str(self.seq), timestamp="2026-01-02T10:00:00Z", run=str(self.seq),
                  configuration="mock 1.0", control="rejected", artifact=artifact)
        for r in ev["results"]:
            r.update(outcome=outcome, observation="three rows")
        return ev

    def record(self, ev, bad=False):
        self.cli("import", put(self.root / "attempt", ev), bad=bad)

    def scores(self):
        return self.cli("review")["scores"]

    def test_draft_and_unmapped_no_scoring_or_import(self):
        self.cli("init", "--plan", self.root / "input", bad=True)
        self.assertIsNone(self.scores())
        self.cli("prepare", "CK-open", bad=True)
        self.record({}, bad=True)
        self.plan["commitments"]["CM-open"]["refs"].remove("req:alias")
        put(self.scope, self.plan)
        self.assertIn("unmapped req:alias", self.cli("review")["open"])
        self.approve(bad=True)

    def test_fail_closed_on_bad_identity_governance_prerequisites_and_cycles(self):
        for change in [dict(parent="P01"), dict(parent="feat:P01-P03"), dict(parent="feat:Q09"),
                       dict(parent="crit:G04.1"), dict(refs=["crit:G04.1"]),
                       dict(checks=["CK-void"]), dict(requires=["CM-open"]), dict(status="pass")]:
            plan = copy.deepcopy(self.plan)
            plan["commitments"]["CM-open"].update(change)
            put(self.scope, plan)
            self.cli("check", bad=True)
        self.plan["commitments"]["CM-clone"] = self.plan["commitments"]["CM-open"]
        put(self.scope, self.plan)
        self.cli("check", bad=True)
        self.scope.write_text('{"schema":1,"schema":1}')
        self.assertIn("duplicate", self.cli("check", bad=True))

    def test_boundaries_and_effective_inputs(self):
        self.approve()
        for ck, key, val in [("person", "operator", "agent"), ("person", "environment", "emulated"),
                             ("host", "environment", "local"), ("open", "build", "irrelevant"),
                             ("open", "artifact", "../data"), ("open", "procedureVersion", "0")]:
            ev = self.receipt(ck)
            ev[key] = val
            self.record(ev, bad=True)
        ev = self.receipt("open")
        self.record(ev)
        self.record(ev, bad=True)
        self.record(self.receipt("keys"))
        def verdict():
            return self.scores()["verdicts"]["CM-open"]["status"]
        (self.root / "other").write_text("irrelevant")
        self.assertEqual("Demonstrated", verdict())
        for name in ("app/untracked", "binder", "scorer", ev["artifact"]):
            path = self.root / name
            old = path.read_bytes() if path.exists() else None
            path.write_text("changed")
            scores = self.scores()["verdicts"]["CM-open"]
            self.assertEqual("Unverified", scores["status"])
            expected = "Unverified" if name == "app/untracked" else "Demonstrated"
            self.assertEqual(expected, scores["checks"][1]["status"])
            if old is None:
                path.unlink()
            else:
                path.write_bytes(old)
            self.assertEqual("Demonstrated", verdict())
        self.assertEqual(["CK-open"], self.cli("affected", "binder")["checks"])

    def test_overlapping_votes_subsets_guards_stages_and_public(self):
        self.approve()
        for ck in ("open", "keys", "guard"):
            self.record(self.receipt(ck))
        scores = self.scores()
        stage = scores["stages"][FIRST]
        self.assertTrue(stage["entry"]["ready"])
        self.assertEqual(1, stage["entry"]["total"])
        self.assertEqual(2, stage["milestone"]["total"])
        self.assertFalse(stage["milestone"]["ready"])
        self.assertEqual("Partial", scores["parents"]["feat:P01"]["status"])
        self.assertEqual(dict(total=3, demonstrated=0), scores["overall"])
        self.record(self.receipt("person"))
        scores = self.scores()
        self.assertTrue(scores["stages"][FIRST]["milestone"]["ready"])
        self.assertFalse(scores["stages"][FIRST]["public"]["ready"])
        self.assertFalse(scores["stages"][NEXT]["milestone"]["ready"])
        self.record(self.receipt("full"))
        self.record(self.receipt("host"))
        self.assertTrue(self.scores()["stages"][NEXT]["public"]["ready"])
        self.record(self.receipt("guard", "fail"))
        green = self.scores()["stages"][FIRST]["milestone"]
        self.assertEqual(green["total"], green["demonstrated"])
        self.assertFalse(green["ready"])
        self.assertEqual(["CM-safe"], green["blockers"])

    def test_conflict_and_corrective_build(self):
        self.approve()
        bad = self.receipt("person", "fail")
        self.record(bad)
        def retest():
            ev = self.receipt("person")
            ev.update(corrects=[bad["id"]], reason="fixed the input")
            self.record(ev)
            return self.scores()["verdicts"]["CM-reader"]["status"]
        (self.root / "other").write_text("new")
        self.assertEqual("Failed", retest())
        (self.root / "app/code").write_text("repaired")
        self.record(self.receipt("person"))
        self.assertEqual("Failed", self.scores()["verdicts"]["CM-reader"]["status"])
        self.assertEqual("Demonstrated", retest())

    def test_independent_results_required_controls_and_repeats(self):
        self.plan["checks"]["CK-open"]["repeats"] = 2
        self.plan["commitments"]["CM-open2"] = clause("feat:P01", "CK-open")
        self.plan["commitments"]["CM-open2"]["assertion"] = "Observe independent row order"
        put(self.scope, self.plan)
        self.approve()
        self.record(self.receipt("keys"))
        for control in ("accepted", None, "rejected", "rejected"):
            ev = self.receipt("open")
            ev["control"] = control
            ev["results"][1]["outcome"] = "fail"
            self.record(ev)
            scores = self.scores()["verdicts"]
            self.assertEqual("Failed", scores["CM-open2"]["status"])
            self.assertEqual("Demonstrated" if self.seq == 5 else "Unverified", scores["CM-open"]["status"])

    def test_later_ineffective_control_suspends_credit_until_retested(self):
        self.approve()
        self.record(self.receipt("keys"))
        self.record(self.receipt("open"))
        def state():
            return self.scores()["verdicts"]["CM-open"]["status"]
        self.assertEqual("Demonstrated", state())
        missed = self.receipt("open")
        missed["control"] = "accepted"
        self.record(missed)
        self.assertEqual("Unverified", state())
        self.record(self.receipt("open"))
        self.assertEqual("Demonstrated", state())
        self.record(self.receipt("open", "partial"))
        self.assertEqual("Partial", state())

    def test_budget_failure_and_entry_dependency_on_result(self):
        self.plan["commitments"]["CM-open"]["requires"] = ["CM-reader"]
        put(self.scope, self.plan)
        self.approve(bad=True)
        self.plan["commitments"]["CM-open"].pop("requires")
        self.plan["checks"]["CK-full"].update(metric="latency in ms", limit=15)
        put(self.scope, self.plan)
        self.approve()
        ev = self.receipt("full")
        ev["results"][0]["value"] = 20
        self.record(ev)
        v = self.scores()["verdicts"]["CM-full"]
        self.assertEqual("Failed", v["status"])
        self.assertEqual([ev["id"]], v["checks"][0]["failures"])

    def test_scope_drift_and_history(self):
        self.approve()
        self.record(self.receipt("person"))
        self.plan["commitments"]["CM-extra"] = clause("req:web", "CK-open", stage=NEXT)
        put(self.scope, self.plan)
        self.cli("check", bad=True)
        self.assertIsNone(self.scores())
        self.cli("freeze", self.root / "decision", bad=True)
        self.approve("DC-2")
        self.assertEqual("Demonstrated", self.scores()["verdicts"]["CM-reader"]["status"])
        self.catalog["crit:G01.1"] = "changed"
        put(self.root / "tasks.json", self.catalog)
        self.assertIsNone(self.scores())
        self.approve("DC-3")
        self.assertEqual("Unverified", self.scores()["verdicts"]["CM-reader"]["status"])
        history = self.folder / "snapshots/DC-1.json"
        history.write_text("{}")
        self.cli("review", bad=True)

    def test_deleted_or_edited_log_and_writer_collisions(self):
        self.approve()
        ev = self.receipt("person")
        (self.folder / ".writer").mkdir()
        self.record(ev, bad=True)
        (self.folder / ".writer").rmdir()
        self.record(ev)
        log = self.folder / "evidence.jsonl"
        log.write_text(log.read_text().replace("three rows", "one"))
        self.cli("review", bad=True)
        log.write_text("")
        self.cli("review", bad=True)

    def test_unknown_condition_invalid_subset_and_empty_entry(self):
        cm = self.plan["commitments"]
        cm["CM-full"]["when"] = dict(active=None, trigger="business plan")
        put(self.scope, self.plan)
        self.approve(bad=True)
        cm["CM-full"]["when"]["active"] = False
        put(self.scope, self.plan)
        self.approve(bad=True)
        cm["CM-full"]["when"]["active"] = True
        cm["CM-open"]["role"] = cm["CM-full"]["role"] = "result"
        put(self.scope, self.plan)
        self.approve(bad=True)

    def test_activation_and_approval_drift(self):
        (self.root / "rollout").write_text("private")
        self.plan["commitments"]["CM-web"]["when"] = dict(trigger="open access", active=False, input="rollout")
        put(self.scope, self.plan)
        self.approve()
        self.assertIn("CM-web", self.cli("review")["inactive"])
        (self.root / "rollout").write_text("public")
        changed = self.cli("review")
        self.assertIsNone(changed["scores"])
        self.assertEqual(["CM-web"], changed["changes"]["triggers"])
        self.plan["owner"] = "unapproved owner"
        put(self.scope, self.plan)
        self.approve("DC-2", bad=True)

    def test_builtin_source_inventory_and_deterministic_output(self):
        (self.root / "goals.md").write_text("## G01 Scope\n**Established** P01\n"
            "1. **G01.1** Test\n| W01 | Read | W02 | Open |\n| F1 · Case | Input |\n| R1 | Work |\n")
        (self.root / "features.md").write_text("| P01 | Open | Read | Score |\n")
        (self.root / "principles.md").write_text("## P01 Open offline\n**Established**\n")
        self.plan["sources"] = [dict(path=k + ".md", format=k) for k in ("features", "goals", "principles")]
        put(self.root / "tasks.json", {k:v for k,v in self.catalog.items() if k.startswith(("req:", "crit:G04"))})
        self.plan["sources"].append(dict(format="json", path="tasks.json"))
        put(self.scope, self.plan)
        self.assertEqual(set(self.catalog) | {"wf:W01", "wf:W02", "fix:G01/F1", "fix:G01/R1"},
                         set(self.cli("inventory")))
        self.cli("render")
        before = (self.folder / "register.md").read_bytes()
        self.cli("render")
        self.assertEqual(before, (self.folder / "register.md").read_bytes())

    def test_measurement_does_not_imply_budget(self):
        self.plan["checks"]["CK-keys"]["metric"] = "latency in ms"
        self.plan["checks"]["CK-full"].update(metric="latency in ms", limit=None)
        put(self.scope, self.plan)
        self.approve()
        self.record(self.receipt("open"))
        for ck in ("keys", "full"):
            ev = self.receipt(ck)
            ev["results"][0]["value"] = 12
            self.record(ev)
        v = self.scores()["verdicts"]
        self.assertEqual("Demonstrated", v["CM-open"]["status"])
        self.assertEqual("Unverified", v["CM-full"]["status"])

    def test_linked_worktree_reads_shared_register_and_local_build(self):
        def git(*args):
            subprocess.run(["git", "-C", str(self.root), *args], capture_output=True, check=True)
        git("init")
        git("add", "tasks.json", "app", "binder", "scorer")
        git("-c", "user.name=Test", "-c", "user.email=test@example.invalid", "commit", "-m", "fixture")
        linked = self.root.parent / "linked"
        git("worktree", "add", "--detach", str(linked))
        self.approve()
        self.record(self.receipt("person"))
        (linked / "app/code").write_text("linked branch change")
        report = self.cli("review", root=linked)
        self.assertEqual("DC-1", report["head"])
        self.assertEqual("Unverified", report["scores"]["verdicts"]["CM-reader"]["status"])
        self.assertEqual("Demonstrated", self.scores()["verdicts"]["CM-reader"]["status"])
