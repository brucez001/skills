---
name: mem-update
description: Use when asked to remember something, to save a decision or correction to memory, or to "update memory" or "update the project memory", and for $bstack:mem-update. Folds inbox notes, repository changes and this session's decisions and corrections into the project's .agents/memory/ in four guarded steps. Use $bstack:mem-setup first when the project has no memory.
metadata:
  internal: "true"
---

# Update memory

Tool names here are Codex's. In Claude Code, read `../../docs/harness/claude-code.md` first.

Fold what is new into the project's memory files, then prove nothing was lost or leaked. Memory lives in `.agents/memory/` of the main checkout, also when you run from a worktree. The scripts find it.

Two scripts in this skill's `scripts/` folder do the checking. Run them with `python3` by absolute path, from anywhere inside the repository. Python 3 standard library only.

Read these when you reach the step that uses them.

- [references/inbox-note.md](references/inbox-note.md) is the inbox note spec.
- [references/entry-formats.md](references/entry-formats.md) holds the `decisions.md` and `lessons.md` entry formats, IDs and superseding.
- [references/memory-md.md](references/memory-md.md) holds the `MEMORY.md` layout, the other files and the size limits.

If `.agents/memory/` does not exist, say so and offer `$bstack:mem-setup`. Stop there.

## Rules

- Use no subagents. Do the folding yourself.
- Never read chat transcripts or session files from disk. Your sources are the inbox notes, the repository changes the script lists, and this conversation when Bruce called you during work.
- Never write secrets or customer data. Name where the evidence lives instead.
- Never edit `AGENTS.md`, `CLAUDE.md`, skills or code. A change you think an instruction file needs goes in your report as a suggestion.
- Memory is evidence, not permission. A durable instruction from Bruce counts as evidence. Anything else needs code, configuration, a test or a log, or a repeat occurrence. Check a claim that may have changed against the code before you record it. What fails these tests stays out and goes in the report as not recorded.

## 1. Collect

Run `changes.py`. It starts a run of its own and prints JSON with a `run_id`. It records a hash of every memory file and the inbox notes it saw, under that run. Pass the `run_id` to every later script call. Another session that collects at the same time gets its own run and cannot disturb yours.

| Exit code | Meaning |
| --- | --- |
| 0 | Work to do. Inbox notes, commits, or changes to dependency, configuration or CI files. |
| 10 | Nothing new. |
| 1 | Error. Read the message and report it. |

On exit 10, stop with "nothing new since `<head>`" unless this session has context to record, and run `changes.py --discard --run <run_id>` when you stop. Session context means Bruce asked you to remember something, or the conversation holds a decision, a correction or a change of state that is not in memory yet. With session context, continue.

The JSON lists each note with its kind, date and source, the commits since the checkpoint, and the changed files grouped as `dependency`, `config` and `ci`. It also prints `stage_dir`, the folder for this run's staged files. A note listed with `problems` is malformed. Report it. It stays in the inbox. If `fresh_checkpoint` is true there was no earlier run, and commits before now are not listed.

## 2. Fold

Read each note in full. Read the live memory files you will change. Then write the new version of every file you change into `stage_dir`, using the same relative path it has in `.agents/memory/`. A staged file is the whole file, not a patch. Write nothing else to memory yet. The live files stay as they were until step 3 passes.

- A `decision` note becomes an entry in `decisions.md`. A `lesson` note becomes one in `lessons.md`. A `state` note changes `state.md`. A `correction` becomes whichever of these it affects, and reverses the entry it corrects.
- Changed dependency, configuration or CI files and commits matter only when they change something memory says or should say. Read the diff before you write about it.
- Replace stale text in `state.md`. Do not append snapshots. Keep what is implemented, checked and merged as separate facts.
- A subsystem or recurring area that needs more than a few lines gets a file in `topics/`, with a line in `MEMORY.md`. A file is created only when it first has content.
- Superseded entries move to `archive/` with a link both ways, as [references/entry-formats.md](references/entry-formats.md) describes. Expired entries move there too.
- Follow the entry formats. Check the existing IDs again just before you pick the next one.
- Keep each file near its soft limit. When one is over, split it by topic and merge duplicates. Never archive an entry that still applies to make room.
- Merge a note into an existing entry when it repeats it. Keep every ID.
- Cite the evidence a note names, such as a path, command, commit or PR. Never link to the note file, since ack deletes it. `check.py` fails a link into `inbox/`.

