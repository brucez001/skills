# Personal or team repository

Two bstack steps depend on the answer. `setup-bstack` decides whether `.agents/bstack/project.md` is committed. `$bstack:mem-setup` decides whether `.agents/memory/` is committed and where the memory read rule goes.

| | Personal repository | Team repository |
| --- | --- | --- |
| Project file and memory | Committed | Stay local, listed in the repository's `info/exclude` file |
| Memory read rule | The project's `AGENTS.md` | Each host profile Bruce names, nowhere else |

## Deciding

Read the evidence and state it in one line. Ask Bruce only when it conflicts or is thin.

- `git remote -v`. No remote, or a remote under Bruce's own account, points to personal. An organisation remote points to team.
- `git shortlog -sne HEAD`, limited to recent history. Commits by only the author in `git config user.email` point to personal. Several authors point to team.
- Files that name other owners, such as `CODEOWNERS` or a required review rule, point to team.

Bruce's answer wins. If he gives none and the evidence is thin, treat the repository as a team repository. Local files are the safer default.

## Keeping files local

Append the path to the repository's `info/exclude` file. Worktrees share it. Find it with:

```text
git rev-parse --path-format=absolute --git-path info/exclude
```

Never write `.git/info/exclude` as a literal path. In a linked worktree `.git` is a file, not a folder. Append a line only when it is not there yet. Exclusion keeps files out of commits but it is not a privacy boundary, and it does not affect files git already tracks. When a path is already tracked, say so and leave it for Bruce to decide.
