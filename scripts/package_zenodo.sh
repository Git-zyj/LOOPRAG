#!/usr/bin/env bash
#
# Package the git-ignored data into Zenodo-ready archives.
#
# The LOOPRAG repository intentionally does not track data in Git. Run this
# script (on Linux, from the repository root) to create the archives that are
# uploaded to Zenodo. Extract all archives at the repository root to restore
# the expected data layout.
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
cd "$ROOT"

OUT="${1:-dist}"
FULL_LOGS="${2:-}"
DATE="$(date +%Y%m%d)"
mkdir -p "$OUT"

echo "[zenodo] packaging data (this may take a few minutes)..."

# 1) benchmark source trees (small)
zip -rq "$OUT/looprag_benchmarks_${DATE}.zip" polybench tsvc lore

# 2) retrieval corpora and query sets (large: ~730 MB uncompressed)
zip -rq "$OUT/looprag_corpora_${DATE}.zip" data/raw_data

# 3) auxiliary results: elemwise references, pluto codes, retrieval caches,
#    baselines, collected tables, re-measured timings, raw experiment logs,
#    one example reference result, and pre-generated figures
zip -rq "$OUT/looprag_results_${DATE}.zip" \
    data/elemwise data/pluto_code data/rag_result data/reference_results \
    ori_result pluto_result compare_results evaluation_results \
    experiment_logs figures_new

# 4) optional: complete raw paper runs (July 2025) for the feedback analysis
if [ -n "$FULL_LOGS" ] && [ -f "$FULL_LOGS" ]; then
    mkdir -p "$OUT/optional_raw_paper_results"
    cp "$FULL_LOGS" "$OUT/optional_raw_paper_results/"
    echo "[zenodo] included complete raw paper logs: $FULL_LOGS"
fi

# 5) checksums
(cd "$OUT" && sha256sum *.zip > SHA256SUMS)

echo "[zenodo] done. Upload the following files to Zenodo:"
ls -lh "$OUT"
echo
echo "Extract all *.zip archives at the LOOPRAG repository root, then run:"
echo "  python scripts/check_data.py   # optional layout verification"
