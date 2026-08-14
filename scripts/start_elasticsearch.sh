#!/usr/bin/env bash
#
# Start Elasticsearch 7.x in single-node mode for the LOOPRAG pipeline.
#
# The Docker image ships Elasticsearch 7.13.2 in /opt/elasticsearch and runs
# it as the dedicated 'es' user (Elasticsearch refuses to run as root). For a
# native install, point ES_HOME at the distribution directory.
#
# Usage:
#   ./scripts/start_elasticsearch.sh [heap_size]     # default heap: 4g
#
# Examples:
#   ./scripts/start_elasticsearch.sh                 # -Xms4g -Xmx4g
#   ES_HOME=/opt/elasticsearch-7.13.2 ./scripts/start_elasticsearch.sh 6g
#
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

ES_HOME="${ES_HOME:-/opt/elasticsearch}"
HEAP="${1:-4g}"

if [ ! -x "$ES_HOME/bin/elasticsearch" ]; then
    echo "ERROR: Elasticsearch not found at $ES_HOME" >&2
    echo "Set ES_HOME to the directory of your elasticsearch 7.x installation." >&2
    exit 1
fi

export ES_JAVA_OPTS="-Xms${HEAP} -Xmx${HEAP}"

echo "[elasticsearch] home=$ES_HOME heap=$HEAP mode=single-node"
if [ "$(id -u)" -eq 0 ] && id es >/dev/null 2>&1; then
    exec su -s /bin/bash es -c '"$ES_HOME/bin/elasticsearch" -Ediscovery.type=single-node'
fi
exec "$ES_HOME/bin/elasticsearch" -Ediscovery.type=single-node
