# bstack in Claude Code

bstack skills use Codex names. In Claude Code, read this file once per session, then map each Codex name with the tables below. `<bstack>` is the folder that holds `skills/` and `docs/`. If a Codex field has no row, drop it and say so. Never pass a field or value the tool schema rejects.

## Tools

| Codex | Claude Code |
| --- | --- |
| `spawn_agent` | `Agent` with `subagent_type: "general-purpose"` |
| A read-only subagent | `subagent_type: "Explore"`. It keeps `Bash`, so the brief also says "do not edit files", and you check `git status` afterward. |
| `fork_turns: "none"` | Omit. A Claude Code subagent always starts without the chat's history, so the brief must stand alone either way. |
| `followup_task` or `send_message` to an earlier agent | Spawn a new agent and paste the earlier result into its brief. |
| A subagent in its own worktree | `isolation: "worktree"`, and name the branch or commit it checks out. When the skill builds the worktree itself, as **review** does, pass its path in the brief and leave `isolation` unset. |
| `request_user_input`, or asking the user a question | `AskUserQuestion`. In `-p` mode it is absent, so ask in plain text. |
| The todo list | `TodoWrite` if the session offers it. Otherwise keep the list in your reply and update it at each phase. |
| Invoking a skill by name, `$bstack:<name>` | `Read` `<bstack>/skills/<name>/SKILL.md` and follow it. When you tell the user to type it, write `/bstack:<name>`. |
| The **skill-creator** skill | Claude Code's own skill-authoring guidance if the session has it. Otherwise write the `SKILL.md` by hand and run `claude plugin validate`. |
| Computer Use, or the in-app browser | A browser or device tool the session has, such as a Playwright MCP server. Without one, the check is owed. |

## Models

| Codex | Claude Code |
| --- | --- |
| The model routing in `AGENTS.md` | The same routing in `CLAUDE.md`. When the project keeps it in `AGENTS.md`, `CLAUDE.md` can import it with a line `@AGENTS.md`. |
| A Claude model, such as `claude-opus-5-5` | `model: "opus"`. `model` takes only `opus`, `sonnet`, `haiku`, `fable`. |
| `reasoning_effort: "<level>"` | `effort: "<level>"` |
| A GPT model, such as a review seat | Claude Code subagents run Claude models only. When the `codex` CLI is installed, run the seat as `codex exec -C <worktree> -s workspace-write -m <model> "<brief>"`, with `CODEX_HOME` set to the Codex profile that has the model (Bruce's Jarvis profile is `~/.config/jarvis/codex`). Otherwise run it on a Claude model and report the missing vendor in the reply. |
| No routing for a role | Omit `model`. |

## Paths

| Codex | Claude Code |
| --- | --- |
| `.agents/skills/`, `~/.agents/skills/` | `.claude/skills/`, `~/.claude/skills/` |
| `$CODEX_HOME`, `.codex-plugin/plugin.json` | `~/.claude/`, `.claude-plugin/plugin.json` |
| `AGENTS.md` | `CLAUDE.md`, or `AGENTS.md` when no `CLAUDE.md` exists |

Both hosts share `.agents/bstack/` (project file, principles, goals, research and optional milestone register) and `.agents/memory/` in the main checkout.
