---
name: mem-setup
description: Use for $bstack:mem-setup, "set up memory for this project", "import the existing memory", or when a project needs its .agents/memory/ created. Creates MEMORY.md, inbox/ and the folder's .gitignore, or imports an existing memory without renumbering. Shows a plan first and applies only what Bruce confirms.
disable-model-invocation: true
metadata:
  internal: "true"
---

# Set up memory

Tool names here are Codex's. In Claude Code, read `../../docs/harness/claude-code.md` first.

Create a project's memory, or bring an existing one into the bstack layout. Memory lives in `.agents/memory/` of the main checkout. From a worktree, that is the parent of `git rev-parse --path-format=absolute --git-common-dir`.

The layout, entry formats and soft limits are in the references of the **mem-update** skill: [memory-md.md](../mem-update/references/memory-md.md), [entry-formats.md](../mem-update/references/entry-formats.md) and [inbox-note.md](../mem-update/references/inbox-note.md).

## Rules

- Show a plan before you move, rewrite or create anything. Apply only what Bruce confirms.
- Never renumber an ID. Never rewrite an entry's text during an import.
- Never edit another project's files, a profile, or `AGENTS.md` and `CLAUDE.md` beyond the read rule Bruce confirmed.
- Never commit. Say what Bruce should commit.
- Create files only when they first have content. The exceptions are `MEMORY.md`, `inbox/` and the folder's `.gitignore`.

## Steps

### 1. Look

1. Find the main checkout and `.agents/memory/` in it.
2. If the folder exists, read it all and recognise its shape with [references/import-formats.md](references/import-formats.md). Stop when the shape is an own loop or already bstack, as that file says. A protocol document alone is not an own loop.
3. Decide personal or team with [the repository kind note](../setup-bstack/references/repository-kind.md). Check `git ls-files .agents/memory` for tracked files.
4. Read the project's `AGENTS.md` and `CLAUDE.md` for a memory section already there.
5. Run `git rev-parse --path-format=absolute --git-common-dir` from a worktree to confirm the memory location holds from there too.

### 2. Plan

Show one plan, in this order. Keep it short and concrete.

| Item | Say |
| --- | --- |
| Where memory lives | The absolute path in the main checkout. |
| What gets committed | Personal repository: everything except `.state/`. Team repository: nothing, via the repository's `info/exclude` file, and that it is not a privacy boundary. Name files git already tracks. |
| How each host learns the read rule | Personal: the section in the project's `AGENTS.md`, shown in full, plus the optional `CLAUDE.md` line. Team: the profile instruction files Bruce names, the same section in its profile form, and no file in the repository. Ask which profiles when Bruce has not said. See [references/read-rule.md](references/read-rule.md). |
| Files created | `MEMORY.md`, `inbox/`, `.agents/memory/.gitignore` ignoring `.state/`. |
| Files that move | Each from and to, and how many links change. |
| Files flagged as superseded | Each ID or file with the words that suggest it. Nothing changes until a later update. |
| Confirmation items | A review protocol document in a flat-topics memory: keep it as a topic or archive it. An automation that still writes to the folder: say it is Bruce's to retarget or pause, and that this skill does not touch it. |
| Handoffs | Counts of reconciled and pending, and what happens to each. |
| Left alone | Everything else, including files over a size limit, with their line counts. |

For a fresh project the plan is short. It names the three files, the read rule and the commit status.

End by asking Bruce to confirm. He can apply all, apply with named changes, or stop. Apply only what he confirms. If he declines an item, leave it.

### 3. Apply

1. Create `.agents/memory/` when it does not exist.
2. Write `.agents/memory/.gitignore` with the single line `.state/`.
3. Create `inbox/` with an empty `.gitkeep`.
4. Write `MEMORY.md` from the layout in [memory-md.md](../mem-update/references/memory-md.md), or adapt the existing index by the shape's mapping. List only files that exist.
5. Move files by the mapping, using `git mv` for tracked files. Fix the links the move broke and count them.
6. Put the read rule where Bruce confirmed.
7. For a team repository, append `.agents/memory/` to the file `git rev-parse --path-format=absolute --git-path info/exclude` prints, unless it is there. Never write `.git/info/exclude` as a literal path, since `.git` is a file in a linked worktree.
8. When superseded entries were flagged and Bruce confirmed, write one inbox note listing them, following [inbox-note.md](../mem-update/references/inbox-note.md) with kind `state`.
9. Run the `changes.py --init` script of **mem-update** to record the starting point. Then run `changes.py` and `check.py --run <run_id>` without `--apply` and read the output as an import report. Errors the old memory already had, such as broken links, come back as pre-existing warnings and do not fail later updates. Do not fix them. Secret findings are errors and must be removed. End with `changes.py --discard --run <run_id>`, since the next update starts its own run.

### 4. Report

- What was created, moved and written, with counts.
- The read rule location and the commit status, with what Bruce should commit.
- The import report from `check.py`, grouped by check, such as size warnings, broken links and anything else. Say plainly which were there before. The pre-existing label marks them.
- Flagged entries and the note that holds them.
- What comes next. Any session can write inbox notes, and `$bstack:mem-update` folds them in.
