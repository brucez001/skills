# agent-skills

Bruce's standalone skills and plugins for Codex and Claude Code.

| Name | Type | Use |
| --- | --- | --- |
| [ask-claude](skills/ask-claude/SKILL.md) | Standalone skill | Check the local Claude Code connection and delegate work in a terminal or headless session |
| [bstack](plugins/bstack/README.md) | Plugin | Engineering workflow with playbooks, principle skills, review skills and project memory, inspired by [pstack](https://github.com/cursor/plugins/tree/main/pstack) |

## Install a skill

```bash
npx skills@latest add brucez001/agent-skills
```

The picker lists the standalone skills. Plugins are not listed; install them below. Add `-g` to install for every project.

```bash
# List the skills
npx skills@latest add brucez001/agent-skills --list
# Install one skill without the picker
npx skills@latest add brucez001/agent-skills --skill ask-claude -g
```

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

After a version bump, run `codex plugin marketplace upgrade` and then `codex plugin add bstack@agent-plugins` again. For the Jarvis profile, prefix the commands with `CODEX_HOME=~/.config/jarvis/codex`.

## Skills I come back to

| Collection | What it is |
| --- | --- |
| [pstack](https://github.com/cursor/plugins/tree/main/pstack) | Lauren Tan's engineering workflow for Cursor and Claude Code, and the base bstack adapts |
| [emilkowalski/skills](https://github.com/emilkowalski/skills) | Emil Kowalski's skills for UI design, animation and interaction |
