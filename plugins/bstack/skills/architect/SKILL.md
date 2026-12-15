---
name: architect
description: "Sketch types, signatures, and module structure before code, then stay in the loop while implementation fills in. Use for $bstack:architect, 'architect this', 'design this', or non-trivial work where jumping to code would lock in the wrong shape."
disable-model-invocation: true
metadata:
  internal: "true"
---

# Architect

Tool names here are Codex's. In Claude Code, read `../../docs/harness/claude-code.md` first.

Before writing code, trace every system the change touches, then sketch two different shapes for it (types, signatures, module boundaries) and pick the one where each piece of state has one owner, each task has one way to do it, and callers need to know least. Redesign instead of patching if workarounds repeat.

Apply the **principle-exhaust-the-design-space** skill while sketching the shapes, the **principle-keep-the-codebase-agent-friendly** skill when choosing names, where each module lives and what enforces each rule the design adds, the **principle-outcome-oriented-execution** skill when the design will be built across phases, and the **principle-fix-root-causes** skill when the sketch answers a bug.

For a large or contested design, compare two shapes when the design is open: give each to its own subagent on the architecture model from the model routing, with the same brief and its own worktree, then read both end to end, pick one base, and fold in what the other did better.
