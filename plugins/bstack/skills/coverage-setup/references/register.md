# Register guide

The plugin owns the runner. The project owns the data in `.agents/bstack/register/`. Use Python 3.9+ and Git. Set `tool` to the absolute path of `skills/coverage-setup/scripts/register.py` inside this plugin. Run from the project or pass `--project PATH` before the command. Linked worktrees share the main checkout ledger. Source text and watched inputs come from the selected checkout. Set up and freeze in main.

## Draft

```sh
python3 "$tool" init --owner "Project owner" --source json=requirements.json
python3 "$tool" inventory
python3 "$tool" check
python3 "$tool" render
python3 "$tool" review
python3 "$tool" affected src/report.py tests/report.py
```

`init` refuses an existing folder. Repeat `--source` or supply a complete `--plan draft.json`. A JSON source is a map such as `{"req:01":"A signed-out reader can save an offline copy."}`. Built-in formats include `features` for a Markdown table with one uppercase ID and label per row, `goals` for G-numbered sections with numbered bold criterion IDs, and `principles` for P-numbered sections. The goal reader includes paired W-number tables and F or R fixture rows. Compare parsed IDs against the originals before mapping. For other formats maintain a project adapter or a qualified JSON catalogue with source locators and authoritative clause text. Scope digests include the captured wording. Reconcile any catalogue drift first.

`register.json` holds `schema` 1, `owner`, `sources` (format and relative path pairs), `open` (unresolved decision strings), `rules` (governance ID to rationale), `commitments` and `checks`. Edit definitions here. `check` validates structure and history. Draft blockers are allowed. The `scopeBlockers` count covers definition gaps only. Use `review` for product verdicts. Drift after approval returns a nonzero check. `review` returns machine-readable planning gaps and decision details. `render` regenerates the Markdown view. Only review and rendering of frozen scopes inspect the watched evidence. `affected` is a read-only path filter.

Example entries in the two maps follow.

```json
{
  "commitments": {
    "CM-01": {
      "parent": "req:01", "refs": [], "stage": "first_working", "role": "entry",
      "assertion": "Open the exported report offline and match the three expected rows.",
      "checks": ["CK-01"], "lenses": ["portability"]
    }
  },
  "checks": {
    "CK-01": {
      "method": "browser", "procedure": "Export the sample, disconnect, reopen and compare each row.",
      "version": "1", "environment": "local-chrome", "input": "keyboard", "operator": "agent",
      "watch": ["src/report.py", "tests/report.py"], "repeats": 1,
      "control": "Remove a row from a disposable copy. The comparison must reject it."
    }
  }
}
```

- Choose a stable full parent and an assertion for each material clause. `refs` connects overlapping sources. `prin:`, `wf:` and `fix:` are context. Rules such as coverage policy never earn credit. Reuse CM IDs across methods and views. Give independent failure modes distinct IDs. Optional `requires` lists required CM IDs. Choose `lenses` for additional filters.
- Stages accumulate from `first_working` to `initial_product` to `long_term`. `entry` is required before a trial, `result` records actual trial outcomes, `guard` protects a standing invariant without contributing a vote and `public` adds an independent gate to the product prerequisites. Zero applicable public obligations means unmeasured. Define separate hosted and local checks. Overall counts distinct full parents including later work, omitting guards and inactive conditions. Lenses overlap and cannot be added.
- Defer with a later stage and `reason`. Define a temporary first-stage `subset` by naming the remainder and an exact pass assertion. Supply a full initial-product CM under the same parent and role with `replaces` listing the narrower ID. Also use replacements for genuinely superseded promises. Prior snapshots retain expired commitments. Record removal or exclusion as a reviewed disposition with rationale, never as a pass.
- `when` contains a named `trigger` and `active` set to true, false or null. Unknown blocks freeze. Review conditions against actual circumstances before relying on a decision. On activation update scope and obtain fresh approval. The tool cannot observe business events. For file-backed triggers, add `input` inside `when` with a safe relative path. A content change to this file invalidates the scope until reviewed. For guards, document the matched baseline, changes, comparison and reason if inapplicable.
- Add `fixtures` with qualified context IDs. Require every applicable matrix cell as a separate CK in `checks`. Specify procedures, equipment, starting state, repeat independence and judgement in advance. Watch narrow project-relative file or directory paths including fixtures, code, built output, scorer, configuration and pinned dependency records. Include external inputs through safe version files. Contents include untracked files. Avoid secrets, symlinks, evidence directories and broad roots. Unwatched changes do not invalidate evidence. Update the version when the method changes.
- `metric` names a numeric measurement and unit. Omit `limit` for baseline collection. A numeric limit is an inclusive upper bound per run. A null limit blocks that check pending approval. For other criteria specify the exact judgement in the procedure. Use `open` for unresolved scope, missing contracts or required owner choices.

## Approval and evidence

Keep each scope decision in a separate input file. Use `id` such as DC-01, ISO `date`, `owner` matching the plan, `authority` pointing to actual approval, `reason` including affected scope, `review` for expiry or reconsideration, `previous` equal to the current head (initially null) and `digest` from the reviewed draft. Inspect the full diff before approval. The tool records an attestation and cannot authenticate a person.

```sh
python3 "$tool" freeze decision.json
python3 "$tool" prepare CK-01 > receipt.json
# Complete the run and receipt before importing.
python3 "$tool" import receipt.json
python3 "$tool" review
```

Keep the prepared scope, procedure, revision, method, operator, input, environment and build. Fill a unique `id` such as EV-01, zoned ISO `timestamp`, unique `run`, actual `configuration` and safe nonempty `artifact` path relative to main. Confirm these attestations independently. Set `control` to `rejected` when the deliberately bad case was caught, `accepted` when missed, `skipped` when omitted, otherwise null. Each attempted result needs `cm`, `observation`, `outcome` (pass, partial, fail, inconclusive or aborted) and numeric `value` for measurements. Keep all runs, including failed or assisted trials. Check sample independence and reported observations before accepting evidence. No private content, credentials or raw service logs.

A product failure remains open. A passing retest on changed relevant inputs can cite failed EV IDs. Put both fields at the top level of the new receipt alongside `results`. For example, add `"corrects": ["EV-01"], "reason": "Fixed the missing-row filter and repeated the original case"`. A pass on identical inputs cannot clear a failure. Correct a faulty test or environment by changing its watched fixture or configuration and rerunning. Previous attempts remain visible. Review per-check issues even when enough independent passes exist. Evidence only carries across scopes when the assertion, procedure, linked text and inputs still match.

A single writer appends `evidence.jsonl`, preserves `snapshots/` and updates `anchor.json`. Keep the anchor and accepted history together in trusted versioned storage per project policy. The local checksum detects accidental edits or deletion. A coordinated rewrite or rollback of both needs independent history to detect. On interruption stop, reconcile the last accepted prefix and receipts with that history and confirm no writer is active before removing a leftover `.writer` directory. Never discard a failed attempt to repair reporting.
