#!/usr/bin/env bash
#
# Full reproduction pipeline (README Section 6), run from the repository root:
#
#   ./scripts/run_all.sh [--skip check,index] [--only looprag] \
#                        [--rerag] [--exec-id-list "[0,1,2]"] \
#                        [--check-method checksum] [--sleep 0]
#
# Stages (in order):
#   check  -> python scripts/check_data.py (verify the extracted data)
#   index  -> build the Elasticsearch indexes (requires ES; skip if using --rerag)
#   baseline_ori      -> original time + checksum baselines (icx/polly x 3 datasets)
#   baseline_pluto    -> PLuTo baselines
#   baseline_checkelem-> element-wise checking references
#   looprag           -> main LOOPRAG experiments (7 configs x 3 datasets)
#   collect           -> collect_results.py tables
#   figures           -> execute evaluation.ipynb (paper figures/tables)
#
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

STAGES=(check index baseline_ori baseline_pluto baseline_checkelem looprag collect figures)
SKIP=()
ONLY=""

SLEEP=60
RERAG=0
EXEC_ID_LIST="[]"
CHECK_METHOD="both"

while [[ $# -gt 0 ]]; do
    case "$1" in
        --skip)          SKIP=($2);      shift 2 ;;
        --only)          ONLY="$2";      shift 2 ;;
        --sleep)         SLEEP="$2";     shift 2 ;;
        --rerag)         RERAG=1;        shift ;;
        --exec-id-list)  EXEC_ID_LIST="$2"; shift 2 ;;
        --check-method)  CHECK_METHOD="$2"; shift 2 ;;
        -h|--help)       sed -n '2,32p' "$0"; exit 0 ;;
        *) echo "unknown option: $1" >&2; exit 1 ;;
    esac
done

run_stage() {
    local name="$1"
    if [[ -n "$ONLY" && "$ONLY" != "$name" ]]; then
        return
    fi
    if [[ " ${SKIP[*]} " == *" $name "* ]]; then
        echo "[run_all] skipping stage: $name"
        return
    fi
    echo
    echo "########################## STAGE: $name ##########################"
    case "$name" in
        check) python3 scripts/check_data.py ;;
        index) bash scripts/run_index.sh ;;
        baseline_ori)
            bash scripts/run_baseline_ori.sh --sleep "$SLEEP" ;;
        baseline_pluto)
            bash scripts/run_baseline_pluto.sh ;;
        baseline_checkelem)
            bash scripts/run_baseline_checkelem.sh ;;
        looprag)
            declare -a FLAGS=()
            [[ "$RERAG" -eq 1 ]] && FLAGS+=(--rerag)
            FLAGS+=(--exec-id-list "$EXEC_ID_LIST" --check-method "$CHECK_METHOD")
            bash scripts/run_looprag_experiments.sh "${FLAGS[@]}" ;;
        collect)
            bash scripts/run_collect.sh ;;
        figures)
            bash scripts/run_collect.sh --evaluate ;;
    esac
}

for stage in "${STAGES[@]}"; do
    run_stage "$stage"
done

echo
echo "all stages finished"
