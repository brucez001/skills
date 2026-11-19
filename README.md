# agent-skills

Bruce's standalone skills and plugins for Codex and Claude Code.

| Name | Type | Use |
| --- | --- | --- |
| [ask-claude](skills/ask-claude/SKILL.md) | Standalone skill | Check the local Claude Code connection and delegate work in a terminal or headless session |
| [bstack](plugins/bstack/README.md) | Plugin | Engineering workflow with playbooks, principle skills, review skills and project memory |

## Install with `npx skills`

```bash
npx skills@latest add brucez001/agent-skills
```

The picker lists standalone skills under **Agent Skills**, then each plugin's skills under the plugin's name, such as **Bstack**. Select a group to take all of its skills, or select single skills. Add `-g` to install for every project.

```bash
# List what the repository offers
npx skills@latest add brucez001/agent-skills --list
# Install one skill without the picker
npx skills@latest add brucez001/agent-skills --skill ask-claude -g
```

`npx skills` installs only skills. Selecting **Bstack** copies its skills out of the plugin, without the `bstack:` prefix or the plugin's shared `docs/`. Install bstack as a plugin for the full workflow.

## Install a plugin

The marketplace is named `agent-plugins` because Claude Code reserves `agent-skills` for Anthropic.

### Claude Code

```bash
claude plugin marketplace add brucez001/agent-skills
claude plugin install bstack@agent-plugins
```

After a version bump, run `claude plugin marketplace update agent-plugins` and then `claude plugin update bstack@agent-plugins`.

### Codex

```bash
codex plugin marketplace add brucez001/agent-skills
codex plugin add bstack@agent-plugins
```

After a version bump, run `codex plugin marketplace upgrade` and then `codex plugin add bstack@agent-plugins` again. For the Jarvis profile, prefix the commands with `CODEX_HOME=~/.config/jarvis/codex`. Use one install method per profile, or every skill is listed twice.

## Work on this checkout

Codex reads skills from `.agents/skills/` in a project and from `~/.agents/skills/` for every project. Link a skill or plugin folder so edits apply in the next chat. A linked plugin folder gets its `bstack:` prefix from `.claude-plugin/plugin.json`.

```bash
mkdir -p ~/.agents/skills
ln -s ~/myData/AIWorkspace/agent-skills/skills/ask-claude ~/.agents/skills/ask-claude
ln -s ~/myData/AIWorkspace/agent-skills/plugins/bstack ~/.agents/skills/bstack
```

For one Claude Code session against the working copy, run `claude --plugin-dir ~/myData/AIWorkspace/agent-skills/plugins/bstack`. To install from the checkout rather than GitHub, pass `~/myData/AIWorkspace/agent-skills` to `marketplace add`.

## Layout

```text
.claude-plugin/marketplace.json    Claude Code's plugin list, also read by npx skills
.claude-plugin/plugin.json         Standalone skill group for npx skills
.agents/plugins/marketplace.json   Codex's plugin list
skills/<skill>/SKILL.md            Standalone skills
plugins/<name>/
  .claude-plugin/plugin.json
  .codex-plugin/plugin.json
  skills/<skill>/SKILL.md
tests/                             python3 -m unittest discover -s tests
```

## Checks

```bash
python3 -m unittest discover -s tests
claude plugin validate plugins/bstack
```

The structure test checks both marketplace files, both manifests, every `SKILL.md`'s frontmatter, relative links, and that no left-out pstack skill comes back.
