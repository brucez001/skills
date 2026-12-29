# Project file template

`setup-bstack` writes this file to `.agents/bstack/project.md`. Use these headings for new files. Preserve an existing Verification table when adding project decisions. Every section is optional, so write only the ones the repository gives you something for. The title is always there.

```markdown
# <Project> for bstack

## Read first
- `AGENTS.md`
- `docs/<instruction file the project owns>.md`
- `.agents/bstack/principles.md` for project trade-offs and `.agents/bstack/goals.md` for acceptance, or the project's equivalents when present

## Verification map
| Check | Command | Proof kind | Required when |
| --- | --- | --- | --- |
| Lint | `<script>` | static | any source change |
| Unit tests | `<script> <filter>` | pure | logic changes |

## Review
Review angles for this codebase, or the project review skill that `review` hands over to.

## Delivery
Limits such as "never merge", the target branch, who lands PRs.

## Pull requests
Where the PR format is set: the template, the instructions that set the title, a CI title check. Add what no file says yet, such as when each title prefix applies.

## Records
Where long-task run records and handoffs go. Include the research index and available comparison tools when present.
```

## What each section holds

| Section | Holds | Source in the repository |
| --- | --- | --- |
| Read first | Instruction files to read before work, beyond `AGENTS.md`. One path per line, with a few words on when it matters. | Design docs, `CONTRIBUTING`, architecture and style guides, `CLAUDE.md` when it holds more than a pointer |
| Verification map | One row per check a change can owe. | `package.json` scripts, `justfile`, `Makefile`, `pyproject.toml`, the commands CI runs, and the checks a project verify skill runs |
| Review | Angles worth a reviewer's time here, as a short list, or the path of the project's review skill. | A skill named `*review*` under `.agents/skills/` or `.claude/skills/`, `CODEOWNERS`, review notes in the docs |
| Delivery | Limits on what an agent may do with the result. | Release docs, branch rules, instructions that name who merges |
| Pull requests | Where the PR format is set, which the **pr** skill follows. A project PR skill replaces **pr**. | `.github/pull_request_template.md`, `.github/PULL_REQUEST_TEMPLATE/`, PR rules in `AGENTS.md`, a workflow that checks PR titles, a skill named `*pr*` |
| Records | Where run records and handoffs go. | An existing records folder, else leave the section out |

## Verification rows

- **Check** is a short name such as `Lint` or `Web journey`.
- **Command** is the exact entry point from the repository, with its arguments as the repository writes them. Never write a command you did not find. When a row is real but its command is not obvious, write `ask` and list it in the report.
- **Proof kind** is one of the kinds below.
- **Required when** names the change that owes the check, in a few words. Use what CI enforces as the evidence. A `formal` row names the files its verify skill covers. A journey row from a verify skill names the surfaces its feature covers.

| Proof kind | Meaning |
| --- | --- |
| `static` | Lint, types |
| `pure` | Unit tests of pure logic |
| `formal` | A model checker, prover or verifier covers every case in a stated scope |
| `fake` | Workflow against fakes or mocks |
| `integration` | Real services or runtime |
| `browser` | A browser drives the change |
| `device` | Simulator or device |
| `human` | Judgment no check can settle |

## Point, do not copy

The repository already owns its scripts, CI, docs and templates. The project file points at them with a path or a command and adds only what no file says yet, such as which check proves which kind of change. When a doc already states a limit, link the doc and state the limit in a few words.
