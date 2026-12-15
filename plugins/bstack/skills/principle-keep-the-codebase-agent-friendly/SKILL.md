---
name: principle-keep-the-codebase-agent-friendly
description: "Apply when a change adds, moves or removes a module, a name, a pattern, a rule, a check or a doc that later work will find, copy or run. Agent-friendly means each kind of change has one obvious way to be made, and a change made the wrong way fails to build or fails a check. Keep the code rigid, take out judgment calls, and enforce a rule in structure or types before a lint, a test or prose."
disable-model-invocation: true
metadata:
  internal: "true"
---

# Keep the Codebase Agent-Friendly

A codebase is agent-friendly when each kind of change has one obvious way to be made, and a change made the wrong way fails to build or fails a check. Any agent or new teammate given the same task puts the change in the same place and builds it the same way. That is what makes agent work predictable.

Assume the next contributor arrives cold, sees only the files it opened, copies the nearest example, and takes the shortest path that passes the checks. A change that looks right from one file must be right for the whole repository.

**Keep it rigid.** Leave a change few shapes it can take.

- **One home.** Each kind of code has one place to live, each piece of state one owner, and each fact one source. Two lists kept in step by hand are two sources.
- **One way.** The nearest example is the instruction the next change follows, mistakes included. Do the job the way the area already does, and add no second way unless something requires both. A better pattern replaces the old one in the same change only when that migration fits the task's scope (**principle-migrate-callers-then-delete-legacy-apis**). Otherwise follow the existing one and say what you would change. Dead paths and half-built alternatives get copied too (**principle-subtract-before-you-add**).
- **One name.** Call each concept what the product and the team already call it, through the code, the file path, the tests and the docs. Write identifiers whole. A key, route, event or class name assembled from pieces never turns up in a search for it. Connect code through imports, types and call sites, not through a naming convention or load order.

**Take out the nuance.** Each judgment call is a place where two agents diverge.

- **No open choices.** Add no option, flag, fallback or special case the task does not require. Do not get past a check with a suppression, a cast or a loosened type. A real exception sits on the offending line with its reason.
- **Hard rules before soft ones.** When the change adds a rule later work must keep, enforce it on the highest rung that holds: a structure or data shape that cannot express the mistake, then a type that rejects it, then a lint or a test that CI runs. Prose is the last rung, for what no check can decide, because nothing fails when an agent skips it (**principle-encode-lessons-in-structure**). A check runs from the project's task runner in one command, with no prompt and the same result every time, and its failure says what is wrong and what to do about it.
- **True text.** A cold reader believes what the repository says. When a change makes an instruction file, a README, a doc or an example false, correct or delete it in the same change. Stale text outside your brief goes in your report.

Rigid means fewer choices, not more machinery. Delete an option before you police it, and add no layer, framework or comment to buy any of this. Loose code the change only passes through is not this change's to fix. Name it in the report.

The test: picture two agents given the same one-line task in this area, each seeing only the files it opened. Where could they differ? A difference in where the code goes, which pattern it follows or what it is called is a choice the change left open. A wrong turn the repository would accept is a rule the change left soft. Run their likely first search yourself, and spawn a subagent with no context only when an important path stays in doubt.
