# Converting c-stack project files

Use this when `.agents/c-stack/project.json` or `.agents/c-stack/verification.md` exists. Convert them instead of starting from the repository alone, then still check the result against the scripts, because the old files can lag.

Read both files. Write the project file by these rules. Do not delete or edit the old files. Tell Bruce they can be retired once the new file is accepted, except files a project skill still reads. `cantor-review` reads `.agents/c-stack/roles.json` and c-stack's comment-review and test-review skills, so those stay until it no longer does.

| In the old files | Goes to |
| --- | --- |
| `instructions` in `project.json` | Read first. Skip `AGENTS.md` and any memory file, since memory has its own read rule. |
| `verification` entries | One Verification map row each. `id` becomes Check, `entry_point` becomes Command, `proof_kind` carries over when it is one of the template's kinds, and the first clause of `description` becomes Required when. |
| The change-area table in `verification.md` | Rows or "Required when" text for the rows above. Point at the file for the detail. Do not copy its cells. |
| `policy` | Delivery, in one line per limit. Name the doc it cites, such as a release process file. |
| `domain_skill_roots` and skills named in `verification.md` | Review and Pull requests when a skill is named `*review*` or `*pr*`. Other skills stay where they are, listed in Read first only when a task would need them. |
| Review requests section of `verification.md` | Review, as one line pointing at the file and naming the project review skill. |
| `artifacts.root` | Records. |
| `runtimes`, `review_adapters` | Dropped. Model routing comes from the host's instructions, and `review` seats its own reviewers. |

Prose sections of `verification.md` that hold procedures or known gaps are not converted. Add the path to Read first, and say in the report that the file keeps that content until Bruce moves it into a doc the project owns.

An `entry_point` with placeholders such as `<filter>` is copied as written. A row whose command no longer exists in the scripts is dropped and named in the report.
