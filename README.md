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

The picker lists the standalone skills and installs them into the current project. Plugins are not listed; install them below. Add `-g` to install for every project.

```bash
npx skills@latest add brucez001/agent-skills --list              # List the skills
npx skills@latest add brucez001/agent-skills --skill ask-claude  # Install one skill without the picker
```

## Install a plugin

Run these from the project. The marketplace is named `agent-plugins` because Claude Code reserves `agent-skills` for Anthropic.

### Claude Code

```bash
claude plugin marketplace add brucez001/agent-skills --scope project
claude plugin install bstack@agent-plugins --scope project
```

Both write to the project's `.claude/settings.json`; commit it to share the plugin with the team. Use `--scope local` to keep it to yourself, or leave out `--scope` to install for every project. After a version bump, run `claude plugin marketplace update agent-plugins` and then `claude plugin update bstack@agent-plugins`.

### Codex

`codex plugin add` turns a plugin on for every project. To keep bstack to one project, turn it off for your user and on in the project.

```bash
codex plugin marketplace add brucez001/agent-skills
codex plugin add bstack@agent-plugins
```

In `~/.codex/config.toml`, set bstack's `enabled` to `false`. Then add this to the project's `.codex/config.toml`, which Codex reads only in a trusted project:

```toml
[plugins."bstack@agent-plugins"]
enabled = true
```

After a version bump, run `codex plugin marketplace upgrade` and then `codex plugin add bstack@agent-plugins` again. That turns bstack back on in `~/.codex/config.toml`, so set it to `false` again. To keep bstack in every project, leave it on.

## Skills I come back to

| Collection | What it is |
| --- | --- |
| [pstack](https://github.com/cursor/plugins/tree/main/pstack) | Lauren Tan's engineering workflow for Cursor and Claude Code, and the base bstack adapts |
| [emilkowalski/skills](https://github.com/emilkowalski/skills) | Emil Kowalski's skills for UI design, animation and interaction |
