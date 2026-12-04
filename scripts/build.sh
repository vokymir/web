#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3 scripts/validate_source.py
python3 scripts/validate_relationships.py
python3 scripts/validate_routes.py
hugo --printPathWarnings --panicOnWarning --cleanDestinationDir "$@"
