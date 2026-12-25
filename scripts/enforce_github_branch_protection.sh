#!/usr/bin/env bash
set -euo pipefail

# Compatibility entry point for existing installations.
exec python3 "$(dirname "${BASH_SOURCE[0]}")/github_ruleset.py" "$@"
