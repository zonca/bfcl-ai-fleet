#!/bin/bash
# Full BFCL V4 runs for the Mac mini Ollama models (github.com/zonca/bfcl-ai-fleet).
# Sequential: thinking-on first, then thinking-off.
#
# Categories run per family, fastest first (non_live -> live -> multi_turn ->
# memory), with an evaluation after each family, so the single-turn bulk lands
# early and per-family scores appear incrementally.
#
# Resumable: `bfcl generate` skips entries that already have results (we do not
# pass --allow-overwrite), so re-running this script continues where a previous
# interrupted run stopped.
#
# Threads: 2. Measured on the Mac mini (Ollama 0.40.21, qwen4:35b-a3b-nvfp4):
# aggregate throughput is compute-bound (~60 tok/s) and does not increase with
# concurrency; 2 threads only keep the pipe full between requests.
#
# Launch under the systemd user manager (a plain setsid/nohup from a tool shell
# does not survive the shell's cgroup cleanup on this machine):
#   systemd-run --user --unit=bfcl-macmini bash -c \
#     'exec bash ~/bfcl/bfcl-ai-fleet/scripts/run_macmini.sh >> ~/bfcl/logs/<name>.log 2>&1'
set -u
BFCL=~/bfcl/venv/bin/bfcl
ROOT=~/bfcl/gorilla/berkeley-function-call-leaderboard
FIND_FAILED=~/bfcl/bfcl-ai-fleet/scripts/find_failed_ids.py
THREADS=2
cd "$ROOT"

run_model () {
    local model="$1"
    for family in non_live live multi_turn memory; do
        echo "=== $(date -Is) generate $model -- $family"
        "$BFCL" generate --model "$model" --test-category "$family" --num-threads "$THREADS" || echo "!!! generate exited nonzero for $model ($family)"
        echo "=== $(date -Is) evaluate $model -- $family"
        "$BFCL" evaluate --model "$model" --test-category "$family"
    done
    echo "=== $(date -Is) retry failed entries $model"
    if "$FIND_FAILED" "$ROOT" "$model"; then
        "$BFCL" generate --model "$model" --run-ids --allow-overwrite --num-threads "$THREADS"
        "$BFCL" evaluate --model "$model" --test-category non_live,live,multi_turn,memory
    else
        echo "no failed entries"
    fi
}

run_model macmini-qwen4-35b-a3b-nvfp4-FC
run_model macmini-qwen4-35b-a3b-nvfp4-nothink-FC
echo "=== $(date -Is) ALL MAC MINI RUNS DONE"
