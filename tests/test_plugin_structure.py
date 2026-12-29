import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

LEFT_OUT_SKILLS = [
    "arena", "swarm", "figure-it-out", "statechart", "why", "recall", "ketchup",
    "ketchup-video", "in-your-own-words", "bro", "unslop", "technical-writing",
    "sharpen", "reflect", "show-me-your-work", "tdd",
    "benchmark-checklist", "blast-radius", "automate-me", "make-bot-ui",
    "poteto-help", "poteto-mode", "interrogate", "no-comments", "setup-pstack",
    "create-verification-skill", "maintain-verification-skill",
    "create-formal-verification-skill", "maintain-formal-verification-skill",
    "deslop", "control-ui", "control-cli",
]
LEFT_OUT_PRINCIPLES = [
    "attack-the-premise", "boundary-discipline", "build-the-lever",
    "experience-first", "explain-the-number", "make-operations-idempotent",
    "never-block-on-the-human", "test-behavior-not-implementation",
]
LEFT_OUT_PLAYBOOKS = [
    "perf-issue", "hillclimb", "runtime-forensics", "trace-forensics",
    "prototype", "visual-parity", "eval", "shipping", "autonomous-run",
    "autopilot-full", "autopilot-stack", "session-pickup", "pause-safely",
    "worktree-cleanup",
]
FOREIGN_WORDS = [r"cursor-team-kit", r"poteto", r"\bpstack\b", r"subagent_type", r"\.cursor\b"]
# Plugin files that may name pstack: attribution and the Claude Code mapping table.
FOREIGN_ALLOWED = {"NOTICE", "LICENSE", "README.md", "docs/harness/claude-code.md"}
HOST_SKILLS = {"skill-creator"}
# Skills that serve every project take each project's conventions from its own files,
# and describe the style on its own terms rather than as one person's.
PROJECT_NEUTRAL_SKILLS = {"coverage-setup", "coverage-review", "coverage-update", "pr", "design-principles", "project-goals", "empirical-research"}
PROJECT_WORDS = re.compile(r"bruce|cantor|coinjar|\[(?:WEB|MOBILE|MISC)\]", re.I)
PR_SKILL = ROOT / "plugins/bstack/skills/pr"
PR_SECTIONS = [
    "Summary", "Before merging", "Screenshots", "Cause", "Changes",
    "Usage", "Testing", "Not yet verified", "Also fixed",
]
PR_REQUIRED_SECTIONS = {"Summary", "Changes"}
MARKDOWN_FENCE = re.compile(r"^(`{3,4})markdown\n(.*?)^\1$", re.MULTILINE | re.DOTALL)

LINK = re.compile(r"\]\(([^)\s]+)\)")
BOLD_SKILL = re.compile(r"\*\*([a-z][a-z0-9-]*)\*\*")
INVOKED_SKILL = re.compile(r"[$/]bstack:([\w-]+)")
README_SKILL_ROW = re.compile(r"^\| `([\w-]+)` \|", re.MULTILINE)
PRINCIPLE_INDEX_ENTRY = re.compile(r"^- \*\*([^*]+?)\.?\*\*(?: \(\*\*(principle-[a-z-]+)\*\*\))?", re.MULTILINE)
BSTACK = ROOT / "plugins/bstack"


def frontmatter(path):
    text = path.read_text()
    if not text.startswith("---\n"):
        return None
    end = text.index("\n---", 4)
    fields = {}
    for line in text[4:end].splitlines():
        if ":" in line and not line.startswith((" ", "\t")):
            key, value = line.split(":", 1)
            fields[key.strip()] = value.strip().strip('"')
    return fields


def plugin_dirs():
    market = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text())
    return [ROOT / p["source"] for p in market["plugins"]]


class MarketplaceTest(unittest.TestCase):
    def test_both_marketplaces_list_the_same_plugins(self):
        claude = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text())
        codex = json.loads((ROOT / ".agents/plugins/marketplace.json").read_text())
        self.assertEqual(claude["name"], codex["name"])
        self.assertNotEqual(claude["name"], "agent-skills", "Claude Code reserves agent-skills for Anthropic")
        self.assertEqual(
            sorted((p["name"], str((ROOT / p["source"]).resolve())) for p in claude["plugins"]),
            sorted((p["name"], str((ROOT / p["source"]["path"]).resolve())) for p in codex["plugins"]),
        )

    def test_manifests_agree(self):
        for plugin in plugin_dirs():
            with self.subTest(plugin=plugin.name):
                claude = json.loads((plugin / ".claude-plugin/plugin.json").read_text())
                codex = json.loads((plugin / ".codex-plugin/plugin.json").read_text())
                self.assertEqual(claude["name"], plugin.name)
                self.assertEqual(codex["name"], plugin.name)
                self.assertEqual(claude["version"], codex["version"])
                self.assertEqual(codex.get("skills"), "./skills/")


