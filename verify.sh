#!/bin/sh
set -eu
cd "$(dirname "$0")"
if [ -n "${TIDE_CA_BUNDLE:-}" ]; then
    export COMPOSE_FILE=compose.yaml:compose.ca.yaml
fi
docker compose up -d --build --wait --wait-timeout 180
docker compose exec -T app python -m scripts.verify
echo "Local lab ready on http://127.0.0.1:8126/"
