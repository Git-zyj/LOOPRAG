#!/usr/bin/env bash
#
# Main LOOPRAG experiments (README Section 6.4): the paper configurations
# (K = 7) for every dataset.
#
# Usage:
#   ./scripts/run_looprag_experiments.sh [--datasets "polybench tsvc lore"] \
#                                        [--rerag] [--exec-id-list "[]"] \
#                                        [--check-method both]
#
#   --rerag             reuse retrieval results cached in data/rag_result/
#                       (skips Elasticsearch).
#   --exec-id-list      JSON list of benchmark ids; default [] runs all.
#   --check-method      both (default) | checksum | checkelem
#
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

DATASETS=(polybench tsvc lore)
RERAG=0
EXEC_ID_LIST="[]"
CHECK_METHOD="both"

while [[ $# -gt 0 ]]; do
    case "$1" in
        --datasets)     DATASETS=($2);   shift 2 ;;
        --rerag)        RERAG=1;         shift ;;
        --exec-id-list) EXEC_ID_LIST="$2"; shift 2 ;;
        --check-method) CHECK_METHOD="$2"; shift 2 ;;
        -h|--help)      sed -n '2,22p' "$0"; exit 0 ;;
        *) echo "unknown option: $1" >&2; exit 1 ;;
    esac
done

declare -a EXTRA=()
[[ "$RERAG" -eq 1 ]] && EXTRA+=(--rerag)
EXTRA+=(--exec_id_list "$EXEC_ID_LIST" --check_method "$CHECK_METHOD")

for dataset in "${DATASETS[@]}"; do
    echo
    echo "==================== dataset: $dataset ===================="

    # Main setting: LAScore + looprag corpus + DeepSeek-V3
    echo "--- main: LAScore / looprag / deepseek-v3 ---"
    python3 LOOPRAG.py --benchmark "$dataset" --use_rag \
        --scoring LAScore --reranking serial --llm deepseek-v3 --index_name looprag "${EXTRA[@]}"

    # Main setting with GPT-4
    echo "--- main: LAScore / looprag / gpt-4o ---"
    python3 LOOPRAG.py --benchmark "$dataset" --use_rag \
        --scoring LAScore --reranking serial --llm gpt-4o --index_name looprag "${EXTRA[@]}"

    # No-retrieval baselines
    echo "--- no retrieval: deepseek-v3 ---"
    python3 LOOPRAG.py --benchmark "$dataset" --llm deepseek-v3 "${EXTRA[@]}"
    echo "--- no retrieval: gpt-4o ---"
    python3 LOOPRAG.py --benchmark "$dataset" --llm gpt-4o "${EXTRA[@]}"

    # Retrieval ablations (paper Table 6)
    echo "--- ablation: bm25 / looprag / deepseek-v3 ---"
    python3 LOOPRAG.py --benchmark "$dataset" --use_rag \
        --scoring bm25 --reranking serial --llm deepseek-v3 --index_name looprag "${EXTRA[@]}"
    echo "--- ablation: weight / looprag / deepseek-v3 ---"
    python3 LOOPRAG.py --benchmark "$dataset" --use_rag \
        --scoring weight --reranking serial --llm deepseek-v3 --index_name looprag "${EXTRA[@]}"

    # Corpus ablation (paper Table 5): COLA-Gen corpus
    echo "--- ablation: LAScore / colagen / deepseek-v3 ---"
    python3 LOOPRAG.py --benchmark "$dataset" --use_rag \
        --scoring LAScore --reranking serial --llm deepseek-v3 --index_name colagen "${EXTRA[@]}"
done
