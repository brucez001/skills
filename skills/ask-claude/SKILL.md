---
name: ask-claude
description: Use the normal local Claude Code CLI when asked to check its connection, open or resume a Claude terminal session, or delegate a question, review, or implementation to Claude.
---

# Work with local Claude Code

Run the `claude` executable on PATH from the trusted checkout for the task. Give Claude the goal, relevant files, constraints, and expected result. It starts with its own conversation. For parallel edits, give each writer its own worktree and include any uncommitted inputs the task depends on.

## Choose the model

Choose a Claude model for each task and pass it explicitly with `--model`. Honor a model the user names or an applicable project routing rule. Otherwise use the task's difficulty, ambiguity, and cost of a wrong answer to choose among the available models.

| When the task calls for | Starting choice |
| --- | --- |
| A connection check, a factual lookup, or a simple extraction | `haiku` |
| A well-scoped change, a code walkthrough, or a routine diff review | `sonnet` |
| Diagnosing a subtle bug, weighing architecture tradeoffs, or reviewing a consequential change | `opus` |
| Sustained reasoning across a difficult investigation or implementation where the extra usage is worthwhile | `fable` |

Use aliases so the CLI can resolve the current version. When availability is unclear, inspect the local `/model` picker and dismiss it. If your chosen model is unavailable, use the closest fit and mention the substitution. If the user required a specific model that is unavailable, report the failure and offer the closest alternative. Keep the choice scoped to the session. On a follow-up, reassess if the work has changed.

## Check the connection

For setup or troubleshooting, run `python3 <skill-dir>/scripts/check.py --model <model>`, substituting the skill directory and chosen model. Use the model being diagnosed for a model-specific failure. The [check](scripts/check.py) resolves the executable, prints its version, and sends a tiny tool-free request using the normal settings. A successful task response also establishes connectivity.

If the executable is missing, use the [Claude Code setup guide](https://code.claude.com/docs/en/setup). If the **live request** reports an authentication failure, have the user sign in with `claude auth login` on the same machine and profile, then retry. Treat `claude auth status` as diagnostic only. For other failures, report the CLI error. Preserve the user's launcher and settings while diagnosing the connection.

## Interactive terminal

Use this path for slash commands, installed skills and plugins, interactive permissions, or implementation that needs steering. In Codex:

1. Start `claude --model <model> --ax-screen-reader` with `exec_command`, the task's `workdir`, and `tty: true`. The screen-reader option makes the real terminal UI easier to read. Omit that option if the installed CLI lacks it. To rejoin a closed conversation use `--resume <claude-session-id>` in the same checkout.
2. Read the current screen. Use `write_stdin` with the returned **terminal session ID** for every interaction. Send a prompt or slash command followed by a carriage return (`\r`). Poll with empty input. Wait for Claude's answer or the actual dialog before sending another key. Answer permission prompts within the user's authorized scope.
3. Keep using the same terminal for follow-ups. For a user handoff, finish the current turn and use `/exit`. Capture Claude's printed resume command so the user can open the conversation in their own terminal. The **Claude session ID** in that command is distinct from the terminal tool's ID. On another host, use its equivalent persistent terminal controls if available.

For a session the user wants to watch or take over while it runs, use `claude --model <model> --bg` with the brief if the installed CLI supports it. Capture the returned ID. Either person or agent can open it with `claude attach <id>` in their terminal. Coordinate who is typing.

## Headless delegation

Use `claude -p` for a bounded question or review. This example uses Sonnet for a code walkthrough. Supply the selected model and the actual brief when running it in the target checkout.

```sh
claude -p --model sonnet --output-format json --tools 'Read,Glob,Grep' \
  --allowedTools 'Read,Glob,Grep' --strict-mcp-config \
  --disable-slash-commands --permission-prompts none <<'BRIEF'
Read AGENTS.md and the relevant files. Explain how the feature works and cite the source locations.
BRIEF
```

Use `--tools ''` for a brief that contains all needed information. For a follow-up, repeat the command with `--resume <session_id>` from that result. Resume that same ID interactively when the task needs terminal features.

Check both the exit code and the result object's `is_error` and `subtype` before relying on `result`. An authentication failure can carry `subtype: success`. For longer runs, keep polling the original process. Verify findings against the checkout and review any edits and tests before reporting back.
