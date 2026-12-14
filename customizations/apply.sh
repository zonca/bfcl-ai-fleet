#!/bin/bash
# Apply the ai-fleet customizations to a pinned BFCL checkout
# (commit f7cf7359b7ac615a0b294831c5ba2bc95ee4a000).
#
# Usage: apply.sh /path/to/gorilla/berkeley-function-call-leaderboard
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="${1:?usage: apply.sh /path/to/berkeley-function-call-leaderboard}"
cd "$ROOT"
cp "$HERE/handlers/nrp.py" "$HERE/handlers/ollama_fc.py" bfcl_eval/model_handler/api_inference/
git apply "$HERE/model_config_and_supported_models.patch"
echo "Customizations applied."
echo "Now append the entries from $HERE/env.fleet.example to $ROOT/.env and fill in your keys."
