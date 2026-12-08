#!/usr/bin/env bash
# Reinstall this repo's plugins into every local Codex profile that has them,
# then confirm each reached the version in its manifest.
set -euo pipefail

repo="$(cd "$(dirname "$0")/.." && pwd)"
marketplace=agent-plugins
homes=("${JARVIS_CODEX_HOME:-$HOME/.config/jarvis/codex}" "${MAIN_CODEX_HOME:-$HOME/.codex}")

if [ -n "$(git -C "$repo" rev-list '@{u}..HEAD')" ]; then
  echo "Push first: the main Codex profile installs from GitHub." >&2
  exit 1
fi

json() { python3 -c "import json,sys; print($1)" "$2"; }
plugins=$(json '" ".join(p["name"] for p in json.load(open(sys.argv[1]))["plugins"])' "$repo/.agents/plugins/marketplace.json")

status=0
for home in "${homes[@]}"; do
  [ -d "$home" ] || continue
  # Only a Git marketplace can be upgraded; a local one reads the checkout directly.
  if grep -A2 "^\[marketplaces\.$marketplace\]" "$home/config.toml" | grep -q 'source_type = "git"'; then
    CODEX_HOME="$home" codex plugin marketplace upgrade "$marketplace" >/dev/null
  fi
  for plugin in $plugins; do
    cache="$home/plugins/cache/$marketplace/$plugin"
    [ -d "$cache" ] || continue
    version=$(json 'json.load(open(sys.argv[1]))["version"]' "$repo/plugins/$plugin/.codex-plugin/plugin.json")
    CODEX_HOME="$home" codex plugin add "$plugin@$marketplace" >/dev/null
    if [ -d "$cache/$version" ]; then
      echo "$home: $plugin $version"
    else
      echo "$home: $plugin did not reach $version" >&2
      status=1
    fi
  done
done
exit "$status"
