# Visuals for PR bodies

This file has the Markdown for each visual in the SKILL.md table. Copy the
shape, not the content: every name, arrow and state below is a placeholder.
Each one renders on GitHub and GitHub Enterprise.

## Contents

- Before and after screenshots
- Sequence diagram
- State diagram
- Flowchart
- Mermaid syntax that renders reliably
- Permalink to the risky lines
- Where to start
- Callout and collapsed evidence
- Example body

## Before and after screenshots

One pair:

```markdown
| Before | After |
| --- | --- |
| <img width="300" alt="Sign In with the logo overlapping the title" src="https://<host>/<owner>/<repo>/blob/<commit>/sign-in-before.png?raw=true" /> | <img width="300" alt="Sign In with the logo above the title" src="https://<host>/<owner>/<repo>/blob/<commit>/sign-in-after.png?raw=true" /> |
```

Several states:

```markdown
| | Before | After |
| --- | --- | --- |
| Trade › Review | <img width="300" alt="..." src="..." /> | <img width="300" alt="..." src="..." /> |
| Trade › Review, dark | <img width="300" alt="..." src="..." /> | <img width="300" alt="..." src="..." /> |
```

Keep each table row on one line, because a line break inside it ends the
table. For desktop web, set each image to about `width="440"` so the pair
fits side by side. A single desktop image can be `width="540"` or wider.

## Sequence diagram

Use this for a flow across the client, the backend, native code or a third party.

````markdown
```mermaid
sequenceDiagram
  actor User
  participant App
  participant Backend
  User->>App: Continue
  App->>Backend: Submit request
  Backend-->>App: Challenge
  App->>User: Prompt (new)
  alt Verified
    App->>Backend: Retry same request (new)
  else Cancelled or failed
    App->>User: Fallback sheet
  end
```
````

Use `->>` for a call and `-->>` for a reply. Use `alt`/`else` only for the
branch the PR changes. Use `participant X as Longer label` when a name won't
fit.

## State diagram

Use this for a lifecycle such as app lock, startup or a retry loop.

````markdown
```mermaid
stateDiagram-v2
  [*] --> Idle
  Idle --> Pending: Start
  Pending --> Done: Succeeded
  Pending --> Failed: Error
  Failed --> Pending: Retry (new)
  Done --> [*]
```
````

Label each transition with the event that triggers it, not the function that
handles it.

## Flowchart

Use this for a data source or for which modules call which. Use one diagram
with the changes marked:

````markdown
```mermaid
flowchart LR
  Screen --> Hook["useThing (new)"]
  Hook --> Backend["Backend query"]
  Screen -. removed .-> Local["Hard-coded list"]
```
````

Use a before-and-after pair only when the shape itself changed:

````markdown
**Before**

```mermaid
flowchart LR
  A --> B --> C
```

**After**

```mermaid
flowchart LR
  A --> C
  B --> C
```
````

## Mermaid syntax that renders reliably

A syntax error shows the reviewer an error box instead of the diagram.

- Quote any node label that has punctuation: `Hook["useThing (new)"]`. An
  unquoted `(`, `[` or `{` inside a label breaks the parse.
- Use plain words in sequence messages. A `;` ends the statement early, so
  the rest fails to parse, and a `#` cuts the message short, so write
  `PR 1395`, not `#1395`.
- Keep to `flowchart LR`, `sequenceDiagram` and `stateDiagram-v2` with the
  forms above. Skip `classDef`, `style`, colour and themes.
- Give node IDs short single words, and put the real names in labels.

## Permalink to the risky lines

A link to lines at a commit renders as a code snippet when it's on a line by
itself and points into the same repository. Use a commit already pushed to the
PR branch, and put one sentence above it:

```markdown
The part to check is the race guard: a late result must not complete a replaced challenge.

https://<host>/<owner>/<repo>/blob/<commit>/<path>#L40-L58
```

Use one or two, never one per file.

## Where to start

This goes at the top of `## Changes`.

```markdown
### Where to start
1. `<new hook or type>`: everything else calls it, so its contract comes first.
2. `<its first caller>`: <what to check there>.
3. <the wiring>: <why it's routine>.

Skim the generated code and the `<old>` → `<new>` rename.
```

## Callout and collapsed evidence

The callout goes above `## Summary`.

```markdown
> [!IMPORTANT]
> Stacked on #1211. Merge that first.
```

Use one callout per body at most.

````markdown
<details>
<summary>Crash log</summary>

```text
<the frames that show the fault>
```

</details>
````

Put a blank line after `<summary>` and before `</details>` so the Markdown
inside renders.

## Example body

This is a passkey payment PR (`Support passkey payment approval`) rewritten
from facts in its own description. It didn't merge in this form.

````markdown
## Summary
Payments whose challenge offers a passkey now try it first, without the verification sheet. If the passkey is cancelled or fails, the sheet opens so another method can be chosen. Sign-in passkeys are unchanged.

Supports acme/backend#9167 and [ABC-2853](<url>).

## Screenshots
<video>

## Changes
```mermaid
sequenceDiagram
  actor User
  participant App
  participant Backend
  User->>App: Continue
  App->>Backend: Submit transfer
  Backend-->>App: Challenge offers passkey
  App->>User: Passkey prompt (new)
  alt Passkey verified
    App->>Backend: Retry same transfer (new)
  else Cancelled or failed
    App->>User: Verification sheet
  end
```

The part to check is the stale-state handling: a dismissed sheet, an abandoned send or a replaced session must not complete the transfer.

https://<host>/<owner>/<repo>/blob/<commit>/<path>#L<start>-L<end>
````

The diagram replaces the bullets that described the flow. The permalink
replaces the bullet listing the guards. The test counts and the simulator
transcript are gone, because a video would carry the evidence.
