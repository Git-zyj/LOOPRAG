#!/usr/bin/env bash
#
# Build the Elasticsearch retrieval indexes (README Section 6.2).
# Requires a running Elasticsearch at http://localhost:9200.
#
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

echo "=== index: looprag (looprag_135364.json) ==="
python3 insert_esdata.py \
    --file_path ./data/raw_data/looprag_135364.json \
    --index_name looprag \
    --mapping_file ./settings/mappings/mapping8.json

echo "=== index: colagen (colagen_135364.json) ==="
python3 insert_esdata.py \
    --file_path ./data/raw_data/colagen_135364.json \
    --index_name colagen \
    --mapping_file ./settings/mappings/mapping8.json