class SkillTest(unittest.TestCase):
    def plugin_skills(self):
        for plugin in plugin_dirs():
            for skill in sorted((plugin / "skills").glob("*/SKILL.md")):
                yield skill.parent

    def test_frontmatter(self):
        standalone = sorted((ROOT / "skills").glob("*/"))
        for skill in [*standalone, *self.plugin_skills()]:
            with self.subTest(skill=skill.name):
                fields = frontmatter(skill / "SKILL.md")
                self.assertIsNotNone(fields, "missing frontmatter")
                self.assertEqual(fields.get("name"), skill.name)
                self.assertTrue(fields.get("description"))

    def test_npx_skills_lists_only_standalone_skills(self):
        hidden = re.compile(r'^metadata:\n  internal: "true"$', re.MULTILINE)
        standalone = sorted((ROOT / "skills").glob("*/"))
        for skill, should_hide in [*((s, False) for s in standalone), *((s, True) for s in self.plugin_skills())]:
            with self.subTest(skill=str(skill.relative_to(ROOT))):
                head = (skill / "SKILL.md").read_text().split("\n---", 1)[0]
                self.assertEqual(bool(hidden.search(head)), should_hide, "npx skills shows only standalone skills")

    def test_principles_are_hidden_in_both_hosts(self):
        for skill in self.plugin_skills():
            if not skill.name.startswith("principle-"):
                continue
            with self.subTest(skill=skill.name):
                self.assertEqual(frontmatter(skill / "SKILL.md").get("disable-model-invocation"), "true")
                policy = (skill / "agents/openai.yaml").read_text()
                self.assertRegex(policy, r"allow_implicit_invocation:\s*false")

    def test_the_pr_skill_is_picked_automatically(self):
        skill = ROOT / "plugins/bstack/skills/pr"
        self.assertNotIn("disable-model-invocation", frontmatter(skill / "SKILL.md"))
        self.assertNotRegex((skill / "agents/openai.yaml").read_text(), r"allow_implicit_invocation:\s*false")

    def test_codex_shows_plugin_skills_by_their_lowercase_name(self):
        for skill in self.plugin_skills():
            with self.subTest(skill=str(skill.relative_to(ROOT))):
                name = f"{skill.parents[1].name}:{skill.name}"
                config = (skill / "agents/openai.yaml").read_text()
                self.assertIn(f'display_name: "{name}"', config, "without it the Codex app title-cases the name")


    def test_skills_with_tool_steps_point_claude_code_at_the_harness(self):
        for skill in self.plugin_skills():
            text = (skill / "SKILL.md").read_text()
            body = text.split("---", 2)[-1]
            if "spawn_agent" in body or "$bstack:" in body:
                with self.subTest(skill=skill.name):
                    self.assertIn("../../docs/harness/claude-code.md", text)


