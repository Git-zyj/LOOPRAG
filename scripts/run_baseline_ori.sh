#!/usr/bin/env bash
#
# Original-time + checksum baselines.
# Replaces the old count_ori_all.py: runs count_oritime_and_checksum.py over
# every compiler x dataset combination and logs the output.
#
# Usage:
#   ./scripts/run_baseline_ori.sh [--compilers "icx polly"] \
#                                 [--datasets "polybench tsvc lore"] \
#                                 [--sleep 60]
#
#   --sleep N   seconds to wait between runs (60 was the behavior of the
#               original count_ori_all.py; use --sleep 0 to disable).
#
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

COMPILERS=(icx polly)
DATASETS=(polybench tsvc lore)
SLEEP=60

while [[ $# -gt 0 ]]; do
    case "$1" in
        --compilers) COMPILERS=($2); shift 2 ;;
        --datasets)  DATASETS=($2);  shift 2 ;;
        --sleep)     SLEEP="$2";      shift 2 ;;
        -h|--help)   sed -n '2,24p' "$0"; exit 0 ;;
        *) echo "unknown option: $1" >&2; exit 1 ;;
    esac
done

mkdir -p logs
LOG_FILE="logs/count_oritime_$(date +%Y%m%d_%H%M%S).log"
echo "log: $LOG_FILE"

{
    echo "start: $(date)"
    for compiler in "${COMPILERS[@]}"; do
        for dataset in "${DATASETS[@]}"; do
            echo
            echo "=== count_oritime_and_checksum.py -c $compiler -b $dataset ==="
            python3 count_oritime_and_checksum.py -c "$compiler" -b "$dataset"
            if [[ "$SLEEP" -gt 0 ]]; then
                echo "sleeping ${SLEEP}s before the next run..."
                sleep "$SLEEP"
            fi
        done
    done
    echo
    echo "done: $(date)"
} | tee "$LOG_FILE"
