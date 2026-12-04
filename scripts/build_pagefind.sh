#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if ! command -v npx >/dev/null 2>&1; then
  echo "npx not found; skipping Pagefind (install Node/npm to generate search index)" >&2
  exit 0
fi
# Pin pagefind version for reproducibility.
npx --yes pagefind@1.3.0 --site public --glob "**/*.html"