class ContentTest(unittest.TestCase):
    def plugin_markdown_files(self):
        for plugin in plugin_dirs():
            yield from sorted(plugin.rglob("*.md"))

    def test_relative_links_resolve(self):
        for path in [*(ROOT / "skills").rglob("*.md"), *self.plugin_markdown_files()]:
            for target in LINK.findall(path.read_text()):
                if re.match(r"^(https?:|mailto:|#|<)", target):
                    continue
                file_part = target.split("#", 1)[0]
                with self.subTest(file=str(path.relative_to(ROOT)), link=target):
                    self.assertTrue((path.parent / file_part).exists())

    def test_skill_references_name_a_skill(self):
        for plugin in plugin_dirs():
            skills = {s.parent.name for s in (plugin / "skills").glob("*/SKILL.md")}
            for path in sorted(plugin.rglob("*.md")):
                text = path.read_text()
                for name in INVOKED_SKILL.findall(text):
                    with self.subTest(file=str(path.relative_to(ROOT)), invoked=name):
                        self.assertIn(name, skills)
                for name in BOLD_SKILL.findall(text):
                    with self.subTest(file=str(path.relative_to(ROOT)), bold=name):
                        self.assertTrue(
                            name in skills | HOST_SKILLS or f"principle-{name}" in skills,
                            "lowercase bold names a skill, or a principle without its prefix",
                        )

    def test_readme_lists_every_skill_but_the_principles(self):
        for plugin in plugin_dirs():
            with self.subTest(plugin=plugin.name):
                skills = {s.parent.name for s in (plugin / "skills").glob("*/SKILL.md")}
                listed = README_SKILL_ROW.findall((plugin / "README.md").read_text())
                self.assertEqual(sorted(listed), sorted(s for s in skills if not s.startswith("principle-")))

    def test_mode_indexes_every_principle(self):
        index = (BSTACK / "skills/mode/SKILL.md").read_text().split("\n## Principles\n", 1)[1].split("\n## ", 1)[0]
        indexed = [
            name or "principle-" + re.sub(r"[^a-z0-9 -]", "", title.lower()).replace(" ", "-")
            for title, name in PRINCIPLE_INDEX_ENTRY.findall(index)
        ]
        principles = [p.parent.name for p in (BSTACK / "skills").glob("principle-*/SKILL.md")]
        self.assertEqual(sorted(indexed), sorted(principles), "each principle has one entry in mode's index, and each entry names a skill")

    def test_no_left_out_skill_is_referenced(self):
        names = "|".join(re.escape(n) for n in LEFT_OUT_SKILLS)
        principles = "|".join(re.escape(n) for n in LEFT_OUT_PRINCIPLES)
        playbooks = "|".join(re.escape(n) for n in LEFT_OUT_PLAYBOOKS)
        patterns = [
            re.compile(rf"\*\*(?:{names})\*\*"),
            re.compile(rf"\$(?:bstack:)?(?:{names})\b"),
            re.compile(rf"/bstack:(?:{names})\b"),
            re.compile(rf"\b(?:{names})/SKILL\.md"),
            re.compile(rf"principle-(?:{principles})\b"),
            re.compile(rf"\*\*(?:{principles})\*\*"),
            re.compile(rf"playbooks/(?:{playbooks})\.md"),
        ]
        for path in self.plugin_markdown_files():
            text = path.read_text()
            for pattern in patterns:
                with self.subTest(file=str(path.relative_to(ROOT)), pattern=pattern.pattern[:40]):
                    self.assertEqual(pattern.findall(text), [])

    def test_no_foreign_host_names(self):
        for plugin in plugin_dirs():
            for path in sorted(plugin.rglob("*")):
                if not path.is_file() or str(path.relative_to(plugin)) in FOREIGN_ALLOWED or path.suffix not in {".md", ".yaml", ".json", ".py"}:
                    continue
                text = path.read_text().lower()
                for word in FOREIGN_WORDS:
                    with self.subTest(file=str(path.relative_to(ROOT)), word=word):
                        self.assertIsNone(re.search(word, text), f"{word} in {path.relative_to(ROOT)}")

    def test_project_neutral_skills_name_no_project_or_person(self):
        for name in PROJECT_NEUTRAL_SKILLS:
            for path in sorted((ROOT / "plugins/bstack/skills" / name).rglob("*")):
                if path.is_file():
                    with self.subTest(file=str(path.relative_to(ROOT))):
                        self.assertIsNone(PROJECT_WORDS.search(path.read_text()))

    def test_the_pr_skill_lists_the_agreed_sections_in_order(self):
        body = (PR_SKILL / "SKILL.md").read_text().split("\n## Body\n", 1)[1]
        skeleton = MARKDOWN_FENCE.search(body).group(2)
        self.assertEqual(re.findall(r"^## (.+)$", skeleton, re.MULTILINE), PR_SECTIONS)

    def test_pr_example_bodies_follow_the_sections(self):
        examples = (PR_SKILL / "references/examples.md").read_text()
        visuals = (PR_SKILL / "references/visuals.md").read_text()
        bodies = [m.group(2) for m in MARKDOWN_FENCE.finditer(examples)]
        bodies += [m.group(2) for m in MARKDOWN_FENCE.finditer(visuals.split("\n## Example body\n", 1)[1])]
        self.assertGreater(len(bodies), 10)
        for body in bodies:
            parts = re.split(r"^## (.+)\n", body, flags=re.MULTILINE)
            headings, contents = parts[1::2], parts[2::2]
            with self.subTest(body=body[:60]):
                preamble = [line for line in parts[0].splitlines() if line.strip()]
                self.assertTrue(all(line.startswith(">") for line in preamble), "only a callout may sit above Summary")
                self.assertTrue(PR_REQUIRED_SECTIONS <= set(headings))
                self.assertTrue(set(headings) <= set(PR_SECTIONS), headings)
                self.assertEqual(headings, sorted(headings, key=PR_SECTIONS.index))
                self.assertTrue(all(c.strip() for c in contents), "no empty sections")


if __name__ == "__main__":
    unittest.main()
