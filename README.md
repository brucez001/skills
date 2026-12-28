# skills

Bruce's standalone skills and plugins for Codex and Claude Code.

| Name | Type | Use |
| --- | --- | --- |
| [ask-claude](skills/ask-claude/SKILL.md) | Standalone skill | Check the local Claude Code connection and delegate work in a terminal or headless session |
| [excalidraw](skills/excalidraw/SKILL.md) | Standalone skill | Draw, read and change Excalidraw boards on a private Draw site as data, with no mouse |
| [bstack](plugins/bstack/README.md) | Plugin | Engineering workflow with playbooks, principle skills, review skills and project memory, inspired by [pstack](https://github.com/cursor/plugins/tree/main/pstack) |

## Install a skill

```bash
npx skills@latest add brucez001/skills
```

The picker lists the standalone skills. Plugins are not listed; install them below. Add `-g` to install for every project.

```bash
npx skills@latest add brucez001/skills --list                 # List the skills
npx skills@latest add brucez001/skills --skill ask-claude -g  # Install one skill without the picker
```

## Install a plugin

### Claude Code

```bash
claude plugin marketplace add brucez001/skills
claude plugin install bstack@agent-plugins
```

After a version bump, run `claude plugin marketplace update agent-plugins` and then `claude plugin update bstack@agent-plugins`.

### Codex

```bash
codex plugin marketplace add brucez001/skills
codex plugin add bstack@agent-plugins
```

After a version bump, run `codex plugin marketplace upgrade` and then `codex plugin add bstack@agent-plugins` again.

## Skills I come back to

| Collection | What it is |
| --- | --- |
| [pstack](https://github.com/cursor/plugins/tree/main/pstack) | Lauren Tan's engineering workflow for Cursor and Claude Code, and the base bstack adapts |
| [emilkowalski/skills](https://github.com/emilkowalski/skills) | Emil Kowalski's skills for UI design, animation and interaction |
| [hallmark](https://github.com/nutlope/hallmark) | Hassan El Mghari's design skill that builds pages from fifty themes and checks them in a browser for tells of AI-generated design |
| [taste-skill](https://github.com/leonxlnx/taste-skill) | Leon Lin's design skill for company websites, with art direction, real photographs and a browser check |
