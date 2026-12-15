#!/bin/bash
# Evening resume of the NRP benchmark lanes (2026-12-15: relaunch at 19:00 PT
# after the daytime fair-use pause). Stops any previous runner first (so a
# re-run never double-launches), then starts a fresh transient unit.
# Resumable: bfcl generate skips entries that already have results, so the
# lanes continue where pause_nrp_daytime.sh stopped them.
set -u
export XDG_RUNTIME_DIR="/run/user/$(id -u)"
LOG="$HOME/bfcl/logs/nrp_night3_20261215.log"
systemctl --user stop bfcl-nrp-night2.service bfcl-nrp-night3.service
systemd-run --user --unit=bfcl-nrp-night3 /usr/bin/systemd-inhibit \
    --what=sleep --who="BFCL benchmark" \
    --why="NRP night-3 benchmark run pending" \
    bash -c "exec bash $HOME/bfcl/bfcl-ai-fleet/scripts/run_nrp_night2.sh >> $LOG 2>&1"
systemctl --user is-active bfcl-nrp-night3.service
