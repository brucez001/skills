---
name: journey-verification
description: "Give a project a scripted way to drive the real app the way a user does and keep the evidence, and keep that honest as the app changes. Creates a project-local verify skill with a feature map when none drives the surface, or rechecks an existing one from source and live. Any language, framework or platform. Use for $bstack:journey-verification, \"make a control skill for this repo\", \"audit the verify skill\", or when a project has no scripted way to prove UI, CLI or service behavior."
disable-model-invocation: true
metadata:
  internal: "true"
---

# Journey verification

Tool names here are Codex's. In Claude Code, read `../../docs/harness/claude-code.md` first.

A journey check drives the running app along a real user path and keeps what it saw. This skill has two paths. Pick one from the repo, not by asking.

## Find the verify skills

Look in `.agents/skills/` and `.claude/skills/` for project skills whose body has launch and drive sections and a feature map, usually named `verify-*`. A symlink and its target are one skill. Note the surface each one drives, such as the storefront, the admin app or a CLI.

## Pick the path

- No verify skill drives the surface the user named, or none exist. Create, per [references/create.md](references/create.md).
- A verify skill drives the named surface, or the user named none and some exist. Maintain it, per [references/maintain.md](references/maintain.md). With several and none named, ask which.
- The user said which path. Take it.

An unattended run, such as a scheduled job, only maintains. With no verify skill, it reports that and stops.

Read the chosen file in full and follow it.
