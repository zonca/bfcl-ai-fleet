#!/bin/bash
# Full BFCL V4 runs for the Mac mini Ollama models (github.com/zonca/bfcl-ai-fleet).
# Sequential: thinking-on first, then thinking-off.
#
# Resumable: `bfcl generate` skips entries that already have results (we do not
# pass --allow-overwrite), so re-running this script continues where a previous
# interrupted run stopped.
#
# Threads: 2. Measured on the Mac mini (Ollama 0.40.21, qwen4:35b-a3b-nvfp4):
# aggregate throughput is compute-bound (~60 tok/s) and does not increase with
# concurrency; 2 threads only keep the pipe full between requests.
set -u
BFCL=~/bfcl/venv/bin/bfcl
ROOT=~/bfcl/gorilla/berkeley-function-call-leaderboard
FIND_FAILED=~/bfcl/bfcl-ai-fleet/scripts/find_failed_ids.py
CATS=non_live,live,multi_turn,memory
THREADS=2
cd "$ROOT"

run_model () {
    local model="$1"
    echo "=== $(date -Is) generate $model"
    "$BFCL" generate --model "$model" --test-category "$CATS" --num-threads "$THREADS" || echo "!!! generate exited nonzero for $model"
    echo "=== $(date -Is) evaluate $model"
    "$BFCL" evaluate --model "$model" --test-category "$CATS"
    echo "=== $(date -Is) retry failed entries $model"
    if "$FIND_FAILED" "$ROOT" "$model"; then
        "$BFCL" generate --model "$model" --run-ids --allow-overwrite --num-threads "$THREADS"
        "$BFCL" evaluate --model "$model" --test-category "$CATS"
    else
        echo "no failed entries"
    fi
}

run_model macmini-qwen4-35b-a3b-nvfp4-FC
run_model macmini-qwen4-35b-a3b-nvfp4-nothink-FC
echo "=== $(date -Is) ALL MAC MINI RUNS DONE"
