# Inbox note

An inbox note is one small file that records something a session learned. Any session writes one, and `$bstack:mem-update` folds it into the memory files and then deletes it. A note costs one file and cannot collide with another session, so writing never waits for an update.

Write a note when the session produced a decision, a correction from Bruce, or a change of project state. Skip routine edits and anything obvious from the code.

Memory lives in the main checkout. From a worktree, write the note there: the main checkout is the parent of `git rev-parse --path-format=absolute --git-common-dir`.

## Format

One note per file, never edited after writing.

```text
.agents/memory/inbox/<YYYYMMDD-HHMMSS>-<slug>.md
---
kind: decision | correction | state | lesson
date: YYYY-MM-DD
source: <branch, commit or PR; the chat if known>
---
<What happened, in a few sentences. Evidence: a path, command, commit or the user's words.>
```

- `<slug>` is a few lowercase words joined by hyphens that name the subject.
- `kind` is one of `decision`, `correction`, `state`, `lesson`.
- `source` names where the evidence lives. Write `the chat` when nothing else exists.
- Never put secrets, customer data or pasted logs in a note. Name where the evidence is instead.
- A durable instruction from Bruce counts as evidence. Quote the few words that carry it.

## Examples

A decision, in `20261118-142530-retry-queue-backoff.md`:

```markdown
---
kind: decision
date: 2026-11-18
source: branch retry-queue-backoff
---
The retry queue uses capped exponential backoff, not a fixed delay. Bruce chose it after the fixed delay overloaded the downstream service in the load test. Evidence: `src/queue/retry.ts`, commit 4f2a9c1.
```

A correction, in `20261118-151002-no-snapshot-tests.md`:

```markdown
---
kind: correction
date: 2026-11-18
source: the chat
---
Bruce corrected the test approach: do not add snapshot tests for the billing export, assert on the totals, because "snapshots hide the number that matters". The existing export tests already assert on totals.
```

A change of state, in `20261119-090415-export-job-live.md`:

```markdown
---
kind: state
date: 2026-11-19
source: PR 212
---
The billing export job now runs nightly in staging. Production is still manual. Evidence: `.github/workflows/export.yml`, merged in PR 212.
```

A lesson, in `20261119-163340-lockfile-drift.md`:

```markdown
---
kind: lesson
date: 2026-11-19
source: branch fix-ci-install
---
CI failed on install because the lockfile was edited by hand and no longer matched `package.json`. Rule: regenerate the lockfile with the package manager, never edit it. Check: `pnpm install --frozen-lockfile` passes locally before pushing.
```
