# Project records

The shared skills supply the method. Keep each project's decisions under `.agents/bstack/` alongside `project.md`. From a linked worktree use the parent of `git rev-parse --path-format=absolute --git-common-dir`. Check the code on the branch under investigation separately. In a plain folder use the project root.

Read project instructions, existing records and relevant memory before writing. Use [setup's repository rules](../../setup-bstack/references/repository-kind.md) for team exclusions. If local-only records cannot be kept out of tracked files, report the conflict and return a draft in chat. Never commit as part of setup. Do not store credentials, private samples or raw logs here. Link existing authoritative documents. If the project already owns equivalent records, use their format and point to them under Read first in `project.md`. Skip unused files and empty directories.

## Default Markdown format

- `principles.md` contains headings like `## P01 Preserve the original`.
- `goals.md` contains headings like `## G01 Recover an editable copy`. State the overall outcome above them.
- Immediately below a P or G heading write `**Established**`, `**Proposed**` or `**Retired**`. On that same line after the status, list related principle IDs for a goal when applicable, e.g. `**Established** P01 P03`. Explain the rule or measure in the body and link its source or identify the dated owner instruction. A proposal is advisory. Only an explicit decision or authoritative requirement establishes a rule. A proposal cannot constrain an established goal.
- A study lives in `research/R001-short-name.md` with a matching heading like `# R001 Recovery comparison`. Put the relevant G IDs on the next nonblank line, e.g. `G01 G03`. For a standalone study with no matching goal use `Standalone` and state the outcome in the body. Include the date, question, method, evidence, limits and recommendation. Link it from `research/index.md` with a short finding. Use relative Markdown links to local evidence.

Qualify IDs in prose when another document shares the numbering, for example “principle P01” and “requirement P01”. Keep IDs stable. Add new numbers after the highest used. Retain past studies and retired IDs. On refresh, preserve hand edits and leave unchanged records alone. Re-read before writing, use narrow edits and create new study files exclusively. On a collision, re-read and reconcile. Never lower a target, change a priority or promote a proposal on the strength of an experiment alone. Show the proposed change and its evidence to the owner. In a read-only task return it in chat.

After writing the default format, run `python3 <project-goals skill directory>/scripts/check.py <main checkout>/.agents/bstack` using the [bundled checker](../scripts/check.py). It checks default IDs, status lines, dependencies, study index membership and local file links in these records. Inspect project.md, section anchors and external references separately. Verify meaning against the sources separately. When project memory is in use, follow its inbox rule for durable decisions or state changes. Link the canonical record and keep memory short.
