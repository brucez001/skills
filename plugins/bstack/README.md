# bstack

Bruce's engineering workflow for Codex and Claude Code. It is [pstack](https://github.com/cursor/plugins/tree/main/pstack) by Lauren Tan, trimmed to the parts Bruce uses, with a few pieces from c-stack and a project memory that pstack does not have.

bstack trusts what the code proves over what a reviewer believes. Names, types, structure, tests and formal checks carry that trust. Review and judgment cover only what no check can settle.

bstack keeps the codebase agent-friendly. That means each kind of change has one obvious way to be made, and a change made the wrong way fails to build or fails a check. The code is rigid and leaves few judgment calls, so any agent or new teammate puts the same change in the same place and builds it the same way. The idea is Lauren Tan's: [hard constraints in the code](https://x.com/poteto/status/2078527882499150286) guide agents better than rules in a prompt. Every task is built to that standard, review probes for it, and `correct` fixes a repository where agents keep making the same mistakes.

## Skills

Invoke a skill by name: `$bstack:<name>` in Codex, `/bstack:<name>` in Claude Code.

| Skill | Use it for |
| --- | --- |
| `mode` | Any substantive task. It restates the goal, picks a playbook, delegates, verifies and reports. |
| `design-principles` | Distil durable project decisions from requirements and test them against real trade-offs. |
| `project-goals` | Set measurable outcomes and guardrails for the project and its subsystems. |
| `empirical-research` | Compare alternatives, check the evidence and record a decision the results can support. |
| `coverage-setup` | Draft a milestone register from project requirements, goals and verification procedures. |
| `coverage-update` | Revise scope, preserve owner decisions and import bounded attempts. |
| `coverage-review` | Explain scope, affected checks and readiness from existing records without running an audit. |
| `review` | Adversarial review of a diff, branch, range, PR or design. Findings count only when a run proves them. |
| `lean-comment` | Moving what comments say into names, structure, checks and commit messages, and cutting the rest |
| `lean-test` | Cutting low-return tests, making valuable flaky ones deterministic, and adding a test only where a real regression could escape |
| `pr` | A PR title and a description in fixed, headed sections that a reviewer can read in a minute, with screenshots or a diagram where they beat prose. Picked automatically. The project's instructions, PR template and CI set the format. |
| `formal-verification` | Proving one promise where tests rarely reach the case that breaks it, such as event order, retries or a state machine. It leaves a project skill that rechecks the promise. Run again, it brings that check back in line after the code moves. |
| `journey-verification` | A scripted way to launch the app, drive it as a user would and keep the evidence, with a map of its features. Run again, it rechecks every feature from source and live. |
| `correct` | Removing the mistakes agents keep repeating in a repository. It fixes each at the strongest level that works, from architecture down to docs, and proves the fix on a past mistake. |
| `architect` | Types, signatures and module shape before code |
| `how` | How a subsystem works, and where code should live |
| `teach` | An explanation at your pace, with a small diagram when a picture is faster |
| `setup-bstack` | Once per project. Writes `.agents/bstack/project.md`. |
| `mem-setup` | Once per project. Creates or imports `.agents/memory/`. |
| `mem-update` | Folding inbox notes and repository changes into memory. Also picked when you ask to remember something. |
| `typescript-best-practices` | Picked automatically for `.ts` and `.tsx` work |

`mode` routes to eight playbooks in `skills/mode/playbooks/`: Feature, Bug fix, Investigation, Refactoring, Multi-phase plan, Opening a PR, Babysit and Authoring a skill. The `principle-*` skills hold the practices the playbooks apply. They are hidden from the skill list and read by path.

## Start in a project

1. Make sure the instructions name a model per role. Codex reads `AGENTS.md`, and Claude Code reads `CLAUDE.md`. The roles are implementation, read-heavy exploration, primary review, second-opinion review and architecture. A role with no model runs on the chat's model.
2. Run `$bstack:setup-bstack`. It writes `.agents/bstack/project.md`, which points at what the project already owns: its checks as a verification map, review angles or a project review skill, delivery limits, where the PR format is set and where run records go.
3. Run `$bstack:mem-setup`. It shows a plan, then creates `.agents/memory/` or imports an existing memory without renumbering.

## Project decisions

Run `$bstack:setup-bstack` to discover the project's own sources and draft missing principles and goals. For a one-off task the verification map can stand alone. Existing projects can add the records separately. Try these requests in order.

- `$bstack:design-principles` Find the choices we keep making and show the trade-off behind each.
- `$bstack:project-goals` Connect those choices to observable results and existing checks.
- `$bstack:empirical-research` Compare the two proposed workflows on the same tasks and save the findings.

`$bstack:mode` reads the relevant records before setting scope. It uses research when a comparison could change the decision and checks the original outcome after implementation. A read-only question stays in chat. Proposals stay advisory until accepted.

Default [records](skills/project-goals/references/records.md) live beside `project.md` in the main checkout's `.agents/bstack/`. Use `principles.md` for durable choices, `goals.md` for success criteria and `research/index.md` for links to studies. The project can point to its own equivalents. Check default records from this plugin directory with `python3 skills/project-goals/scripts/check.py /path/to/project/.agents/bstack`.

## Milestone coverage

For a project with several milestones, use `$bstack:coverage-setup` after agreeing the goals. It drafts `.agents/bstack/register/register.json` and a generated view in the main checkout. Review scope with `$bstack:coverage-review`. A draft cannot produce a product score. With explicit owner approval, use `$bstack:coverage-update` to freeze that version. Then import individual verification receipts as work proceeds. Read the [register guide](skills/coverage-setup/references/register.md) for the shared Python runner, append-only history and evidence rules. Projects without a register keep their existing workflow.

## Memory

```text
.agents/memory/
  MEMORY.md     read order and the last update line
  state.md      where the project is now
  decisions.md  D-numbered decisions
  lessons.md    L-numbered lessons
  topics/       one file per subsystem
  inbox/        notes waiting to be folded in
  archive/      superseded and expired entries
```

A task reads `MEMORY.md`, `state.md` and the relevant inbox notes at the start. When it produces a decision, a correction from you or a change of state, it writes one note to `inbox/`. `$bstack:mem-update` folds the notes in. Its scripts refuse to write when someone else edited memory mid-run, and they check IDs, links and secret patterns before anything lands. It never reads chat transcripts.

Scheduling is up to you. A scheduled job needs one line: "In <repo>, use $bstack:mem-update."

## Limits

- Codex's `workspace-write` sandbox makes `.agents/` read-only. A session there cannot write inbox notes or run `mem-setup` until you approve the write or use full access. Measured with Codex CLI 0.160.0.
- Claude Code subagents run Claude models only. `docs/harness/claude-code.md` maps the Codex names in the skills, and says what to do about GPT review seats.
- A team repository keeps `.agents/bstack/` and `.agents/memory/` out of git through `.git/info/exclude`. That is not a privacy boundary.

## Changing bstack

Edit the files in this repository. A linked install sees the change in the next chat. An installed copy needs a version bump in both manifests and a reinstall, as the repository README says. `python3 -m unittest discover -s tests` from the repository root checks the structure and the memory scripts.
