---
name: comment-review
description: "Review changed code comments against a default of none: a fresh reviewer judges each comment, then accepted findings are fixed and claimed constraints get an offer to encode them. Use for $bstack:comment-review, 'review the comments', 'cut the comments', 'remove unnecessary comments', or when a change adds comments."
disable-model-invocation: true
metadata:
  internal: "true"
---

# Comment review

Tool names here are Codex's. In Claude Code, read `../../docs/harness/claude-code.md` first.

Spawn the comment reviewer. Act on accepted findings.

Edit only when the change is yours to edit in this task: you wrote it, or the user asked for cleanup. Inside a review of someone else's change, or any read-only task, run steps 1, 2 and 6, report the accepted findings as recommendations, and change nothing.

Defer to the comment reviewer's fresh perspective.

Well-written code explains itself through its structure, names and types. By default a change adds no comments. Every comment it adds or touches must give a reason someone can check. Comment only what still constrains the code: external API quirks, platform differences, invariants a reader would break. Where the approach is complex, explain approach and intent. Where simple code sits in a complex structure, state intent only. Never narrate the change that produced the code. If you contrast an alternative, it must be something a reader could pick today. For "don't reintroduce X", use a lint rule or failing test, since comments don't enforce. Default to none.

## Scope

Use the caller's files or diff. Otherwise use the current diff against the base branch, default `main`, including the working tree. Pin the base and head, and a fingerprint of the working-tree diff such as `git diff | shasum`. Comments outside the scope are out of scope, even when they look stale. Where the project's own comment rules are stricter, they win.

## Steps

1. Spawn the reviewer with `spawn_agent`, `fork_turns: "none"`, and `model` set to the primary review model from the AGENTS.md model routing. Its kickoff is `Read <absolute path of this skill's folder>/comment-reviewer.md and act as it.`, then the scope and any project comment rules. Pick its reasoning level for the job, per the Subagents section of the **mode** skill (see [mode](../mode/SKILL.md)). Do not restate its rules. If `spawn_agent` is unavailable, do the review yourself in a separate pass against [the reviewer's brief](comment-reviewer.md), say it was not independent, and report independent review as owed.
2. Inspect its report. It is read-only, so check that it did not edit. Reject scope escapes, keeps without a reason that meets the bar, misstated `MUST KILL` reasons, and flags that treat intentional code as guilty. Reshape flags on our-code surprises stay actionable. Do not keep those comments. A keep survives only with proof it is about something we cannot change. Audit missed scoped lint and TypeScript suppressions. Correctness or safety suppressions stay actionable `MUST KILL`s. Before accepting thin `IMPORTANT` or `do not remove` kills or keeps, trace their symbol or read its history with `git log -S` and `git blame`. If a keep is refuted or still ambiguous, mark the comment for removal and list the unconfirmed constraint in the report. Removal happens in step 3. Rerun the reviewer once on a rejected report with the failure named. Reject a second, report it open, and fail the review.
3. Apply the comment edits: delete Remove comments and shorten Rewrite comments, when the task permits edits in these files. Keep them in their own commit or a clearly separated hunk when the project's history conventions allow it, so they read apart from behavior changes. Fix trivial accepted flags directly by deleting a dead path, dropping a parameter, or using the real API. If any fix needs a shape, run the **architect** skill once for the accepted set and the surrounding code. Stop at the sketch. Architect shapes. Step 4 implements.
4. Implement the smallest root-cause fix in scope. Remove every named workaround. If the root cause is out of scope, land the smallest in-scope fix and report the rest open. The **principle-fix-root-causes** and **principle-redesign-from-first-principles** skills guide intent only. Neither authorizes widening the fence nor fixing instances outside it. Never bolt on symptom guards.
5. Constraint comments say `do not remove`, `do not change wording`, or `talk to X before changing`. Leave keeps about things we cannot change. Offer the cheapest in-scope type, runtime check, test, or lint that enforces the constraint. Wait for interactive approval. Unattended runs require the caller's pre-approval. If approved, encode it, check that it fails on the bad case, then delete the comment. Otherwise delete the comment, report the constraint as unenforced, and sketch the out-of-scope work.
6. Report the scope and revisions, the reviewer's model, the removed and rewritten comments each with its evidence, the kept comments each with the reason that meets the bar, reruns, the architect sketch, fixes, encoding offers, encodings, unenforced constraints, unconfirmed constraints, and other open work.
