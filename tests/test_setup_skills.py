"""Structure checks for setup-bstack, mem-setup and mem-update."""

import re
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS = ROOT / "plugins" / "bstack" / "skills"
NAMES = ("setup-bstack", "mem-setup", "mem-update")
EXPLICIT = ("setup-bstack", "mem-setup")

PROJECT_HEADINGS = [
    "# <Project> for bstack",
    "## Read first",
    "## Verification map",
    "## Review",
    "## Delivery",
    "## Pull requests",
    "## Records",
]

# Built from parts so this file does not contain the words it forbids.
FORBIDDEN = [
    "".join(("cur", "sor")),
    "".join(("pot", "eto")),
    "".join(("p", "stack")),
]

def markdown_files(name):
    return sorted((SKILLS / name).rglob("*.md"))


def frontmatter(path):
    text = path.read_text(encoding="utf-8")
    match = re.match(r"---\n(.*?)\n---\n", text, re.S)
    assert match, f"{path} has no front matter"
    fields = {}
    for line in match.group(1).splitlines():
        key, _, value = line.partition(":")
        fields[key.strip()] = value.strip()
    return fields


def links(path):
    text = path.read_text(encoding="utf-8")
    text = re.sub(r"```.*?```", "", text, flags=re.S)
    text = re.sub(r"`[^`\n]*`", "", text)
    return re.findall(r"\]\(([^)\s]+)\)", text)


class FrontmatterTest(unittest.TestCase):
    def test_name_matches_the_folder_and_a_description_exists(self):
        for name in NAMES:
            with self.subTest(skill=name):
                fields = frontmatter(SKILLS / name / "SKILL.md")
                self.assertEqual(fields["name"], name)
                self.assertTrue(fields["description"])

    def test_explicit_skills_are_not_invoked_by_the_model(self):
        for name in EXPLICIT:
            with self.subTest(skill=name):
                fields = frontmatter(SKILLS / name / "SKILL.md")
                self.assertEqual(fields.get("disable-model-invocation"), "true")
                self.assertIn(f"$bstack:{name}", fields["description"])

    def test_mem_update_is_picked_automatically(self):
        fields = frontmatter(SKILLS / "mem-update" / "SKILL.md")
        self.assertNotIn("disable-model-invocation", fields)
        self.assertIn("remember", fields["description"])
        self.assertIn("update memory", fields["description"])


class LinkTest(unittest.TestCase):
    def test_relative_links_resolve(self):
        for name in NAMES:
            for path in markdown_files(name):
                for target in links(path):
                    if re.match(r"^[a-z][a-z0-9+.-]*:", target) or target.startswith("#"):
                        continue
                    with self.subTest(file=str(path.relative_to(SKILLS)), link=target):
                        self.assertTrue((path.parent / target.split("#")[0]).exists())

    def test_the_inbox_spec_and_formats_are_where_the_skills_say(self):
        for rel in ("inbox-note.md", "entry-formats.md", "memory-md.md"):
            self.assertTrue((SKILLS / "mem-update" / "references" / rel).is_file())
        self.assertTrue((SKILLS / "setup-bstack" / "references" / "project-template.md").is_file())


class ContentTest(unittest.TestCase):
    def test_the_project_template_has_the_agreed_headings_in_order(self):
        text = (SKILLS / "setup-bstack" / "references" / "project-template.md").read_text()
        block = re.search(r"```markdown\n(.*?)```", text, re.S).group(1)
        found = [l for l in block.splitlines() if l.startswith("#")]
        self.assertEqual(found, PROJECT_HEADINGS)
        self.assertIn("| Check | Command | Proof kind | Required when |", block)

    def test_mode_and_the_project_template_list_the_same_proof_kinds(self):
        template = (SKILLS / "setup-bstack" / "references" / "project-template.md").read_text()
        mode = (SKILLS / "mode" / "SKILL.md").read_text()
        in_template = re.findall(r"^\| `([a-z]+)` \|", template, re.M)
        in_mode = re.findall(r"^- `([a-z]+)`: ", mode.split("## Verification", 1)[1], re.M)
        self.assertTrue(in_template)
        self.assertEqual(in_mode, in_template)

    def test_the_inbox_spec_carries_the_agreed_format(self):
        text = (SKILLS / "mem-update" / "references" / "inbox-note.md").read_text()
        self.assertIn(".agents/memory/inbox/<YYYYMMDD-HHMMSS>-<slug>.md", text)
        self.assertIn("kind: decision | correction | state | lesson", text)
        self.assertIn("source: <branch, commit or PR; the chat if known>", text)

    def test_no_forbidden_names_or_style_slips(self):
        pattern = re.compile("|".join(FORBIDDEN), re.I)
        for name in NAMES:
            for path in markdown_files(name) + sorted((SKILLS / name).rglob("*.py")):
                text = path.read_text(encoding="utf-8")
                with self.subTest(file=str(path.relative_to(SKILLS))):
                    self.assertIsNone(pattern.search(text))
                    self.assertNotIn("\u2014", text)

    def test_scripts_are_standard_library_only(self):
        stdlib_only = {
            "argparse", "contextlib", "datetime", "hashlib", "json", "os", "re",
            "shutil", "subprocess", "sys", "tempfile", "time", "uuid", "pathlib", "urllib.parse",
        }
        for path in (SKILLS / "mem-update" / "scripts").glob("*.py"):
            for line in path.read_text().splitlines():
                match = re.match(r"^(?:import|from)\s+([\w.]+)", line)
                if match:
                    module = match.group(1)
                    with self.subTest(file=path.name, module=module):
                        self.assertTrue(module in stdlib_only or module == "memlib", module)


