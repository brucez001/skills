---
name: lean-comment
description: "Cut a change's comments to the few that constrain the code, and move what the rest say into names, structure, checks and the commit message. A fresh reviewer gives each comment a verdict, then this skill applies them; read-only mode returns the verdicts without edits. Use for $bstack:lean-comment, 'lean the comments', 'cut the comments', 'remove unnecessary comments', or before pushing a change that adds comments."
disable-model-invocation: true
metadata:
  internal: "true"
---

# Lean comment

Tool names here are Codex's. In Claude Code, read `../../docs/harness/claude-code.md` first.

A comment is the last place a reason should live. Give what each comment says the first home that can hold it:

1. A name. Rename the variable, function, parameter or type until the comment has nothing left to say.
2. Structure. Extract a named function, add a type, or reshape the code so the surprise goes away.
3. A check. "Don't reintroduce X" and "do not remove" become a lint rule, a type, a runtime check or a failing test.
4. The commit message. Why the code changed, what it replaced, the bug it fixes.
5. A comment, only for what [the keep list](comment-reviewer.md#what-survives) allows, in one or two lines.

Narration needs no home. Delete it.

Invoking this skill asks for the edits. In read-only mode it runs steps 1 and 2, reports the accepted verdicts as recommendations, and makes no edits, commits or approval prompts. Read-only mode applies when the caller asks for findings, such as **review** or a question about the comments, or when the change is not yours to edit.

## Scope

Use the caller's files or diff. Otherwise use the current diff against the base branch, default `main`, including the working tree. Pin the base and head, and record `git status --porcelain` and `git diff | shasum` so you can tell whether the reviewer edited anything. Where the project's own comment rules are stricter, they win. If the scope adds or touches no comment or suppression, say so and stop.

## Steps

1. Spawn the reviewer with `spawn_agent`, `fork_turns: "none"`, `model` set to the primary review model from the AGENTS.md model routing, and `reasoning_effort` per the Subagents section of the **mode** skill (see [mode](../mode/SKILL.md)). Its kickoff is `Read <absolute path of this skill's folder>/comment-reviewer.md and act as it.`, then the scope and any project comment rules. Do not restate its rules. If `spawn_agent` is unavailable, judge the comments yourself in a separate pass against [the reviewer's brief](comment-reviewer.md), and report independent review as owed.
2. Check the report against the scope.
   - The recorded status and fingerprint are unchanged.
   - Every comment and suppression in scope has a keep or a verdict, and every verdict has its payload.
   - Send the report back once, naming the failure, if it misses a comment, leaves the scope, keeps a comment without a keep-list reason, or treats intentional code as a bug. A second bad report fails the skill. Report it open and stop.
   - Before you accept either a keep or a verdict on a comment that says `IMPORTANT`, `do not remove`, or claims a constraint, trace the symbol with `git log -S` and `git blame`. A claim still unconfirmed does not keep the comment. Report what would settle it.
3. Apply every verdict. Overrule one only with evidence the reviewer did not weigh, and report that evidence.
   - **Remove**: delete the comment.
   - **Rewrite**: replace it with the reviewer's one or two lines.
   - **Rename**: rename the symbol, update every caller, then delete the comment. Match the names around it. When callers reach beyond the scope, rename only if the task may edit them.
   - **Reshape**: make trivial fixes directly, such as deleting a dead path, dropping a parameter, or calling the real API. When any fix needs a design, run the **architect** skill once for all of them, then implement the smallest root-cause fix in scope and delete the comment. Remove every workaround the reviewer named. Never add a symptom guard. Remove a suppression only once the fix passes the rule it silenced.
   - **Commit**: delete the comment and keep its line for step 5.
   - **Encode**: offer the cheapest in-scope check the reviewer named. Wait for approval. An unattended run needs the caller's approval in advance. If approved, add the check, confirm it fails on the bad case, then delete the comment. Otherwise delete the comment and report the constraint as unenforced.

   When a rename or reshape is blocked by a published API, an edit the task may not make, or a root cause outside the scope, judge the comment again against the keep list. Keep it only with a keep-list reason, otherwise delete it, and report the blocked code work.
4. Run the checks for the touched paths: types, lint, and the tests the project's verification map names. Renames and reshapes must not change behavior.
5. Commit by the project's convention, only when the task commits. The subject says what changed. The body says why, and carries the Commit lines. They go in the commit that lands the code when that code is uncommitted, or is in a commit this task made and has not pushed, which you reword. Otherwise they go in the cleanup commit, and in the PR description when this task owns the open PR. Never rewrite pushed history. Keep the cleanup of comments that were already committed in its own commit, apart from behavior changes. When the task does not commit, return the draft body in the report.
6. Report the scope and revisions, the reviewer's model, and each comment with its verdicts and where its content went: the new name, the reshape, the check, the commit line or the rewrite. Add the kept comments with their reasons, overrules with evidence, reruns, the architect sketch, blocked code work, unenforced and unconfirmed constraints, the check results, and other open work.
