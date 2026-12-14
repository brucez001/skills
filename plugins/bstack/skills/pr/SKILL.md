---
name: pr
description: Write a pull request title and a short description in fixed headed sections, such as Summary and Changes, focused on what the reviewer needs, with screenshots or a diagram where they explain faster than prose. Use when opening a PR, or writing or rewriting a PR's title or description.
metadata:
  internal: "true"
---

# PR

A reviewer reads the description to learn why the change exists, what to look
at and what the diff won't tell them. The diff, CI and the commits show the
rest. Agent drafts run three to five times longer than the descriptions that
merge, and get cut back by hand. Write the version that merges.

Every body uses the same headed sections, so a reviewer knows where to look.
Most merged descriptions are two to six lines of prose, about 300 to
500 characters before headings and media, plus screenshots or a video. Length
is earned by what other developers must know, not by diff size. A 3,000-line
refactor can be a summary sentence, one change and a video. A new convention
that every screen must follow gets a full explanation. A change to a flow or
lifecycle gets one small diagram in place of the paragraph that would describe
it.

[references/examples.md](references/examples.md) has merged descriptions
for each kind of PR set in these sections, plus two drafts set beside the
version that merged. Read it before your first draft in a session.

## The project's format

This skill decides how a description reads. The project decides the format,
which covers the title prefix or type, required sections, how tickets are
linked and where images are hosted. Take it from the project's instructions
file, its PR template, any CI check on titles and the Pull requests section of
`.agents/bstack/project.md`. When that section names a project PR skill,
its rules replace this skill's.

