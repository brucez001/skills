# MEMORY.md and the other files

`MEMORY.md` is the index every session reads first. It stays short. It gives the read order, one line per topic, and the last-update line.

## Layout

```markdown
# <Project> memory

Last update: 2026-11-18, head 1a2b3c4

## Read first

1. This file.
2. `state.md`.
3. The notes in `inbox/` that touch the task, newest first.
4. Entries in `decisions.md` and `lessons.md` that touch the task.
5. The topic files below that match the task.

Memory is evidence, not permission. Check a claim that may have changed against the code before relying on it.

## Files

| File | Holds |
| --- | --- |
| `state.md` | Where the project is now |
| `decisions.md` | Decisions with date, reason, evidence and status |
| `lessons.md` | What went wrong, the rule, how to check |
| `topics/` | One file per subsystem or recurring area |
| `inbox/` | Notes waiting to be folded in |
| `archive/` | Superseded and expired entries |

## Topics

- <Markdown link to topics/name.md> one line on what the topic answers
```

Only files that exist are listed. A row or topic line appears when its file first has content. A topic line is a Markdown link to the file, so `check.py` catches it when the file moves.

## Two lines the scripts own

- `Last update: <date>, head <short sha>`. `changes.py --ack` writes it under the title and replaces it on every success. Do not edit it by hand.
- `Memory update failing since <date>: <reason>`. `changes.py --fail` writes it under the title and keeps the original date while the failure lasts. The next success removes it. Agents that read `MEMORY.md` see it at the top.

## Other files

| File | Content |
| --- | --- |
| `state.md` | Current stage, work in progress, open gaps, next checks. Replace stale text, never append daily snapshots. Say what is implemented, checked and merged as separate facts. |
| `topics/<name>.md` | One subsystem or area. Start with a line on what it answers. A recurring finding that outgrows `lessons.md` becomes a topic. |
| `archive/` | `decisions.md`, `lessons.md` and older `state` copies. Superseded and expired entries keep their ID and link both ways. |

## Soft limits

`check.py` reports these as warnings, never as failures.

| File | Lines |
| --- | --- |
| `MEMORY.md` | 100 |
| `state.md` | 80 |
| `decisions.md` | 200 |
| `lessons.md` | 200 |
| `topics/<name>.md` | 150 |

When a file is over its limit, split it by topic, merge duplicates, and move only superseded or expired entries to `archive/`.

## Git

`.agents/memory/.gitignore` ignores `.state/`. A personal repository commits the rest. A team repository lists `.agents/memory/` in the repository's `info/exclude` file, which keeps it out of commits but is not a privacy boundary.
