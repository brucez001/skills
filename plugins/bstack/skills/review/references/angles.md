# Default review angles

Each angle is a charter for one reviewer. Copy its section into the brief. A project file's Review section replaces these when it lists its own.

Every angle leaves alone what CI enforces: lint, type checks, formatting. A suppression added to get past one of them is in scope.

## Correctness and lifecycle

The default primary angle. Does the code do what the intent says on every path a user can reach?

- Async ordering: work that should wait for two loads but reads one, stale responses landing after a newer request, navigation racing a pending action.
- Lifecycle: effects and listeners without cleanup, subscriptions not recreated after a reconnect, state written after teardown or logout.
- Partial failure: storage or network rejecting halfway and leaving cached state ahead of what the user sees, retries that replay a non-idempotent call.
- Limits and edges: first page only, empty lists, zero values, boundary amounts, locale-specific formats.

## Data and contracts

- API and schema contracts do not change from one side alone. Another service's internal format must not leak into this code.
- Caches and stores stay right after a mutation, including deleted items and lists.
- Persisted state: key changes, migration of existing values, behavior when a read throws.
- Callers of every changed signature, export, or type, including ones the diff does not touch.

## Platforms and environments

Use when the code runs in more than one runtime. Name the platform a finding needs.

- Platform variants that are missing, or present and unneeded.
- Navigation and back paths: a completed flow must not land on a stale screen.
- Layout: safe areas, keyboard overlap, small screens.
- Configuration that differs between local, CI, and production.

## UI, accessibility, and copy

- Use the design system's components and tokens. A bespoke piece next to its siblings needs a reason. Check dark mode, loading states, and layout shift.
- Roles and labels match behavior, and keyboard use works.
- No hard-coded currency, locale, or number format. User-facing copy goes through the project's translation layer.
- Interaction tracking carries stable ids and static labels, never personal or account details.

## Security and money

Use on any risk-surface change, with the strongest available reviewer.

- Auth and locks fail closed. A throwing read must not unlock anything. Check session changes, account switches, and deep-link validation.
- Money: amounts, rounding, currency, quote freshness, double submission, and what the user confirmed against what is sent.
- No customer data in logs, errors, or analytics. No secrets in code.
- Dependency overrides and patches stay compatible with every consumer.

## Structure and conventions

- Layer: shared against local code, and where state and utilities live. Reuse the existing helper instead of a near-copy.
- Dead weight: unused code, imports, and dependencies, and tracked generated files.
- Names say what the thing does.
- Proportion: complexity added to a core component must pay for itself. Unrelated changes are split out or labelled.
- Comments and tests get their own passes. Do not review them here.

## Agent-friendliness

Use when the change adds, moves, renames or removes something later work will find, copy or run: a module, an exported name, a pattern, a rule, a check, or an instruction file. A codebase is agent-friendly when each kind of change has one obvious way to be made, and a change made the wrong way fails to build or fails a check. Look for where this change leaves a choice open or a rule soft. Whoever changes this code next, agent or person, arrives cold with only the repository. So did you, which makes your own first moves the evidence. Each run here is a move a newcomer would make, and a naming or structure finding counts when that run shows the miss.

- Findability: search for what the change adds or moves in the words the intent and the product use, not in identifiers you learned from the diff. It is a finding when those words do not lead to the code, by search or by following references from what they do hit. A miss on a synonym is not one. Report the commands, what they returned, and the name that would have hit. An identifier the change assembles from pieces is a finding too, when a search for the whole name misses where it is defined or used.
- One way: search for how the area already does what the change does. A second way to do the same job, with the first left in place and nothing that requires both, is a finding. Show both sites.
- Open choices: for each option, flag, fallback or special case the change adds, search its callers and the intent. One that no caller uses and the intent does not ask for is a finding.
- Rules without a check: when the change adds a rule that later work must keep and a check could decide, such as two lists that must match, and only prose, a comment, or review states it, break the rule from a repro file that leaves the scope's files as they are, and run the project's checks. A pass is a finding. When only an edit to the scope's code can break it, report the rule as unprobed, not as a finding.
- Checks the change adds are under review themselves: run each in your worktree by its documented command, with no terminal input. An undeclared prerequisite, a wait for input, a different result on a second run, or a failure that does not say what to fix is a finding.
- Stale text: search instruction files, READMEs, docs and examples for every name the change moved, renamed or removed. Text the change made false is a finding.

## Tests and evidence

- Removing tests for security mechanisms, async races, or stale-state guards is a finding.
- Removed or renamed selectors break end-to-end flows. Confirm each id no longer renders before calling it broken.
- An edited end-to-end flow is unverified until it runs. Say so.
- A flaky test needs its mechanism found before its timeout is raised.

## History and prior review

For Panel and Deep reviews, and for edits to old or fragile code.

- `git log -L` and `git blame` on the changed hunks: reverts, earlier fixes this undoes, constraints recorded in commit bodies.
- Earlier PRs on the same files and their review threads (`gh pr list --search <path>`). Comments that apply again.

## Tooling and CI

When scripts, pipeline files, task runners, lint rules, or dependency files change.

- A gate that passes when it cannot check, such as a registry down or unparseable input.
- Pipeline edits that drop a flag or a step, and a `cd` that breaks relative paths.
- Checks weakened or baselines changed to get green.
