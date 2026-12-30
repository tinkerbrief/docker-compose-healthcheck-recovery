#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
command -v docker
command -v python3
python3 -c 'import sys; assert sys.version_info >= (3, 10), "Python 3.10+ required"'
test -z "${DOCKER_HOST:-}${DOCKER_CONTEXT:-}" || { echo "Refusing overridden Docker endpoint"; exit 1; }
docker context inspect --format '{{json .Endpoints.docker.Host}}'
docker version --format '{{.Server.Version}}'
docker compose version
docker compose -f compose.yaml config --quiet
python3 -m unittest discover -s tests -v
echo "Preflight only; no containers launched."
