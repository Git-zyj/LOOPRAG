#!/usr/bin/env bash
#
# Collect the experiment results into per-benchmark CSV tables
# (README Section 6.6) and, optionally, regenerate the paper figures
# (README Section 7).
#
# Usage:
#   ./scripts/run_collect.sh [--datasets "polybench tsvc lore"] [--evaluate]
#
#   --evaluate  also execute evaluation.ipynb (writes figures_new/).
#
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

DATASETS=(polybench tsvc lore)
EVALUATE=0

while [[ $# -gt 0 ]]; do
    case "$1" in
        --datasets)  DATASETS=($2); shift 2 ;;
        --evaluate)  EVALUATE=1;    shift ;;
        -h|--help)   sed -n '2,18p' "$0"; exit 0 ;;
        *) echo "unknown option: $1" >&2; exit 1 ;;
    esac
done

for dataset in "${DATASETS[@]}"; do
    echo "=== collect_results.py -b $dataset ==="
    python3 collect_results.py -b "$dataset"
done

if [[ "$EVALUATE" -eq 1 ]]; then
    echo "=== executing evaluation.ipynb ==="
    jupyter nbconvert --to notebook --execute evaluation.ipynb --output evaluation_executed.ipynb
fi
