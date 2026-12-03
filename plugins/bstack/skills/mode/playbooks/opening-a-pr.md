### Opening a PR

Run it at the end of a playbook when the request asks for a PR or the Delivery section of the project file makes a PR the default. Otherwise stop with the change committed on its branch, say no PR was opened, and offer one.

Work from a git worktree off trunk, and keep unrelated work out of it. Rebase into small, landable commits. Strip slop from the diff before commit: dead code, needless guards and casts, debug leftovers.

Write the title and body with the **pr** skill. The project's instructions, PR template and CI set their format.

Stack follow-ups by base branch. Open a PR as a draft with `gh pr create --draft` while it has owed checks, and list them in the body. Open it ready for review otherwise. Opening a PR does not start a babysit.
