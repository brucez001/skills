---
name: lean-test
description: "Bring a change's tests to the fewest that catch the regressions that matter: cut or simplify low-return tests, make valuable flaky ones deterministic, and add a test only where a real regression could escape. Applies the fixes; read-only mode returns findings without edits. Use for $bstack:lean-test, 'lean the tests', 'clean up the tests', 'are these tests worth keeping', 'do we need tests for this', or when a change adds, edits or deletes tests."
disable-model-invocation: true
metadata:
  internal: "true"
---

# Lean test

Tool names here are Codex's. In Claude Code, read `../../docs/harness/claude-code.md` first.

Keep a test when its distinct regression protection justifies its cost. Prefer no test to a bad one.

Invoking this skill asks for the edits. In read-only mode it runs steps 1 to 3, reports the decisions as recommendations, and makes no edits, commits or approval prompts. Read-only mode applies when the caller asks for findings, such as **review** or a question like "do we need tests for this", or when the change is not yours to edit.

Read the project's `AGENTS.md` and, when it exists, `.agents/bstack/project.md` in the main checkout. From a worktree, the main checkout is the parent of `git rev-parse --path-format=absolute --git-common-dir`. Project testing rules and the project file's Verification map win over this skill.

## Scope

Use the files, diff or suite the caller names. Otherwise use the current change against its base, including uncommitted work. Pin the base and head. The scope is the tests and assertions the change adds, edits or deletes, and each regression the changed behavior could suffer, judged by failure path, not by whether the behavior has any test. Read nearby code and existing tests to judge coverage. Edit tests in scope, plus a focused edit to a neighboring test when that is the cheapest way to close an in-scope gap. Production refactors, new harnesses and rewrites of unrelated suites are proposals, not part of the run.

## Steps

1. **Weigh each test or group.**
   - **Risk:** what regression would it catch, and what user behavior, domain rule or contract would break? Money, security, data integrity, state transitions, async races, important boundaries and real past failures rank highest.
   - **Signal:** imagine two edits. Break the behavior with a wrong value or a skipped or doubled effect, and a test that still passes proves nothing. Change only the internals, and a test that fails is pinned to the implementation. Keep tests that catch the first and survive the second. A test usually lacks signal because of a loose assertion, an expected value computed by the code under test, an assertion on data the test built itself, or a check on calls to our own internals. What a fake at an external boundary receives is behavior.
   - **Marginal value:** does another test catch the same failure at a suitable layer? A unit test and an E2E test can share a scenario and still catch different failures.
   - **Cost:** setup, mocks, fixtures, runtime, flake risk and upkeep. Risk can justify cost. Length proves nothing either way.

   Judge assertions and dependencies, not filenames or coverage numbers. Do not invent business expectations. When the intended behavior is unclear, keep the coverage and report the question.
2. **Hunt flake.** Each of these lets a test fail with no code change. Name the fix with it.
   - A fixed sleep or timeout: wait on the condition the test needs.
   - The real clock, time zone or locale: the runner's fake timers or a fixed clock.
   - Randomness: a fixed seed.
   - Real network or services in a unit test: a fake at the boundary.
   - Shared mutable state or test order: set up and tear down per test.
   - A retry: remove it and fix the cause.

   A flaky test can expose a real race. Find out which before you touch it. A race in product code is a bug to fix or report, and its test stays.
3. **Decide.** Give each test, and each gap, one decision.
   - **Keep:** distinct protection at a fair cost.
   - **Simplify:** keep what it uniquely protects and cut setup, duplication or coupling, rewrite a pinned assertion against behavior, or make it deterministic. Name the protection that must survive.
   - **Remove:** nothing it protects is lost. Name the test that stays and catches the same failure, or name the protection given up and why that is acceptable. Two duplicates cannot each cite the other.
   - **Add:** a material regression can escape. Name the failure it catches and the cheapest layer that catches it. When no lasting test earns its cost, name the cheapest one-off verification instead.
   - **Unclear:** the evidence is short. Keep the coverage and report the question.

   Never remove or weaken a security, money, concurrency or past-regression check because its setup is awkward. Never delete a failing or flaky test to make the suite pass. "No new test needed" is a valid result, and it is not permission to skip verification. When the tests are already lean, say so.
4. **Apply** the decisions.
   - Use a unit test for logic with a small, real input and output. Do not export internals, extract trivial helpers or reshape production code to make a file testable.
   - Extend an existing focused test before writing a new one. Add an assertion to an existing E2E flow when it shares that flow's setup and purpose. Do not lengthen or couple a flow just to avoid a new one.
   - Skip parameter matrices, speculative edge cases and tests of plain forwarding or library behavior, unless a concrete contract or past regression asks for them.
   - Follow the project's test-layer rules. Where the Verification map sends user-drivable behavior to a browser or device check, do not add a unit test built on stubbed UI.
   - Keep fixtures local and small. Add no helper layer, mock framework, retry, sleep, broad snapshot or shared setup to hold up a low-value assertion.
   - Write a new regression test first and watch it fail on the old behavior when that is cheap.
5. **Verify.** Run the affected tests and the required checks once with the repository's runners. Repeat new and de-flaked unit tests a few times, shuffled and with the seed recorded when the runner supports it. Repeat a slow or E2E test only when you suspect flake, within a small budget and in an environment no one else uses. A failed repeat is evidence to diagnose, not proof of flake. For a simplified or replacement test, break the behavior in a scratch copy and watch it fail, when that is practical. Never break code in the caller's checkout. A smaller suite that passes does not prove the removed coverage was redundant.
6. **Commit** by the project's convention, only when the task commits. The body names each removed test and the protection given up. Otherwise return the draft body in the report.
7. **Report** in proportion to the change: the scope, each decision with `file:line` evidence, the regression each one protects or gives up, flake found and fixed, the runs with their repeat counts and seeds, proposals outside the scope, and checks owed. Keep applied edits apart from proposals.
