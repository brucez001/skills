---
name: empirical-research
description: "Use for $bstack:empirical-research, deciding between plausible alternatives with evidence, testing a hypothesis, or comparing outcomes against project goals. Reuse existing experiments and verification tools. Skip routine edits with a known answer."
metadata:
  internal: "true"
---

# Empirical research

Read [the record conventions](../project-goals/references/records.md). Start with the decision the evidence could change. Read the applicable P and G entries, the verification map and relevant earlier studies. With no records, use the user's stated outcome and name assumptions. If the decision is a preference, report the trade-off for the owner.

## Design the smallest useful comparison

- State a falsifiable hypothesis, the current behavior or control, a realistic alternative, and which result would change the recommendation. Respect existing limits on what may change. Include a failure case that should lose even if it wins on speed.
- Before collecting new results, fix the success measure, guardrails, sample or cases and stopping point. For a retrospective, disclose prior exposure to results. Preserve the original scoring and report any reanalysis separately.
- Choose the cheapest evidence that can answer the question. Inspect prior work for matching versions and inputs. Recompute from raw results when possible. Use the project's own benchmark, usability study, journey, formal check or device procedure for the claim it covers. Cite primary sources for external facts. Avoid launching an entire suite when a targeted comparison discriminates.

## Execute and decide

Keep the baseline, task, judge and environment comparable. Record the build or data identity, what varied, failures, exclusions and contrary cases. Distinguish self-reports, raw scores and reviewed outcomes. Explain overrides and check whether they change the decision. Check a surprising result independently. Count attempts and successes, separate effort from correctness and show how to reproduce the calculation. Label simulated behavior, live integration, physical observation and human judgment separately.

Use one matched comparison by default. Repeat once if a specific ambiguity could reverse the decision. Stop at the agreed budget, when a guardrail fails, or when the remaining question needs unavailable evidence. Do not keep sampling until a preferred answer wins. If inconclusive, retain the baseline and state the next discriminating test.

Recommend adopt, retain, reject or defer against the original rule. Keep the recommendation separate from approval to implement. In a build, hand the choice back to the active playbook, then recheck the integrated result. In an investigation, return the evidence without editing the project. For a requested study or an authorized build with a reusable finding, save a dated R record and update the research index. Link existing reports instead of duplicating raw logs.
