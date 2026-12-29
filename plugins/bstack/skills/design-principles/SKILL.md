---
name: design-principles
description: "Use for $bstack:design-principles, defining a project's durable decision rules, or resolving a trade-off against them. Covers product behavior and engineering choices across projects. Visual tokens and component specifications stay in the project's design system."
metadata:
  internal: "true"
---

# Design principles

Read [the record conventions](../project-goals/references/records.md). Work from the main checkout's `.agents/bstack/principles.md` and the sources it points to. For a question, apply the relevant entries in the answer. Create or amend records during setup or when the task includes maintaining them.

## Find the decisions

Read project instructions, the product brief, relevant design docs, accepted decisions and recent corrections. Check the behavior or tests behind a claim. A workaround in code or one user's simulated preference is weak evidence for a permanent rule.

Find places where two reasonable choices conflict. Which consequence matters more to the person using this project? Keep a principle only if it would choose a different action in a concrete case. Link details that already have an owner. Leave settings, task lists and performance targets there.

## Write and challenge

For each principle give the choice, why it matters, when it yields, and one example or counterexample that makes it testable. Cite the source of authority. For example, a recovery tool might preserve the original when faster recovery would discard edits. A deliberate restore after a preview can be allowed.

Try the rule on a past decision and a plausible exception. If both options pass equally well, narrow or remove the proposed rule. Preserve established exceptions. Mark inferred priorities Proposed. Surface conflicting instructions and the smallest unresolved choice.

## Apply

Name the relevant P IDs and the option each rules in or out. Prefer an existing check that enforces the promise. Hand measurable outcomes to [project-goals](../project-goals/SKILL.md). If two options still fit and observation could choose between them, use [empirical-research](../empirical-research/SKILL.md) within the task's scope. A study can inform a value judgment. The owner decides it.
