# Model routing

bstack has no model settings. The skills take each role's model from the model routing in the host's instructions: `AGENTS.md` in Codex, `CLAUDE.md` in Claude Code. The five roles are below.

| Role | Used for |
| --- | --- |
| Implementation | Code playbooks and edits |
| Read-heavy exploration | Fast, cheap, high-volume reading and trivial mechanical work |
| Primary review | Review and judgment |
| Second-opinion review | Deep review that cross-checks the primary |
| Architecture | Design and strategy |

## Checking

Read the instructions this session loaded, and the project's `AGENTS.md` or `CLAUDE.md`. The routing may sit in either, as a short list or as prose. A role counts as defined when the text names a model for that kind of work.

If all five are defined, say so in one line.

## Suggested block

When a role is missing, print this block with the missing roles filled from the models the session can spawn. Never write a slug you have not confirmed. Do not edit any profile or instruction file. Bruce pastes it where he wants it.

```text
Model routing, set the model explicitly when spawning a subagent:
Implementation: <model>
Fast, cheap, read-heavy exploration: <model>
Primary review: <model>
Second-opinion review: <model>
Architecture: <model>
```

If Bruce routes two roles to the same model, that is fine. Name the roles that are still missing and leave their slots as placeholders.
