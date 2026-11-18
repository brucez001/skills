# Entry formats

Formats for `decisions.md` and `lessons.md`. They match the `D` and `L` numbering that existing notebooks already use, so an imported memory keeps its numbers and new entries continue them.

## IDs

- A decision is `D` and a number of at least three digits, such as `D007`. A lesson is `L` and a number, such as `L012`.
- A memory that already uses another style keeps it. `D-2026-01-10` and `D-2026-01-10-retry` are valid too, so a dated memory continues in dated IDs.
- Take the next ID from the highest one in the active file and in `archive/`, in the file's own style. Read both files again just before writing it.
- An ID is never reused and never renumbered, also when its entry moves to `archive/`.
- `check.py` fails on a duplicate ID, on a malformed one, and on a `D` entry in a lessons file or the other way round.

## Decision

```markdown
## D007 Short title that names the choice

- Date: 2026-11-18
- Status: accepted
- Choice: what was decided, in one or two sentences.
- Reason: why, including the alternative that lost.
- Evidence: a path, command, commit, or the user's words.
- Revisit: the condition that would reopen it.
```

Status is one of `proposed`, `accepted`, `superseded by D009`, `reversed`, or a memory's own word such as `active`. A status that starts with `superseded` must name an ID that exists. Partly overtaken is written `superseded by D009 for the retry policy, remainder accepted`, and the entry stays where it is.

## Lesson

```markdown
## L012 Rule written as a short title

- Date: 2026-11-18
- State: verified
- Finding: what went wrong, or what turned out to be true.
- Rule: what to do next time.
- Check: the command or test that shows the rule holds.
- Evidence: a path, command, commit, or the user's words.
- Limits: what this does not show.
```

State is one of `candidate`, `verified`, `superseded by L020`, or a memory's own word. A candidate becomes verified only with concrete evidence. A rule that a lint rule or a failing test can enforce belongs there, and the lesson then points at it.

## Evidence

An entry is recorded when one of these holds.

- Bruce gave a durable instruction. His words are the evidence.
- Code, configuration, a test or a log shows it. Name the path or command.
- It happened more than once. Name each occurrence.

Anything else stays out of the memory files and goes in the update report as not recorded.

## Superseding

1. Add the replacement entry. Its body names what it replaces and links the archived copy, for example `- Supersedes: D003 (archive/decisions.md)`.
2. Move the old entry whole to `archive/decisions.md` or `archive/lessons.md`, keeping its ID. Set its status to `superseded by D009` and add `- Replaced by: D009 (../decisions.md)`.
3. An entry that is partly overtaken stays in the active file with a status that names the part.

An entry that has expired, for example because the code it describes is gone, moves to `archive/` with the status `expired 2026-11-18, <reason>`.

## Size

Soft limits are in [memory-md.md](memory-md.md). Staying under a limit never justifies archiving an entry that still applies. Split a long file by topic and move only superseded or expired entries.