GIT_PATH_COMMAND = "git rev-parse --path-format=absolute --git-path info/exclude"


class ExcludePathTest(unittest.TestCase):
    def test_a_literal_dot_git_exclude_path_appears_only_in_a_warning_against_it(self):
        for name in NAMES:
            for path in markdown_files(name):
                with self.subTest(file=str(path.relative_to(SKILLS))):
                    for line in path.read_text().splitlines():
                        if ".git/info/exclude" in line:
                            self.assertRegex(line, r"[Nn]ever write `\.git/info/exclude`")

    def test_every_place_that_appends_uses_the_git_path_command(self):
        for rel in ("setup-bstack/SKILL.md", "mem-setup/SKILL.md", "setup-bstack/references/repository-kind.md"):
            with self.subTest(file=rel):
                self.assertIn(GIT_PATH_COMMAND, (SKILLS / rel).read_text())

    def test_the_command_finds_the_shared_file_from_a_linked_worktree(self):
        with tempfile.TemporaryDirectory() as tmp:
            main, linked = Path(tmp).resolve() / "main", Path(tmp).resolve() / "linked"
            env = {"GIT_AUTHOR_NAME": "T", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "T", "GIT_COMMITTER_EMAIL": "t@t"}
            def git(cwd, *args):
                import os
                proc = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, env={**os.environ, **env})
                self.assertEqual(proc.returncode, 0, proc.stderr)
                return proc.stdout.strip()
            main.mkdir()
            git(main, "init", "-q")
            git(main, "commit", "-q", "--allow-empty", "-m", "i")
            git(main, "worktree", "add", "-q", str(linked))
            self.assertTrue((linked / ".git").is_file())
            found = Path(git(linked, *GIT_PATH_COMMAND.split()[1:]))
            self.assertEqual(found, main / ".git" / "info" / "exclude")
            found.parent.mkdir(exist_ok=True)
            with found.open("a") as fh:
                fh.write(".agents/memory/\n")
            self.assertIn(".agents/memory/", (main / ".git" / "info" / "exclude").read_text())


class ReadRuleTest(unittest.TestCase):
    def blocks(self):
        text = (SKILLS / "mem-setup" / "references" / "read-rule.md").read_text()
        return re.findall(r"```markdown\n(.*?)```", text, re.S)

    def test_both_rule_texts_locate_memory_in_the_main_checkout(self):
        project, profile = self.blocks()
        for block in (project, profile):
            self.assertIn("Memory lives in the main checkout", block)
            self.assertIn("parent of `git rev-parse --path-format=absolute --git-common-dir`", block)

    def test_the_team_text_does_not_look_for_memory_in_the_current_worktree(self):
        _project, profile = self.blocks()
        self.assertIn("main checkout has `.agents/memory/MEMORY.md`", profile)
        self.assertNotIn("When the repository has", profile)


class ImportShapeTest(unittest.TestCase):
    def text(self):
        return (SKILLS / "mem-setup" / "references" / "import-formats.md").read_text()

    def test_an_own_loop_is_scripts_or_automation_not_a_protocol_document(self):
        row = next(l for l in self.text().splitlines() if l.startswith("| **Own loop**"))
        self.assertIn("scripts or automation that write the memory", row)
        self.assertIn("protocol document alone does not make an own loop", row)
        self.assertNotIn("a daily review protocol,", row)

    def test_the_protocol_only_case_is_flat_topics_with_bruce_owning_the_cutover(self):
        text = self.text()
        section = text.split("## A review protocol without a loop")[1].split("\n## ")[0]
        self.assertIn("Cantor", section)
        self.assertIn("StepView", section)
        self.assertIn("keep it as a topic or archive it", section)
        self.assertIn("Bruce's action", section)
        self.assertIn("flat topics, not an own loop", section)

    def test_mem_setup_names_the_confirmation_item_and_the_import_report_rules(self):
        text = (SKILLS / "mem-setup" / "SKILL.md").read_text()
        self.assertIn("Confirmation items", text)
        self.assertIn("pre-existing", text)
        self.assertIn("changes.py --discard --run <run_id>", text)
        self.assertIn("check.py --run <run_id>", text)


class MemUpdateStepsTest(unittest.TestCase):
    def spans(self):
        text = (SKILLS / "mem-update" / "SKILL.md").read_text()
        return re.findall(r"`([^`\n]+)`", text)

    def test_every_script_call_in_the_steps_passes_the_run_id(self):
        calls = [s for s in self.spans() if re.match(r"(check\.py|changes\.py) .*(--apply|--ack|--fail|--discard)", s)]
        self.assertGreaterEqual(len(calls), 4)
        for call in calls:
            with self.subTest(call=call):
                self.assertIn("--run <run_id>", call)

    def test_the_fold_step_says_to_cite_evidence_not_the_note_file(self):
        text = (SKILLS / "mem-update" / "SKILL.md").read_text()
        self.assertIn("Never link to the note file", text)

    def test_step_three_gives_the_recovery_for_each_kind_of_exit_one(self):
        text = (SKILLS / "mem-update" / "SKILL.md").read_text()
        for needle in ("`error_kind` `staged`", "`error_kind` `runtime`", "`error_kind` `lock`", "`holder`",
                       "retry once", "only when Bruce confirms no other session is running", "`--fail` takes the lock too"):
            with self.subTest(needle=needle):
                self.assertIn(needle, text)

    def test_step_three_explains_pre_existing_errors(self):
        text = (SKILLS / "mem-update" / "SKILL.md").read_text()
        self.assertIn("pre-existing", text)
        self.assertIn("Secret findings always fail", text)


if __name__ == "__main__":
    unittest.main()
