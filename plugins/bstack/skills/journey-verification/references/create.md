# Create a journey verification skill

A serious project needs a scripted way to drive the real app and prove behavior. Launch it, exercise a feature the way a user would, and capture evidence. This path generates that as a project-local skill, `.agents/skills/verify-<app>/`, tailored to the repo. Write it for the next agent, not for a human. It will be read cold, mid-task, by an agent that has never seen the app.

## 1. Interview the repo, not the user

Answer these from the codebase. Ask the user only what you cannot observe.

- **Surface.** What does a user actually touch? A web UI, a CLI or TUI, a desktop app, an API, a mobile app, a library? A repo can have several. Pick the primary one and note the rest.
- **Run.** How does the app start locally? Prefer the repo's own documented dev command (package scripts, justfile, Makefile, README quickstart). Note ports, env vars, seed data and auth.
- **Drive.** How can an agent interact with it from a script? Existing harnesses first, such as Playwright or Cypress specs, expect scripts, PTY helpers, curl-able endpoints, or a debug port. Then a generic recipe, such as Playwright or CDP for web and Electron, a tmux or PTY harness for a CLI or TUI, `xcrun simctl` for an iOS simulator, or plain HTTP for a service. Prefer a harness that runs from a shell over a host's browser or Computer Use tool, so the skill works in Codex and Claude Code alike. Use a host tool only to look, or when no scripted path exists.
- **Observe.** What evidence can be captured? Screenshots, accessibility snapshots, terminal transcripts, response bodies, logs, exit codes, database state.
- **Isolate.** Can two instances run side by side (ports, data dirs, profiles)? Which state is shared with the developer, such as a local database, a dev server already on its port, or a browser profile? Build caches, generated files and install hooks count too. Two dev servers in one folder can share a build cache, and an install hook can rewrite config that every worktree shares. If an instance cannot be isolated, say so in the generated skill. Refusing to double-drive a shared instance beats corrupting the user's session.
- **Side effects.** Which external systems can a drive reach, such as payments, email, SMS, analytics, webhooks or third-party APIs? Say how a run keeps real people and real money out of each one: test-mode keys, test addresses, a disabled integration. Confirm each by reading the code or observing the run, not by trusting a name. Read env and config by key names and value prefixes. Never print a secret.

If the repo's instructions limit when servers or builds may run, the generated skill repeats that limit at its top. If the checkout does not build or start as-is, fix that first or report it precisely, before generating. A skill written against a broken base teaches wrong steps. When an irrelevant missing asset blocks startup (a static dir the API never serves, a sample config), the generated skill may create it, clearly marked as verification scaffolding, and remove it in cleanup.

## 2. Generate the skill

Write `.agents/skills/verify-<app>/SKILL.md` with YAML frontmatter: `name: verify-<app>` and a `description` that names the app, the surface, and when to reach for it. Without frontmatter the skill never registers. Leave it invocable by the model, with no `disable-model-invocation` and no `agents/openai.yaml` policy, so an agent proving a change picks it up unasked. Add a relative symlink at `.claude/skills/verify-<app>` to the new folder, so Claude Code finds it too.

Give it these sections, each grounded in what the interview found, with no placeholders left.

- **Launch.** The exact command that starts the app for verification, and how to tell it is ready (a log line, a prompt). Launch must reach a usable state from an empty data dir, including any migrations and seed data. Ready means usable, not just that a process answers. A database health check can pass while its init scripts are still running. When the data store is shared with the developer and a run may not migrate or seed it, doctor checks the data the journeys need instead, and the skill says so. Include teardown. Launch stops before the first drive unless doctor passes. A short-lived CLI or TUI has no server to keep alive. There, launch means build the binary or install dependencies once, then start each drive in its own isolated PTY or tmux session.
- **Doctor.** One read-only check that answers "is this instance worth driving?" Process up, right version or build, port owned by this run, auth valid. It also reads the effective configuration and fails unless the instance writes to the data the skill expects and every side effect routes to a test target. A dependency only some journeys need, when down, is a warning that names those journeys, and those journeys report it as an unmet precondition. An agent runs it first whenever anything looks off.
- **Drive.** The harness recipe with real selectors and commands from this repo, not examples. Prefer stable handles (ARIA roles and names, data attributes, prompt strings, route paths) over coordinates and tab order. Name the browser or runtime the harness needs and how to install it at the version the repo pins.
- **Evidence.** What to capture for a proof and where it goes. State the proof standards. Exercise the real user path, not internal setters or test-only endpoints. Capture the action and the resulting state, not just the final screen. Verify side effects (files written, rows inserted, messages sent) alongside what is visible. Use mocks only where a production boundary already isolates the external system. When the safe path is a dry-run or test mode, verify what it actually skips by observing files, network and git refs. Some dry-runs still touch the network or open a browser.
- **Cleanup.** How to tear down what the run created. Never kill by process name. Kill what you started. Cleanup removes instances, rows and scratch state the run created, never the evidence. A run on shared data marks the rows it creates and never edits or deletes rows it did not create. Proof artifacts survive the teardown, in a gitignored location the skill names.
- **Helpers.** Any script the skill ships is executable, and the skill body shows how to invoke it. A helper the reader has to reverse-engineer is not a helper.

If the main checkout has `.agents/bstack/project.md` (from a worktree, the main checkout is the parent of `git rev-parse --path-format=absolute --git-common-dir`), add a row to its Verification map for each journey a change can owe. The proof kind is the one the drive gives (`browser`, `device`, `integration` or `fake`). The Command names the skill and the feature file, such as `verify-<app> features/checkout.md`. Required when names the surfaces it covers.

## 3. Seed the feature map

Create `.agents/skills/verify-<app>/features/README.md` plus one file per user-facing feature you can identify. Aim for the top three to five to start, from routes, commands, menus or docs. Follow the shape in [`feature-map-example/`](feature-map-example/), with a README index and one file per feature. Each file answers, from the user's point of view, what the feature is, how to reach it, how to drive it with the harness, and what observable end state proves it works. The four H2s are `Sub-features`, `How to get to it (user POV)`, `Driving it with <harness>`, and `Gotchas`.

If the seed data lacks a precondition that a journey needs, the journey reports a failure and the reason goes in that feature's `Gotchas`. Never weaken the journey to make it pass. The map is the repo's maintained verification source. A proof that drives one convenient entry point is incomplete when the map lists others.

## 4. Prove the generated skill before handing it over

Run its own instructions end to end once. Launch, doctor, drive one mapped feature through every entry point its file lists (one feature is enough, since the map exists so later runs can cover the rest), capture evidence, clean up. After cleanup, confirm the evidence still exists at the named location. A cleanup that eats the proof fails this step. Fix what fails, and run the generated cleanup after every failed iteration too, so broken attempts do not strand processes, ports or rows. A generated skill that was never executed is a draft, not a deliverable.

If you proved it in a stand-in for the real target (a container in place of a fresh VM, a local stack in place of a remote one), list every setup step the stand-in did that the target will not. Those steps stay unverified until a run on the real target covers them.

## 5. Hand off

Tell the user what the skill drives, how isolated a run is and what it shares, how each side effect is kept off real people and money, the feature driven in the proof and where its evidence is, and any product bug the drive hit. Tell the user that running `$bstack:journey-verification` again rechecks the map as the app changes. Suggest a cadence only if they ask.
