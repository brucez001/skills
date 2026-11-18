### Opening a PR

Run it at the end of a playbook when the request asks for a PR or the Delivery section of the project file makes a PR the default. Otherwise stop with the change committed on its branch, say no PR was opened, and offer one.

Work from a git worktree off trunk, and keep unrelated work out of it. Rebase into small, landable commits. Strip slop from the diff before commit: dead code, needless guards and casts, debug leftovers.

Title: `type(scope): subject`, naming a real symbol when one carries the change. Body: follow the Pull requests section of `.agents/bstack/project.md` (a template or PR skill) when it has one. Otherwise a one-minute briefing under 40 lines with these `##` headings in order, dropping empty ones: `## Why`, `## What changed`, `## Scope`, `## Tradeoffs` (only rejected alternatives a reviewer would otherwise ask about), `## Blast Radius`, `## Verification`.

Stack follow-ups by base branch. Open a PR as a draft with `gh pr create --draft` while it has owed checks, and list them in the body. Open it ready for review otherwise. Opening a PR does not start a babysit.
