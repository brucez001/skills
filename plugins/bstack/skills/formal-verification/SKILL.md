---
name: formal-verification
description: "Formally verify the code where a bug costs the most and tests reach the least, and keep that verification true to the code. Creates a project-local verify skill when no check covers the target, or brings existing checks back in line after the code changes. Use for $bstack:formal-verification, \"model-check this race\", \"prove this invariant\", \"is the model still true to the code\", or when concurrency, retries, state machines, parsers or unsafe code need more than tests."
disable-model-invocation: true
metadata:
  internal: "true"
---

# Formal verification

Tool names here are Codex's. In Claude Code, read `../../docs/harness/claude-code.md` first.

A test checks the cases someone thought to write. Formal verification checks every case in a stated scope. This skill has two paths. Pick one from the repo, not by asking.

## Find the checks

Look in `.agents/skills/` and `.claude/skills/` for project skills that run a model checker, a prover or another verifier against named code. A symlink and its target are one skill. Also read the Verification map of `.agents/bstack/project.md` for rows with proof kind `formal`. From a worktree, that file is in the main checkout, the parent of `git rev-parse --path-format=absolute --git-common-dir`.

## Pick the path

- The user named a target or a bug that no check covers. Create, per [references/create.md](references/create.md).
- No checks exist and the user named no target. Create, and choose the target from the code.
- Checks exist and the user named no new target, or asked whether a check is still true. Maintain each check, or the one named, per [references/maintain.md](references/maintain.md).
- The user said which path. Take it. When they asked for both, maintain first.

An unattended run, such as a scheduled job, only maintains. With no checks, it reports that and stops.

Read the chosen file in full and follow it.
