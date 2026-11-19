import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

LEFT_OUT_SKILLS = [
    "arena", "swarm", "figure-it-out", "statechart", "why", "recall", "ketchup",
    "ketchup-video", "in-your-own-words", "bro", "unslop", "technical-writing",
    "sharpen", "reflect", "correct", "show-me-your-work", "tdd",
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

LINK = re.compile(r"\]\(([^)\s]+)\)")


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

    def test_npx_skills_lists_standalone_skills_then_each_plugin(self):
        claude = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text())
        standalone = json.loads((ROOT / ".claude-plugin/plugin.json").read_text())
        groups = [(entry["name"], ROOT / entry["source"], entry.get("skills")) for entry in claude["plugins"]]
        groups.append((standalone["name"], ROOT, standalone.get("skills")))
        for name, base, listed in groups:
            with self.subTest(group=name):
                skills = sorted((base / "skills").glob("*/SKILL.md"))
                self.assertEqual(
                    listed,
                    [f"./skills/{skill.parent.name}" for skill in skills],
                    "npx skills groups only the skills a manifest lists",
                )
        self.assertLess(
            standalone["name"],
            min(entry["name"] for entry in claude["plugins"]),
            "npx skills orders groups by name, and standalone skills should come first",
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

    def test_principles_are_hidden_in_both_hosts(self):
        for skill in self.plugin_skills():
            if not skill.name.startswith("principle-"):
                continue
            with self.subTest(skill=skill.name):
                self.assertEqual(frontmatter(skill / "SKILL.md").get("disable-model-invocation"), "true")
                policy = (skill / "agents/openai.yaml").read_text()
                self.assertRegex(policy, r"allow_implicit_invocation:\s*false")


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


if __name__ == "__main__":
    unittest.main()