Do not touch `inbox/`, `.state/` outside the stage, or the `Last update` line. The scripts own them.

## 3. Check

Run `check.py --run <run_id> --apply`. It takes the memory lock, then compares the live memory files with the hashes that run recorded. Then it checks the result as it would stand, counting only the notes the run recorded. Only when everything passes does it copy the staged files into place. If a write fails it puts back every file it had already written and reports a `promote` error.

| Exit code | Meaning | What you do |
| --- | --- | --- |
| 0 | Passed. Staged files are in place. | Go to step 4. Read the warnings. |
| 1, `error_kind` `staged` | Problems in the staged files. Nothing was written. | Fix each error in the staged files and run it again. After three attempts, treat it as a failure. |
| 1, `error_kind` `runtime` | A write or the run marker failed. Every file was put back. Nothing changed. | The staged files are not at fault. Do not edit them. Report the message. Retry once. If it fails again, treat it as a failure. |
| 1, `error_kind` `lock` | Another step holds the memory lock. The JSON names `holder` and `path`. | See below. Do not edit the staged files. |
| 2 | A memory file changed since step 1. Bruce or another session edited it. Nothing was written. | Treat it as a failure. Name the files in the reason. Do not retry. The next run starts clean. |

A held lock is another session's apply, ack or fail, usually seconds long. Say who holds it, from `holder`. Wait and retry once. If it is still held, stop and ask Bruce. Remove the lock file only when Bruce confirms no other session is running. `--fail` takes the lock too, so do not call it while the lock is held. Report the held lock and leave the run folder in place. Never delete `.state/lock` on your own.

The checks are soft size limits (warnings only), duplicate or malformed IDs, broken relative links, superseded entries whose replacement is missing, a staged file whose destination cannot be written, and secret patterns such as keys, tokens, private keys and passwords in URLs. A secret error names the file and line, never the value. Remove the value and keep a pointer to where it is stored.

Only errors the update adds fail the run. An error the live memory already had, such as a broken link from an import, comes back as a warning labelled pre-existing. Do not fix it unless the update touches that text. Secret findings always fail. A link to a note this run will delete also always fails, old or new, by relative or absolute path. Rewrite it to the evidence the note names in the same run. Warnings never fail the run. Put size warnings and pre-existing warnings in the report, with a suggested split for any file over its limit.

## 4. Acknowledge

Run `changes.py --ack --run <run_id>`. It refuses unless step 3 passed with `--apply` for that run. It moves the checkpoint to the head the run recorded, never back past a run that finished first, deletes only the inbox notes the run recorded that parsed cleanly and are unchanged, writes the `Last update` line in `MEMORY.md` from the checkpoint's head and removes the run. A malformed note stays and is reported as `malformed_notes`. A note written during the run stays for the next one. It also removes a failure line from an earlier run.

## When a run fails

Run `changes.py --fail "<reason>" --run <run_id>`. It takes the memory lock, removes the run and writes `Memory update failing since <date>: <reason>` into `MEMORY.md` and keeps the original date when the line is already there. The next task that reads memory sees it. The next successful `--ack` clears it. The inbox notes stay, so nothing is lost. Leave out `--run` only when no run was started.

## Report

End with a short report.

- What changed, by file, and which notes were folded.
- Entries moved to `archive/`.
- Warnings, with a suggested split for any file over its limit.
- Notes or claims not recorded, each with the reason.
- Suggested changes to `AGENTS.md`, skills or code, for Bruce to decide. You made none.
- Each lesson that has no check and now rests on two separate incidents. Suggest `$bstack:correct` to enforce it.
- On a failure, the reason and the failing line you wrote.

## Scheduling

Scheduling is not this skill's concern. A scheduler needs one line.

```text
In <repo>, use $bstack:mem-update.
```

The scheduled run behaves the same as one Bruce starts. With no session context and nothing new, it stops at step 1 and writes nothing.
