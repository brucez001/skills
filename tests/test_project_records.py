"""Behavior of bstack's optional project records and the three entry points."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SKILLS = Path(__file__).resolve().parents[1] / "plugins/bstack/skills"
CHECK = SKILLS / "project-goals/scripts/check.py"
PRODUCT_SKILLS = ("design-principles", "project-goals", "empirical-research")


class WorkflowTest(unittest.TestCase):
    def test_setup_and_mode_can_reach_all_three_skills(self):
        for caller in ("setup-bstack", "mode"):
            body = (SKILLS / caller / "SKILL.md").read_text()
            for name in PRODUCT_SKILLS:
                with self.subTest(caller=caller, name=name):
                    self.assertIn(f"](../{name}/SKILL.md)", body)

    def test_the_hosts_can_select_each_skill(self):
        for name in PRODUCT_SKILLS:
            with self.subTest(name=name):
                skill = SKILLS / name
                head = (skill / "SKILL.md").read_text().split("---", 2)[1]
                self.assertNotIn("disable-model-invocation", head)
                self.assertNotIn("allow_implicit_invocation: false", (skill / "agents/openai.yaml").read_text())


class ProjectRecordsTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / ".agents/bstack"
        self.research = self.root / "research"
        self.research.mkdir(parents=True)
        self.principles = self.root / "principles.md"
        self.goals = self.root / "goals.md"
        self.index = self.research / "index.md"
        self.study = self.research / "R001-restore.md"

    def check(self, problem=None):
        def snapshot():
            return {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        before = snapshot()
        run = subprocess.run([sys.executable, str(CHECK), str(self.root)], capture_output=True, text=True)
        self.assertEqual(snapshot(), before)
        self.assertEqual(run.returncode, int(problem is not None), run.stderr)
        if problem:
            self.assertIn(problem, run.stderr)

    def records(self):
        self.principles.write_text("## P01 Preserve work\n\n**Established**\nKeep the original.\n")
        self.goals.write_text("## G01 Restore\n**Established** P01\nReopen both copies.\n")
        self.index.write_text("[First study](R001-restore.md)\n")
        self.study.write_text("# R001 Recovery\nG01\n[Input](../goals.md#restore)\n")

    def test_complete_project_and_partial_setup(self):
        self.records()
        self.check()
        self.study.unlink()
        self.index.unlink()
        self.goals.unlink()
        self.check()

    def test_standalone_study(self):
        self.index.write_text("[Pilot](R001-restore.md)")
        self.study.write_text("# R001 Recovery\nStandalone\nRestore a copy.\n")
        self.check()

    def test_no_silent_pass_for_wrong_directory_or_empty_draft(self):
        self.check("No default")
        self.goals.write_text("## G01 Restore\n**Proposed**\n")
        self.check("body")

    def test_unknown_principle_and_goal(self):
        self.records()
        self.principles.unlink()
        self.check("G01: unknown P01")
        self.goals.unlink()
        self.check("R001: unknown G01")

    def test_proposals_cannot_bind_established_goals(self):
        self.records()
        for status in ("Proposed", "Retired"):
            self.principles.write_text(f"## P01 Preserve work\n**{status}**\nKeep both.\n")
            self.check(f"cannot depend on {status} P01")
        self.goals.write_text("## G01 Restore\n**Proposed** P01\nReopen both.\n")
        self.check()

    def test_duplicate_ids_including_study_collision(self):
        self.records()
        self.principles.write_text(self.principles.read_text() * 2)
        self.check("duplicate P01")
        self.records()
        (self.research / "R001-another.md").write_text(self.study.read_text())
        self.check("duplicate R001")

    def test_missing_evidence_and_unindexed_study(self):
        self.records()
        self.index.write_text("[Pilot](R002-missing.md)\n")
        self.check("missing link R002-missing.md")
        self.index.write_text("No studies yet\n")
        self.check("missing link in research/index.md")
        self.records()
        self.study.write_text("# R001 Recovery\nG01\n[Trace](lost.txt)\n")
        self.check("missing link lost.txt")

    def test_examples_do_not_invent_ids_or_missing_files(self):
        self.records()
        with self.study.open("a") as out:
            out.write("\n```text\n[ignore](missing)\n```\n")
        with self.principles.open("a") as out:
            out.write("\n```text\n## P01 Example only\n```\n")
        self.check()
