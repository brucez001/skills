# Import formats

Memories that exist before bstack differ in shape. Recognise the shape, then map it to the bstack layout without renumbering any ID. The bstack layout is in [memory-md.md](../../mem-update/references/memory-md.md) and the entry formats are in [entry-formats.md](../../mem-update/references/entry-formats.md).

Read only. Study the folder, never edit anything until the plan is confirmed.

## Shapes

| Shape | How to recognise it | Mapping |
| --- | --- | --- |
| **Flat topics** | `MEMORY.md` is an index of one-line links. The other files are flat topic files, often with front matter such as `name`, `description` and `metadata`. No `decisions.md` or `lessons.md`. | Move every topic file into `topics/`. Rewrite the index links to `topics/<file>`. Keep the index lines as they are and add the read-first section and the last-update line. Keep front matter. Create no other file. |
| **Numbered notebook** | `D001` and `L001` IDs in `decisions.md` and `lessons.md`. A `status.md`. A `README.md` that sets the read path and the rules. `handoffs/` of dated notes. Possibly `archive/`. | Keep `decisions.md`, `lessons.md` and every ID. `status.md` is renamed to `state.md`. `README.md` becomes `MEMORY.md`, keeping its read path and owner table, with the bstack lines added. `handoffs/` is handled as below. Existing `archive/` stays. |
| **Dated notebook** | `MEMORY.md` with its own read path and rules, `state.md`, `decisions.md` with `D-YYYY-MM-DD` IDs and a `Status` of `active`, `superseded by D-...` or `reversed`, `lessons.md` with `L001` IDs, a `journal/` folder by quarter, `handoffs/` with a template. | Keep every file, ID and status word. Add `inbox/` to the read path in `MEMORY.md` and add the last-update line. `journal/` stays where it is and is listed in the `MEMORY.md` files table. `handoffs/` is handled as below. |
| **Own loop** | The memory folder holds its own scripts or automation that write the memory, such as `automation.md`, an `automation/` folder, a `scripts/` folder that gates runs, `reviews/` output, or a populated `.state/` that is not bstack's. A protocol document alone does not make an own loop. | Stop. Do not import it and do not move a file. Say that the project runs its own loop, and that bstack memory needs that loop retired first. Offer nothing further. |
| **Already bstack** | `.agents/memory/MEMORY.md` has a read-first section, and `.state/` holds `checkpoint.json`. | Nothing to set up. Report it and offer `$bstack:mem-update`. |
| **Unknown** | None of the above. | Show Bruce what you found and ask how to map it. |

## A review protocol without a loop

A daily review protocol, such as `daily-review-protocol.md`, is a document. If the folder has no scripts or automation of its own that write it, the shape is flat topics, not an own loop. Cantor is this case.

- Import the protocol file into `topics/` with the other topics. In the plan, list it as a confirmation item: keep it as a topic or archive it.
- A state file the old review wrote, such as `.daily-review-state.json`, stays where it is. Name it in the plan as left alone.
- An external automation, such as a scheduled run, may still point at the old protocol and write into the folder. Retargeting it to `$bstack:mem-update` or pausing it is Bruce's action. Name it in the plan and the report. Never change it.

A memory with its own `scripts/` or `automation/` folder that writes memory is an own loop. StepView is this case. Stop and leave it untouched.

## Status words

Both vocabularies are accepted as they are. `check.py` looks only at statuses that start with `superseded`, and requires them to name an existing ID. Decisions use `Status`. Lessons use `State`. Other words, such as `active`, `accepted`, `verified`, `candidate` and `reversed`, pass untouched. Do not translate one vocabulary into another.

## Handoffs

Handoff notes are not inbox notes. They are free-form and often large. Do not convert them.

1. List them and sort into reconciled and pending, from the state line each note carries.
2. Propose moving reconciled ones to `archive/handoffs/`. Pending ones stay in `handoffs/`.
3. Add a line to the `MEMORY.md` read-first section when pending handoffs remain: read those that touch the task.

`check.py` follows relative links in every memory file, handoffs included. Links that already pointed at missing files before the import show up in the import report. They are not caused by the move, and mem-setup does not repair them unless the move itself broke them.

## Superseded entries

Look for entries that say they are superseded or reversed in prose and carry no status that says so, for example "superseded by D045" in a bullet, or a lesson whose own text says it no longer applies.

- List each as an ID, the file and line, and the words that suggest it.
- Do not change the entry during the import.
- After confirmation, write one inbox note of kind `state` that lists them. The first `$bstack:mem-update` decides each one against the code and moves it to `archive/` with links both ways.

## Size

An imported file may be far over a soft limit. Report the line counts. Do not split or archive anything during the import. A split is a normal update.

## Moves

- Use `git mv` for a tracked file, plain `mv` otherwise. History follows the file.
- After moving a file, fix the relative links inside it and every link to it from other memory files. Count the links changed.
- Keep file contents otherwise byte for byte.
