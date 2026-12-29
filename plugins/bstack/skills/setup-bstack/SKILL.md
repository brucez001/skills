---
name: setup-bstack
description: Use for $bstack:setup-bstack, "set up bstack for this project", or when a project has no .agents/bstack/project.md. Run once per project. Maps project principles and goals, writes .agents/bstack/project.md from the repository's own scripts, CI, PR template and docs, converts older c-stack project files, and checks the host's model routing.
disable-model-invocation: true
metadata:
  internal: "true"
---

# Setup bstack

Tool names here are Codex's. In Claude Code, read `../../docs/harness/claude-code.md` first.

Write `.agents/bstack/project.md`, the file the other bstack skills read to learn this project. Build it from what the repository already owns. Point at those files, do not copy them.

Run once per project. Run again to refresh the file after the scripts, CI or docs change. Preserve existing product records and the owner's wording.

The main checkout holds the project file. From a worktree, use the parent of `git rev-parse --path-format=absolute --git-common-dir`.

## Steps

### 1. Find what the project owns

Read, do not run.

- Scripts: `package.json` (and workspace packages), `justfile`, `Makefile`, `pyproject.toml`, `Cargo.toml`, `go.mod` and similar.
- CI: `.github/workflows/`, `.buildkite/`, `.circleci/`, `.gitlab-ci.yml`. Note which commands CI runs on every PR.
- Pull request format: `.github/pull_request_template.md`, `.github/PULL_REQUEST_TEMPLATE/`, PR rules in the instructions, and any CI workflow that checks PR titles.
- Docs and instructions: `AGENTS.md`, `CLAUDE.md`, `CONTRIBUTING`, architecture, design and style docs, release and delivery docs, `CODEOWNERS`.
- Project skills: `.agents/skills/` and `.claude/skills/`. Note any skill named `*review*` or `*pr*`, any skill that runs a model checker, prover or verifier against named code, and any `verify-*` skill that drives the app. Each check a formal skill runs is a `formal` row. Each journey a driving skill runs is a `browser`, `device`, `integration` or `fake` row.

If `.agents/bstack/project.md` already exists, read it first. Keep what Bruce wrote and change only what the repository no longer supports.

### 2. Convert older c-stack files

If `.agents/c-stack/project.json` or `.agents/c-stack/verification.md` exists, convert them by [references/c-stack-conversion.md](references/c-stack-conversion.md) instead of starting from the repository alone. Still check each converted command against the scripts from step 1.

### 3. Set up project decisions and write the file

For an ongoing project with a concrete user outcome, use [design-principles](../design-principles/SKILL.md) and [project-goals](../project-goals/SKILL.md) in that order. Check the repository rules from step 5 before writing. Follow [the record conventions](../project-goals/references/records.md). Reuse project-owned equivalents and mark inferred priorities as proposals. Skip unsupported sections and one-off tasks. If asked only to refresh a verification map, keep that scope.

If a milestone register exists, list its generated view under Records and preserve its decisions. For an explicit request to establish milestone coverage, follow [coverage-setup](../coverage-setup/SKILL.md) after goals. Ordinary setup leaves the register optional.

List the resulting paths under Read first. Under Records point to existing studies or the research index when present. Identify project tools that [empirical-research](../empirical-research/SKILL.md) can use and what each measures. Leave experiments for a real question. Setup only inspects available checks.

Use [references/project-template.md](references/project-template.md) for new maps. On a refresh, preserve equivalent headings such as Verification, hand edits and unrelated rows. If a partial checkout lacks a command's source, flag that gap instead of deleting or rewriting the existing check.

- Write only the sections the repository gives you something for.
- Only add commands found in the repository. Mark a real check whose command you cannot find as `ask` and list it in the report.
- Pick each row's proof kind from the template's table. Use CI as the evidence for "Required when", the covered files for a `formal` row, and the covered surfaces for a journey row.
- Put limits that a doc already states as a link to the doc and a few words.
- Do not run the checks to prove them. Bruce reads the table.

### 4. Check the model routing

Follow [references/model-routing.md](references/model-routing.md). Check that the host's instructions define a model for each of the five roles. They are implementation, read-heavy exploration, primary review, second-opinion review and architecture. If a role is missing, print the suggested block. Do not edit any profile or instruction file.

### 5. Say what happens to the file

Decide personal or team by [references/repository-kind.md](references/repository-kind.md), and state the evidence in one line.

- Personal repository. The file will be committed. You do not commit it. Name the path so Bruce can.
- Team repository. The file stays local. Append `.agents/bstack/` to the file `git rev-parse --path-format=absolute --git-path info/exclude` prints, unless it is there. If git already tracks the file, say so and leave it.

### 6. Report

Report briefly.

- The paths written or reused, what is established and which proposed choices need the owner's judgment.
- What came from where, in a line or two. Name any c-stack files converted and say they can be retired once Bruce accepts the new file, except files a project skill still reads.
- Rows marked `ask`, and checks you found in CI but could not map.
- Whether model routing is complete, with the suggested block when it is not.
- Whether the file will be committed or stays local.

End by offering memory once: "Set up memory for this project with `$bstack:mem-setup`?" Skip the offer when `.agents/memory/MEMORY.md` already exists.
