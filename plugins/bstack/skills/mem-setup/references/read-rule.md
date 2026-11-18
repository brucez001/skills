# Read rule

A memory nobody is told to read is not read. The rule below tells an agent what to read at task start. Where it goes depends on the repository kind (see [the repository kind note](../../setup-bstack/references/repository-kind.md)).

| Repository | Where the rule goes | Text |
| --- | --- | --- |
| Personal | The project's `AGENTS.md`, as a `## Memory` section | Project text |
| Team | Each host profile instruction file Bruce names, and nowhere else. Not the project's `AGENTS.md` or `CLAUDE.md`. | Profile text |

## Project text

```markdown
## Memory

At task start read `.agents/memory/MEMORY.md`, `.agents/memory/state.md` and the notes in `.agents/memory/inbox/` that touch the task. Memory is evidence, not permission. Check a claim that may have changed against the code before relying on it. A durable instruction from the user counts as evidence.

Memory lives in the main checkout. From a worktree, find it in the parent of `git rev-parse --path-format=absolute --git-common-dir`. Write a note to `inbox/` when a session produces a decision, a correction or a change of state, in the format of the bstack mem-update skill. `$bstack:mem-update` folds notes in.
```

## Profile text

A profile covers every repository, so the rule applies only where memory exists.

```markdown
## Memory

When the repository's main checkout has `.agents/memory/MEMORY.md`, read it at task start, then `state.md` and the notes in `inbox/` that touch the task, all from the main checkout. Memory is evidence, not permission. Check a claim that may have changed against the code before relying on it. A durable instruction from the user counts as evidence.

Memory lives in the main checkout, and a team repository keeps it out of commits, so a worktree does not hold a copy. From a worktree, find the main checkout in the parent of `git rev-parse --path-format=absolute --git-common-dir` and read the memory there. Write a note to that checkout's `inbox/` when a session produces a decision, a correction or a change of state, in the format of the bstack mem-update skill. `$bstack:mem-update` folds notes in.
```

## Placing it

- Show the exact text and the exact file before writing. Write only what Bruce confirms.
- Append the section at the end of the file. When a `## Memory` section is already there, show the difference and replace it only on confirmation.
- Claude Code reads `CLAUDE.md`, not `AGENTS.md`. In a personal repository whose `CLAUDE.md` does not point at `AGENTS.md`, offer a line in `CLAUDE.md` that imports it, as a separate item Bruce can decline.
- Never touch a profile Bruce did not name. The Main profile and the Jarvis profile are separate.
