#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")/.."
snapshot=$(python3 tools/patchset.py generate "$@")
application=$(jq -er .path <<< "$snapshot")

cd "$application"
SKIP_INSTALL_SIMPLE_GIT_HOOKS=1 bun install --frozen-lockfile
printf 'Application checkout: %s\n' "$application"
