---
name: project-goals
description: "Use for $bstack:project-goals, setting or reviewing measurable outcomes for a product and its subsystems, or translating the relevant goals into acceptance checks. Keeps project targets separate from observed results."
metadata:
  internal: "true"
---

# Project goals

Read [the record conventions](references/records.md) and the main checkout's `.agents/bstack/goals.md` when present. For an ordinary task, use the relevant goals to shape its scope and checks. Create or revise records during setup or when asked to maintain them.

## Define success

1. State the end-to-end outcome in the user's terms. Map the parts that can fail independently to their own goals. Link the scope, existing requirements, [design principles](../design-principles/SKILL.md) and verification map. Avoid a second feature backlog.
2. For each goal name the actor, starting conditions, observable result and pass rule. Identify the trade-off that must stay protected. A quicker task with a wrong saved result fails.
3. Give a reproducible measurement. Name the fixture or population, denominator and time window where relevant, command or observation, evidence kind and limits. Keep the target independent of the latest measured value. Establish a baseline before claiming improvement. If there is no agreed number, use a supported pass condition or propose a target separately.
4. Challenge the measure. Would a wrong implementation still score well? Would a correct alternative fail only because it uses a different control? Add a negative case, inspect saved state or qualify the measure before relying on it.

## Use the result

Map relevant G IDs to the current task's observable scope and one check per claim. Reuse the project's verification skills. For an uncertain choice or a missing comparison, route to [empirical-research](../empirical-research/SKILL.md). Check the actual affected surface after a change.

Report the outcome against the original criterion with its evidence and any regression. Separate passed, failed, inconclusive and unmeasured. Give partial coverage precisely. A simulated success cannot close human or device acceptance. Keep dated results in the run or research record. Propose changed thresholds separately with the old value and reason visible.
