# agent-plugins

Bruce's plugins and skills for Codex and Claude Code. The repository is one marketplace, named `agent-plugins`, that both hosts can install from.

| Plugin | What it is |
| --- | --- |
| [bstack](plugins/bstack/README.md) | Engineering workflow: one mode skill with playbooks, principle skills, review skills and project memory |

## Layout

```text
.claude-plugin/marketplace.json    Claude Code's plugin list
.agents/plugins/marketplace.json   Codex's plugin list
plugins/<name>/
  .claude-plugin/plugin.json
  .codex-plugin/plugin.json
  skills/<skill>/SKILL.md
tests/                             python3 -m unittest discover -s tests
```

A standalone skill goes into a plugin. Start a new plugin when it does not belong in an existing one, and list it in both marketplace files.

## Install

### Codex, linked (edits apply in the next chat)

Codex reads skills from `.agents/skills/` in a project and from `~/.agents/skills/` for every project. A linked plugin folder gets its `bstack:` prefix from `.claude-plugin/plugin.json`.

```bash
# one project
mkdir -p .agents/skills && ln -s ~/myData/AIWorkspace/agent-plugins/plugins/bstack .agents/skills/bstack
# every project
ln -s ~/myData/AIWorkspace/agent-plugins/plugins/bstack ~/.agents/skills/bstack
```

### Codex, installed (a copy at a version)

```bash
codex plugin marketplace add ~/myData/AIWorkspace/agent-plugins
codex plugin add bstack@agent-plugins
```

An installed plugin is a copy. To pick up changes, bump `version` in both of the plugin's manifests and run `codex plugin add bstack@agent-plugins` again. For the Jarvis profile, prefix the commands with `CODEX_HOME=~/.config/jarvis/codex`. Use one install method per profile, or every skill is listed twice.

### Claude Code

```bash
claude plugin marketplace add ~/myData/AIWorkspace/agent-plugins
claude plugin install bstack@agent-plugins
```

After a version bump, run `claude plugin marketplace update agent-plugins` and then `claude plugin update bstack@agent-plugins`. For one session against the working copy, run `claude --plugin-dir ~/myData/AIWorkspace/agent-plugins/plugins/bstack`.

## Checks

```bash
python3 -m unittest discover -s tests
claude plugin validate plugins/bstack
```

The structure test checks both marketplace files, both manifests, every `SKILL.md`'s frontmatter, relative links, and that no left-out pstack skill comes back.
