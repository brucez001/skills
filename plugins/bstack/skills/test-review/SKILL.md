---
name: test-review
description: "Review unit and end-to-end tests for meaningful regression protection; identify unnecessary coverage, simplify test complexity without losing valuable checks, and find changed behavior no test covers. Use for $bstack:test-review, 'review the tests', 'are these tests worth keeping', 'do we need tests for this', or when a change adds or edits tests. Returns findings, not edits, unless cleanup is asked for."
disable-model-invocation: true
metadata:
  internal: "true"
---

# Test review

Tool names here are Codex's. In Claude Code, read `../../docs/harness/claude-code.md` first.

Read applicable project `AGENTS.md` instructions and, when it exists, the project file, `.agents/bstack/project.md` in the main checkout. From a worktree, the main checkout is the parent of `git rev-parse --path-format=absolute --git-common-dir`. Project testing rules and the project file's Verification map take precedence over this skill.

Optimize for confidence in important behavior, not test count or coverage percentage. Not every TypeScript file needs a test. A change may need no new tests when existing coverage or another focused verification already addresses its risk.

## Scope and authority

Use the files, diff or suite the user names. Otherwise review the current change against its base, including uncommitted work; identify the revisions and dirty state. Read nearby production code and existing tests to understand coverage, but do not turn a diff review into a repository-wide cleanup.

A review returns findings and recommendations, not edits. When cleanup is explicitly authorized, apply only scoped test changes. Production refactors, new harnesses and unrelated suite rewrites are separate proposals, not implied work.

## Evaluate the protection

For each test or group under review, identify:

- **Risk:** What plausible regression would it catch, and what user behavior, domain rule or contract would break? Prioritize money calculations, security, data integrity, state transitions, async races, important boundaries and real past failures where relevant.
- **Signal:** Does it exercise real behavior and fail when that behavior breaks, or mostly assert mock calls, passed props, private structure or the implementation's own calculation?
- **Marginal value:** Does existing coverage already catch the same failure at a suitable layer? A unit test and an E2E test may protect different failures even when they share a scenario.
- **Cost:** What fixtures, mocks, setup, runtime, flakiness or maintenance burden does it introduce? Complexity can be justified by risk; short tests are not automatically valuable and long tests are not automatically waste.

Inspect assertions and dependencies, not filenames or line coverage alone. Do not invent business expectations. If the intended behavior is unclear, preserve the coverage and report the question.

## Choose the smallest useful coverage

- Use unit tests for meaningful logic with a small, real input/output boundary. Do not extract trivial helpers, export internals or reshape production code merely to make every file testable.
- Extend an existing focused test when that keeps the scenario clear. Avoid broad parameter matrices, speculative edge cases and tests for simple forwarding or language/library behavior unless a concrete contract or regression makes them valuable.
- Use E2E coverage for user-observable flows and integration wiring. Prefer a focused assertion in an existing relevant flow over another full login/seed/navigation journey, unless isolation or a distinct risk warrants its own flow.
- Keep fixtures local and minimal where practical. Avoid new helper layers, mock frameworks, retries, sleeps, broad snapshots or shared mutable setup just to support a low-value assertion. Do not make an existing flow longer or more coupled merely to avoid a new file.
- Follow the project's test-layer rules and the Verification map. Where they send user-drivable behavior to a browser or device check, do not add a unit test built around stubbed UI dependencies; an allowed exception still needs a concrete justification.
- Recommend a missing test only for a specific material gap, naming the failure it would catch and the cheapest suitable existing layer. “No new test needed” is a valid conclusion; it is not permission to skip verification.

## Decide and verify

Classify actionable findings:

- **Keep:** Meaningful, distinct protection at a reasonable cost.
- **Simplify or consolidate:** Preserve the valuable assertions while reducing setup, duplication or coupling. Name what protection must survive.
- **Remove or do not add:** No meaningful behavior is protected, the assertion is implementation-coupled, or equivalent coverage makes it redundant. Cite the code and any covering test; explain the lost protection and why it is acceptable.
- **Add or strengthen:** A material regression can escape existing checks. Propose the smallest behavior-level assertion, not a coverage quota.
- **Unclear:** Evidence is insufficient. Keep existing coverage pending clarification.

Do not delete a failing or flaky test just to make the suite pass. Diagnose whether it exposes a real defect or a harness problem. Never weaken security, financial, concurrency or historical regression checks solely because their setup is awkward; preserve their unique protection or demonstrate an adequate replacement.

When edits are authorized, run the affected tests using repository runners and required checks. For replacements, demonstrate that the important failure is still detected when practical. For a new regression check, write it first and watch it fail on the old behavior when a cheap failing-before check exists. Report unrun checks and residual risk; a passing reduced suite alone does not prove removed coverage was redundant.

## Report

Keep the report proportional to the review. State the scope, highest-value findings with file/line evidence, the regression each recommendation protects or relinquishes, and any verification performed or owed. Distinguish proposals from applied edits. If the suite is already lean, say so rather than manufacturing cleanup or new tests.
