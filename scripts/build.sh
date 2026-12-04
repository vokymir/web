#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3 scripts/validate_source.py
python3 scripts/validate_relationships.py
hugo --printPathWarnings --panicOnWarning --cleanDestinationDir "$@"
