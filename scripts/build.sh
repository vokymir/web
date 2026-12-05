#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3 scripts/validate_source.py
python3 scripts/validate_relationships.py
python3 scripts/fetch_wasm.py
python3 scripts/validate_routes.py
hugo --printPathWarnings --panicOnWarning --cleanDestinationDir "$@"
python3 scripts/validate_output.py
python3 scripts/report_translations.py
./scripts/build_pagefind.sh
python3 scripts/validate_output.py
