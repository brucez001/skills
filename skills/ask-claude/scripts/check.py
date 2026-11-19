"""Check the normal local Claude Code executable and its live model connection."""

import argparse
import json
import shutil
import subprocess
import sys


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", help="Claude model alias or ID to check")
    args = parser.parse_args(argv)
    claude = shutil.which("claude")
    if not claude:
        sys.exit("Claude Code is missing from PATH. See https://code.claude.com/docs/en/setup")

    try:
        version = subprocess.check_output([claude, "--version"], text=True, timeout=15)
        print(f"{version.strip()} at {claude}", flush=True)
        command = [claude, "-p", "--output-format", "json", "--tools", "",
                   "--strict-mcp-config", "--disable-slash-commands",
                   "--permission-prompts", "none", "--no-session-persistence"]
        if args.model:
            command.extend(["--model", args.model])
        response = subprocess.run(
            command,
            input="Reply with just OK.", capture_output=True, text=True, timeout=60,
        )
    except (OSError, subprocess.SubprocessError) as error:
        sys.exit(f"Could not complete the Claude Code connection check: {error}")

    try:
        reply = json.loads(response.stdout)
    except ValueError:
        sys.exit(response.stderr.strip() or response.stdout.strip() or "Claude returned no JSON result.")
    if not isinstance(reply, dict) or reply.get("type") != "result":
        sys.exit("Claude returned an unexpected result format.")
    if reply.get("is_error") is not False or reply.get("subtype") != "success":
        sys.exit(reply.get("result") or response.stderr.strip() or "Claude's live request failed.")
    if response.returncode:
        sys.exit(response.stderr.strip() or f"Claude exited with status {response.returncode}.")
    if not isinstance(reply.get("result"), str) or not reply["result"].strip():
        sys.exit("Claude returned an empty reply.")
    print("Connected. Claude answered the tool-free request.")


if __name__ == "__main__":
    main()
