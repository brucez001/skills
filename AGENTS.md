# skills

This repository holds Bruce's standalone skills under `skills/<name>/` and plugins under `plugins/<name>/`. Each plugin installs in both Codex and Claude Code and keeps its bundled skills in its own `skills/` folder.

- Run `python3 -m unittest discover -s tests` after every change. Add a check to `tests/` rather than a rule to this file when a mistake could recur.
- A plugin's two manifests, `.claude-plugin/plugin.json` and `.codex-plugin/plugin.json`, carry the same name and version. Bump the version when a change should reach installed copies.
- After pushing a version bump, run `scripts/install-local.sh` without being asked. It updates both the Jarvis and the main Codex profile, which Bruce wants kept current.
- A new plugin goes in both `.claude-plugin/marketplace.json` and `.agents/plugins/marketplace.json`.
- Skill text uses Codex tool names. `plugins/bstack/docs/harness/claude-code.md` maps them for Claude Code.
- A skill only invoked by name carries `disable-model-invocation: true` in its frontmatter and an `agents/openai.yaml` with `allow_implicit_invocation: false`. A skill the model should pick on its own carries neither.
- Bruce does not use Cursor. Add nothing Cursor-specific.
- bstack adapts pstack under the MIT License. Keep `plugins/bstack/LICENSE` and `NOTICE`.
