#!/bin/bash
# Daytime pause of the NRP benchmark lanes (Andrea's fair-use courtesy call,
# 2026-12-15: NRP idle 09:00-19:00 PT). Stops whichever NRP runner unit is
# active. The runner scripts are resumable (bfcl generate skips entries that
# already have results), so resume_nrp_evening.sh continues exactly where
# this stopped. The Mac mini unit is deliberately not touched.
set -u
export XDG_RUNTIME_DIR="/run/user/$(id -u)"
systemctl --user stop bfcl-nrp-night2.service bfcl-nrp-night3.service
systemctl --user is-active bfcl-nrp-night2.service bfcl-nrp-night3.service || true
