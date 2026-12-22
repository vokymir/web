#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
# --printPathWarnings belongs in build.sh: on a hugo server config reload,
# Hugo counts every output path twice and --panicOnWarning would kill the server.
exec hugo server --panicOnWarning "$@"
