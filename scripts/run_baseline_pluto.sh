#!/usr/bin/env bash
#
# PLuTo baseline timings for all datasets (README Section 6.3).
#
# Usage:
#   ./scripts/run_baseline_pluto.sh [--datasets "polybench tsvc lore"] \
#                                   [--compilers "gcc-15"]
#
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

DATASETS=(polybench tsvc lore)
COMPILERS=(gcc-15)

while [[ $# -gt 0 ]]; do
    case "$1" in
        --datasets)  DATASETS=($2);  shift 2 ;;
        --compilers) COMPILERS=($2); shift 2 ;;
        -h|--help)   sed -n '2,16p' "$0"; exit 0 ;;
        *) echo "unknown option: $1" >&2; exit 1 ;;
    esac
done

for dataset in "${DATASETS[@]}"; do
    for compiler in "${COMPILERS[@]}"; do
        echo "=== count_plutotime.py -b $dataset -c $compiler ==="
        python3 count_plutotime.py -b "$dataset" -c "$compiler"
    done
done
