---
name: correct
description: "Find the mistakes agents keep repeating in this repository and make each one impossible. Try architecture first, then types, then a lint whose error names the fix, then a test, and write docs last. Prove each fix on a real past mistake. Use for $bstack:correct, 'stop agents repeating this mistake', or 'make this repo agent-friendly'."
disable-model-invocation: true
metadata:
  internal: "true"
---

# Correct

Tool names here are Codex's. In Claude Code, read `../../docs/harness/claude-code.md` first.

The user keeps correcting agents in this repository for the same mistakes. Change the repository so the next agent cannot make them. This is the **principle-keep-the-codebase-agent-friendly** skill applied to code that already exists.

Assume every contributor is an agent that sees only the files it opened, copies the nearest example, and takes the shortest path that passes the checks. Design the repository so a change that looks right from one file is right for the whole repository.

Read the project's `AGENTS.md` first and, when it exists, `.agents/bstack/project.md` in the main checkout. From a worktree, the main checkout is the parent of `git rev-parse --path-format=absolute --git-common-dir`. Its Delivery section binds this run. Then work in a git worktree off the base branch (default `main`, or the target branch Delivery names) unless the user names a branch, so these commits stay apart from unrelated work.

## 1. Find the mistake classes

Read recent commits, reverts and follow-up fixes, review comments on recent PRs, the agent instruction files, comments that explain workarounds, and suppressions. When the main checkout has `.agents/memory/`, read `lessons.md` and the `correction` and `lesson` notes in `inbox/` too. Skip a source the repository does not have.

Group the mistakes into classes. A class counts once it has happened twice, and an instance still in the code counts. A mistake the user named when invoking the skill counts on the user's word. Find its past instances anyway, because step 3 proves the fix on one.

## 2. Fix each class at the highest level that works

1. **Eliminate it with architecture.** Give each piece of state one owner and each task one supported way. Hide internals so the wrong import fails. Replace hand-synced lists with one source of truth. Delete old ways and dead code an agent would copy.
2. **Enforce it with types so the bad state cannot be written.** If bad code still compiles, add a lint or CI check whose error names the file, type, or function to use instead. If existing instances are too many to fix in the same commit, fail only when a change adds more.
3. **Test the behavior.** Fix a test of this class that still passes when the behavior it checks breaks, or that fails when only the internals change. Delete one only by the **lean-test** skill's rules.
4. **Write docs or agent rules last, only for judgment calls.** Nothing fails when an agent skips them.

## 3. Fix and prove

Fix the classes the user named. With none named, fix the three most frequent and list the rest in the reply. Each class is one commit. Invoking this skill approves the checks those fixes add.

An architecture fix changes structure and not behavior, so pin the behavior first with a test that passes before the move and after it, as the [Refactoring playbook](../mode/playbooks/refactoring.md) does, and run the **architect** skill when the fix draws a new boundary. When a fix is too large to land as one commit with the checks green, block new instances at the next level now and put the larger fix in the reply as a proposal.

Prove each fix on a real past mistake. On the fixed tree, in a scratch worktree, make the same omission or write the same wrong line that a past commit or review comment shows. The build or the new check must reject it for that reason, or there must be no place left to make it. A fix you cannot prove this way has its proof owed. A class left to docs is unenforced. Say both in the reply.

Add each check to a command the project already runs, the one CI runs where there is CI, and run it. A check that needs its own command also gets a row in the Verification map of the project file, when the project has one. When a check needs an exception, it goes on the offending line with a reason, an expiry date, and a human's approval. Without that approval, leave the exception out and report it.

Stop with the commits on the branch. Open a PR only when the user asks or the Delivery section makes one the default, by the [Opening a PR playbook](../mode/playbooks/opening-a-pr.md).

## 4. Keep the rule table

Keep a table in `AGENTS.md` that pairs each rule with what enforces it. Use the table the file already has, or add one under `## Rules and what enforces them` with the columns `Rule` and `Enforced by`. A rule that a lint or a test enforces gets a row that names the check. A rule left to docs gets a row with `nothing` as its enforcer. A mistake that architecture or types made impossible gets no row. Remove the prose rule a fix replaces, and leave the file's other rules as they are. When the project has no `AGENTS.md`, put the table in the reply.

When the user corrects you during the run, fix the mistake and add the rule. If the rule was already there and nothing enforces it, that is a repeat, so fix it at the highest level in the same change. Drop a row once its mistake cannot happen.

When the main checkout has `.agents/memory/`, write one inbox note that names each class, what now enforces it, and any lesson it covers, in [the inbox note format](../mem-update/references/inbox-note.md). `$bstack:mem-update` folds it in.

**Reply:** the branch, then each class with its evidence, the level you picked, and why a higher level did not work. Then proofs owed, classes left unenforced, and classes left for later.
