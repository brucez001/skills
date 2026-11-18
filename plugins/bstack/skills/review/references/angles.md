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
