#!/usr/bin/env bash
#
# Element-wise checking references (README Section 6.3). Only needed if
# experiment_results/<benchmark>/elem_results/ is missing.
#
# Usage:
#   ./scripts/run_baseline_checkelem.sh [--datasets "polybench tsvc lore"]
#
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

DATASETS=(polybench tsvc lore)

while [[ $# -gt 0 ]]; do
    case "$1" in
        --datasets) DATASETS=($2); shift 2 ;;
        -h|--help)  sed -n '2,14p' "$0"; exit 0 ;;
        *) echo "unknown option: $1" >&2; exit 1 ;;
    esac
done

for dataset in "${DATASETS[@]}"; do
    echo "=== count_checkelem.py -b $dataset ==="
    python3 count_checkelem.py -b "$dataset"
done