When the project sets its own sections, use its headings in place of the ones
in [Body](#body), fill each the way this skill writes the matching section,
and drop optional sections that would be empty. When it sets none, use the
sections in [Body](#body).

## Title

After any prefix or type the project sets, write an imperative, sentence-case
phrase that names the outcome or the component rather than the mechanism.

- `Fix stale account valuation after trades`
- `Load token icons in one batch`
- `Restyle Switch and add RadioGroup`

When the prefix names where the change lands, such as a platform, package or
service, pick it by where the behaviour changes, not where the file lives.

## Body

Write the body in these sections, as `##` headings with exactly these names,
in this order. Every body has `Summary` and `Changes`. Add another section
only when it has something in it, and never leave one empty or write "N/A" or
"None".

```markdown
> [!IMPORTANT]
> Stacked on #1211. Merge that first.

## Summary
## Before merging
## Screenshots
## Cause
## Changes
## Usage
## Testing
## Not yet verified
## Also fixed
```

- **Callout.** A single merge-order constraint goes in one `> [!IMPORTANT]`
  callout above `Summary`, such as `Stacked on #1211. Merge that first.`
- `Summary`. One or two plain sentences on what changed or what was broken,
  in user terms where there is a user-visible effect. For a bug, give the
  symptom with a concrete example. Then the ticket links in the project's
  format, plus the design file, bug report, upstream issue or related PR a
  reviewer would open.
- `Before merging`. Several steps that must happen first, such as a PR in
  another repository plus content to publish.
- `Screenshots`. Screenshots or a video for anything visible, laid out as
  [Screenshots](#screenshots) says. Don't explain how the media was captured
  or hosted.
- `Cause`. For a bug whose cause isn't obvious, one to three sentences on why
  it happened. An obvious bug has no `Cause`.
- `Changes`. What changed, at the level a reviewer checks, as short bullets,
  or one short paragraph when the change is one idea. A small fix has one
  line. `Summary` says what changed for the user, and `Changes` says how, so
  don't repeat the summary here. Behaviour changes the title doesn't
  suggest go here, one line each. So do library patches: what each patch
  changes, why, and when it can be removed. A diagram, a permalink to the
  risky lines and `### Where to start` go here too, as [Visuals](#visuals)
  says.
- `Usage`. Only for a new tool other developers will call or run, such as a
  hook, helper, command or script, when its name and signature don't show how
  to use it. Say how, in a line or a short snippet. A change to an existing
  tool, a convention, a guardrail or a new data source goes in `Changes`. Most
  PRs have no `Usage`.
- `Testing`. Setup a reviewer can't guess, such as a feature flag to enable or
  an admin page that approves a request, and the one verification line that
  [Leave out](#leave-out) allows for a check CI doesn't cover. Don't write a
  generic test plan.
- `Not yet verified`. On a draft, the required checks that haven't run, one
  line each. Delete the section when the PR is marked ready.
- `Also fixed`. Small unrelated fixes, one line each.

Some kinds of PR lean on particular sections.

- **Design-system or component work.** `Summary` is one or two sentences and
  the design link, and `Screenshots` carries the rest. `Changes` holds the
  component's adoption, as in "Moves the trade and bundle tab bars onto
  `TabTrack`", and effects outside the component, such as a changed default
  other screens inherit or another screen that now behaves differently. Don't
  list variants, sizes, animation details, keyboard or accessibility
  behaviour, or removed internals, because Storybook and the diff show them. A
  +636/−213 `TabTrack` PR merged as one sentence, one adoption line and two
  videos.
- **A new tool for other developers**, such as a hook, tracking API or
  command. `Usage` says how to use it. This is where a longer body, a code
  snippet or a small diagram is justified.
- **A convention or guardrail other developers must follow.** `Changes`
  states the rule and what enforces it.
- **Flow or lifecycle change**, such as sign-in, payments, startup, sync,
  push or app lock. `Changes` opens with one diagram when the change passes
  the test in [Visuals](#visuals), then adds only what the diagram can't show.
- **Upgrade or migration.** `Changes` lists the API changes that affect other
  call sites.

## Visuals

Choose a visual by what the reviewer must check, and let it replace the prose
that described the same thing. Most PRs need one visual or none.

| The change | Visual |
| --- | --- |
| Existing UI looks different | Before and after screenshots, side by side |
| New UI | Screenshots of the state the change adds |
| A new interaction, gesture or animation | A video |
| UI code changes but nothing looks different | One line in `Changes`: "No visual change." |
| A flow across the client, the backend, native code or a third party | Mermaid `sequenceDiagram` |
| States and transitions, such as a lock, startup or retry lifecycle | Mermaid `stateDiagram-v2` |
| Where data comes from, or which modules call which | Mermaid `flowchart LR` |
| One section of code carries the risk | A permalink to those lines, with one sentence on what to check |
| A large PR where reading order matters | `Where to start` steps |

Diagrams:

- Draw one only when the change spans three or more parties, adds or changes
  states, or moves where data comes from. Don't diagram a screen-to-screen
  flow (use a video), a single component, or a cause that fits in a sentence.
- Use one diagram per PR, or a before-and-after pair when the shape itself
  changed. Keep to about six participants or eight nodes, showing the path the
  reviewer must confirm rather than every branch.
- Build it from code you have read. Every arrow must exist in the diff or in
  the code it calls. Mark what the PR adds or removes in the label, such as
  `(new)`, not with colour, because GitHub renders it in light and dark
  themes.
- Write it as Mermaid under `Changes`, not as an image. GitHub renders it and
  it stays editable.
- Delete the sentences and bullets the diagram now shows.

`Where to start` is for a PR of more than about ten non-generated files whose
order isn't obvious. Put it as `### Where to start` at the top of `Changes`.
List three to five steps in dependency order (the new contract or mechanism,
its first consumer, then the wiring), each with a clause on why it comes
there. Then name what can be skimmed, such as generated code, the lockfile or
a rename. Name symbols, not every file.

Never put the problem, the fix or anything a reviewer must act on inside
`<details>`, because reviewers skip collapsed text. Use it only for evidence
some reviewers will want, such as the crash log behind a fix, and never to
keep something from [Leave out](#leave-out).

[references/visuals.md](references/visuals.md) has the Markdown for each
visual, Mermaid syntax that renders reliably, and an example body. Read it
before adding a diagram, a before-and-after table or a permalink.

## Leave out

Cut these from every draft:

- Check results such as lint, typecheck, static analysis and unit test
  counts. CI reports them. Leave out local environment trouble such as a
  missing linter, a registry 401 or absent codegen.
- Validation transcripts. Add one verification line only for a fix that
  depends on a device, OS, browser or live service CI doesn't cover. Say where
  and what: "Verified on an API 37 emulator: the header is 56dp below the
  status bar." For UI work, the media is the evidence.
- File paths, per-file or per-platform change lists, and lists of tests or
  specs added or updated. A permalink to the risky lines is the exception.
- Token values, pixel sizes, thresholds, constant names, spring settings and
  before-and-after value tables, unless the value is the decision a reviewer
  must approve.
- Before-and-after copy. Use a screenshot or "Update copy".
- Sections not listed in [Body](#body), such as `Why`, `Context`,
  `Validation`, `Tests`, `Notes`, `Open questions`, `Scope`, `Not included`,
  `Follow-ups` and `Known issues`. Ask the user about a real open question
  instead of posting it. Keep a one-line out-of-scope note in `Changes` only
  when a reviewer would otherwise ask for that work.
- "No X changes" or "Y is unchanged", unless a reviewer would reasonably
  assume otherwise. UI code with no visible change is one such case.
- The investigation story: bisects, diagnostic commits, temporary harnesses,
  released backends and statements that no production data was touched.
- Rationale repeated across a summary and a why, and comparisons with other
  apps.
- Test-plan checkboxes.
- Decoration: emoji, badges, colour-coded diagrams, and tables of things that
  aren't being compared.
- Agent footers and trailers such as `_Created with Jarvis Code._`,
  `Generated with Claude Code` and co-author lines.

## Screenshots

Start from the evidence the work already captured. When a browser or device
check, a project verify skill or Computer Use saved screenshots or a recording
of the change, attach the ones that show the state the change adds. Use only
evidence taken after the last edit to what it shows, and skip any that shows a
secret or a real person's data.

For anything that evidence doesn't show, take the screenshot yourself when
that's easy, and put it in the body. It's easy when the surface already runs,
such as a booted simulator or emulator with the app, a local dev server or
Storybook. Don't start dev servers, seed data or rebuild the app just for a
screenshot. When it isn't easy, follow the final-pass rule below.

- Show the state the change adds, such as the sheet or modal open over its
  screen, not just the screen it starts from. Use the asset or flow the user
  names.
- For a change to existing UI, put the before and after in one table row.
  Capture both on the same device, theme and scroll position so they are the
  same height, because GitHub centres a shorter image in its cell. Use a
  before shot you already have, such as the ticket's screenshot or a running
  copy of the base branch. Otherwise, show the after alone.
- When showing several states, name each row `Screen › state`, such as
  `Checkout › Review, dark`. Add a dark row only when the change depends on
  the theme.
- Drive the surface the way the project's verification map or verify skill
  does. Don't commit a flow written only for the screenshot.
- Leave the account as you found it. Back out of the flow, for example by
  tapping cancel or keep, rather than confirming an order or a replacement.
- Look at the image before posting it.
- Host images where the project's instructions say. Otherwise put them on
  their own branch, not the PR branch, and link them by commit so the link
  survives the branch being deleted. Push only when you are creating or
  editing the PR. Each push is a new root commit, so give it a new branch
  name rather than pushing over an earlier one:

  ```bash
  blob=$(git hash-object -w shot.png)
  tree=$(printf '100644 blob %s\tshot.png\n' "$blob" | git mktree)
  commit=$(git commit-tree "$tree" -m "Add screenshot for PR <n>")
  git push origin "${commit}:refs/heads/<user>/<topic>-pr-assets-${commit:0:7}"
  ```

  Then embed it with `<img width="300" alt="<what it shows>"
  src="https://<host>/<owner>/<repo>/blob/<commit>/shot.png?raw=true" />`.
  Phone screenshots are `width="300"`. Put images under `## Screenshots`.
- GitHub reliably plays only videos uploaded through its web editor. For a
  recording, give the user its local path in your reply so they can drag it
  into the PR.

## Voice

- Write in plain present tense: "Adds", "Fixes" or "Brings X in line with
  the design system."
- Put component, prop, function and flag names in backticks. Use names a
  reviewer will search for in the diff.
- Use British or Australian spelling, as in localise, colour, behaviour and
  standardise.

## Final pass and posting

Delete every sentence that wouldn't change what the reviewer checks or how
they test it. If a body for an ordinary change runs past about eight lines of
prose, cut it again.

Check the headings against [Body](#body): only the listed sections, in that
order, with `Summary` and `Changes` present and none empty. Move a sentence
that sits in the wrong section rather than adding a heading for it. Keep
`Usage` only when the PR adds a tool whose use isn't obvious, and otherwise
move what it says into `Changes` or cut it.

If the body has a diagram, check each arrow against the code once more, and
delete any prose that repeats it.

Check the body against the verification that ran, whether you are writing a
new body or editing one already posted. When the body lacks them, add the
media a check captured under `Screenshots`, and under `Testing` the one
verification line earned by a check CI doesn't cover.

For a visible change without media, don't put placeholders in the body. Tell
the user in your reply that a screenshot or video would help, and why you
couldn't capture one.

When you give the user a draft rather than posting it, put the title on its
own line, then the body in one fenced `markdown` block so both paste cleanly.
Use a four-backtick fence when the body holds a code block or diagram.

Create or edit the PR only when the user asked or a playbook step opens it.
`gh pr` run from the checkout uses the remote's host. Elsewhere, pass
`--repo <host>/<owner>/<repo>`. `gh api` doesn't read the remote, so pass
`--hostname <host>` for any host but the default. Pass the body with
`--body-file` so the Markdown stays intact.
