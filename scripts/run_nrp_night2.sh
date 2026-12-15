#!/bin/bash
# Night-2 parallel NRP runs (github.com/zonca/bfcl-ai-fleet), 2026-12-14/15.
#
# Why this replaced run_nrp_overnight.sh mid-run: the sequential plan could
# not deliver. With all four families in one command the harness runs the
# memory family first, and glm-5's memory-prereq entries alone cost ~11
# min/entry at its documented 2-request cap, so glm-5 was on pace for weeks
# and the other models would never start. This version:
#   - runs one family per generate command, fastest first
#     (non_live -> live -> multi_turn -> memory), evaluate after each, so
#     complete families and their scores land incrementally;
#   - runs three lanes in parallel, each within the NRP fair-use
#     per-model concurrency caps (docs, 2026-12-10):
#       glm-5: 2 | qwen3-small: 8 | qwen3, deepseek-v4-flash: up to 16
#     We use deepseek 12 / qwen3 8 because the gateway's 48,000
#     output-tokens/min per-model cap binds first for thinking models;
#     qwen4-35b-a3b is unlisted in the docs, keep the conservative 4.
#   - lane A (glm-5) is expected to finish only the single-turn families
#     overnight; multi_turn (~20 h at 2 threads) continues into the next day.
#
# Resumable: bfcl generate skips entries that already have results.
# Retry passes serialize on flock: find_failed_ids.py writes the shared
# test_case_ids_to_generate.json at the harness root, so two lanes must
# never regenerate at the same time.
#
# Launch under the systemd user manager (a plain setsid/nohup from a tool
# shell does not survive the shell's cgroup cleanup on this machine):
#   systemd-run --user --unit=bfcl-nrp-night2 systemd-inhibit \
#     --what=sleep --who="BFCL benchmark" \
#     --why="NRP night-2 parallel benchmark run pending" \
#     bash ~/bfcl/bfcl-ai-fleet/scripts/run_nrp_night2.sh \
#     >> ~/bfcl/logs/nrp_night2_20261214.log 2>&1
set -u
BFCL=~/bfcl/venv/bin/bfcl
ROOT=~/bfcl/gorilla/berkeley-function-call-leaderboard
FIND_FAILED=~/bfcl/bfcl-ai-fleet/scripts/find_failed_ids.py
LOCK=~/bfcl/logs/retry.lock
LOGDIR=~/bfcl/logs
cd "$ROOT"

run_family () {
    local model="$1" threads="$2" family="$3"
    echo "=== $(date -Is) generate $model -- $family (threads=$threads)"
    "$BFCL" generate --model "$model" --test-category "$family" --num-threads "$threads" \
        || echo "!!! generate exited nonzero for $model ($family)"
    echo "=== $(date -Is) evaluate $model -- $family"
    "$BFCL" evaluate --model "$model" --test-category "$family"
}

retry_model () {
    # Serialized across lanes: writes + consumes the shared
    # test_case_ids_to_generate.json.
    local model="$1" threads="$2"
    echo "=== $(date -Is) retry failed entries $model"
    flock "$LOCK" bash -c "
        if '$FIND_FAILED' '$ROOT' '$model'; then
            '$BFCL' generate --model '$model' --run-ids --allow-overwrite --num-threads '$threads'
            '$BFCL' evaluate --model '$model' --test-category non_live,live,multi_turn,memory
        else
            echo 'no failed entries'
        fi"
}

lane () {  # lane <logfile> <model:threads> [<model:threads>...]
    local log="$1"; shift
    local mt model threads family
    for mt in "$@"; do
        model="${mt%%:*}"
        threads="${mt##*:}"
        for family in non_live live multi_turn memory; do
            run_family "$model" "$threads" "$family"
        done >> "$log" 2>&1
        retry_model "$model" "$threads" >> "$log" 2>&1
    done
    echo "=== $(date -Is) LANE DONE" >> "$log"
}

lane "$LOGDIR/nrp_laneA_glm5.log"             nrp-glm-5-FC:2 &
lane "$LOGDIR/nrp_laneB_deepseek_qwen3.log"   nrp-deepseek-v4-flash-FC:12 nrp-qwen3-FC:8 &
lane "$LOGDIR/nrp_laneC_small_qwen4.log"      nrp-qwen3-small-FC:8 nrp-qwen4-35b-a3b-FC:4 &
wait
echo "=== $(date -Is) ALL NRP NIGHT-2 LANES DONE"
