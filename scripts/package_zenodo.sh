#!/usr/bin/env bash
#
# Package the git-ignored data into Zenodo-ready archives.
#
# The LOOPRAG repository intentionally does not track data in Git. Run this
# script (on Linux, from the repository root) to create the archives that are
# uploaded to Zenodo. Extract all archives at the repository root to restore
# the expected data layout.
#
# Requires only python3 (no external tools such as `zip`).
#
# Usage:
#   ./scripts/package_zenodo.sh [output_dir] [optional_full_logs_zip]
#
# Examples:
#   ./scripts/package_zenodo.sh dist
#   ./scripts/package_zenodo.sh dist /path/to/experiment_results_all_2507.zip
#
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PY="python3"
if ! command -v "$PY" >/dev/null 2>&1; then
    PY="python"
fi
exec "$PY" "$ROOT/scripts/package_data.py" "$@"
