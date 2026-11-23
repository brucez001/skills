# Create a formal verification skill

A test checks the cases someone thought to write. Formal verification checks every case in a stated scope. That can be every order of steps in a model, every input up to a bound, or every input. This path finds the part of the repo where that matters most, verifies one property of it, and leaves a project-local skill that lets the next agent check a change against that property. Write that skill for an agent who reads it cold, mid-change, and has never seen your work. The user must be able to trust the result and act on it without learning the verification language.

## Choose the target from the code

Answer from the codebase, and ask the user only what you cannot observe. If the user named an area or a bug, start there.

A good target is a promise the code makes, where a break harms users and tests rarely reach the case that breaks it. Choose the strongest such target in the repo, not the one that is easiest to verify.

## Let the question choose the tool

Pick the tool that answers the question at the lowest cost. It can be a model checker, a proof assistant, an SMT-backed verifier, or another tool. Whether events can happen in a bad order usually suits a model checker over a small model of the design, and TLA+ is the default for that in any language. Whether the code itself behaves for every input, as with memory safety, overflow, or a data-structure invariant, usually suits a verifier that runs on the code. Running the real code on every case of a bounded domain also counts, when the bounds are stated. If a verifier cannot decide the code after a short trial, switch tools rather than tune it. If no verifier runs on this language, say so, and test the real code with generated inputs, not a hand model of the function. A property that must hold at every size, where a bound is not enough, can need a proof. Prefer a tool that the repo's developers can install and run, and tell the user why you chose it.

## What makes it good

- **True to the code.** Every part of the model or proof points to code that a reviewer can open. What the verification treats as one indivisible step is one indivisible step in the code. Names come from this repo.
- **Able to fail.** A check that you have never seen fail proves nothing. Show each property failing on a broken variant of the code it guards, such as a removed check or a reordered step.
- **Findings stay findings.** When the current code breaks the property, report it with the counterexample in the code's terms. Do not weaken the property or the model until it passes, and do not change product code unless the user asks.
- **Honest about scope.** Say what is verified, under which bounds and assumptions, and what is left out. A pass covers the model or the bound, not the whole system.
- **Readable without the tool.** State the property and the harm in one plain sentence each. Tell a counterexample as a short sequence of steps in the code's words. Name each action in a model, and each line of a check's report, after the code it stands for. In TLA+, write `Next` as a disjunction of those actions, so the checker's trace already reads as code steps.
- **Cheap to rerun.** One command that runs from a fresh checkout, a reproducible tool version, and a run short enough that the next agent will use it on every relevant change.
- **Kept in step with the code.** Record which files and functions each check covers, and the commit at which you last confirmed that the verification describes them. Give the one git command that diffs the covered files against that commit, so the next agent can see when the verification needs another look.

## Generate the verify skill

Write it to `.agents/skills/verify-<area>/SKILL.md`, with frontmatter that names the area and says when to use it. Without frontmatter the skill never registers. Add a relative symlink at `.claude/skills/verify-<area>` to the new folder, so Claude Code finds it too. Leave it invocable by the model, with no `disable-model-invocation` and no `agents/openai.yaml` policy, so an agent editing the covered code picks it up unasked. Keep a model in the skill folder. A harness that must build with the code goes where the project keeps its tests. A check that fails on an open finding stays out of the project's default test run until the finding is fixed, so it does not hide new failures there.

From the skill alone, the next agent must be able to tell whether a change touches the verified code, run the check, tell a real bug from a modeling error, and update the verification when a change is intended. When the check fails on the current code, record each open finding in the skill, with its counterexample and what the check prints for it, so the next agent can tell a known finding from a new break. Put the coverage record and the sync commit in the skill, and tell the next agent to move the sync commit forward only after it confirms that the verification describes the code at the new commit. Use this repo's real commands, paths, and nouns, and leave no placeholders.

If `.agents/bstack/project.md` exists, add one row per check to its Verification map. The command is the check's one command, and Required when names the covered files. The proof kind is `formal` only when the tool covers every case in the stated scope. A generated-input test samples cases, so its row is `pure`.

## Prove it before you hand off

Follow the generated skill once, as the next agent would, on a scratch change that breaks the property in the real code. The check must catch the break. A model that stands apart from the code catches it only when the skill leads the next agent to update the model to the changed code, so follow that step too, and confirm the counterexample shows the scratch break, not an existing finding. Run the project's tests on the scratch break too, and record whether they catch it. A break the tests miss and the check catches shows the check earns its place. Then drop the scratch change and any model edits it caused, and confirm that the check is back where it started, passing or failing only on the findings you will report. A verify skill that was never run is a draft. If the skill misses the break or a step does not run, fix the skill or the verification, not the scratch change.

## Hand off

Tell the user what you verified, which tool you used and why, the bounds, what the check found in plain words, how to run it, and what it does not cover. Suggest a second target only if you found a close one. Tell the user that running `$bstack:formal-verification` again brings the verification back in line after changes that did not recheck it.
