#!/usr/bin/env bash
# Fails if any plugin's plugin.json version diverges from its entry in
# .claude-plugin/marketplace.json. Run from the repo root.
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
MARKETPLACE_JSON="$REPO_ROOT/.claude-plugin/marketplace.json"
status=0

for plugin_json in "$REPO_ROOT"/plugins/*/.claude-plugin/plugin.json; do
    [ -f "$plugin_json" ] || continue

    name="$(python3 -c "import json,sys; print(json.load(open(sys.argv[1]))['name'])" "$plugin_json")"
    plugin_version="$(python3 -c "import json,sys; print(json.load(open(sys.argv[1]))['version'])" "$plugin_json")"
    marketplace_version="$(python3 -c "
import json, sys
data = json.load(open(sys.argv[1]))
name = sys.argv[2]
for p in data.get('plugins', []):
    if p.get('name') == name:
        print(p.get('version', ''))
        break
else:
    print('')
" "$MARKETPLACE_JSON" "$name")"

    if [ -z "$marketplace_version" ]; then
        echo "check_version_sync: plugin '$name' has no entry in marketplace.json" >&2
        status=1
        continue
    fi

    if [ "$plugin_version" != "$marketplace_version" ]; then
        echo "check_version_sync: version mismatch for '$name': plugin.json=$plugin_version marketplace.json=$marketplace_version" >&2
        status=1
    fi
done

exit "$status"
