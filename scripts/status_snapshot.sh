#!/bin/bash
# One-glance status for the ai-fleet BFCL runs (github.com/zonca/bfcl-ai-fleet):
# unit state, per-family result entry counts, failed entries, per-call latency,
# and the tail of every run log. Read-only; safe to run any time.
set -u
export XDG_RUNTIME_DIR=${XDG_RUNTIME_DIR:-/run/user/$(id -u)}
echo "== $(date '+%Y-%m-%d %H:%M:%S %Z')"
for u in bfcl-macmini2 bfcl-nrp-night2; do
  printf "%-18s %s\n" "$u:" "$(systemctl --user is-active "$u" 2>/dev/null || echo unknown)"
done
H="$HOME/bfcl/gorilla/berkeley-function-call-leaderboard"
python3 - "$H" <<'EOF'
import glob, json, os, statistics, sys, datetime
base = sys.argv[1]
MODELS = ["nrp-glm-5-FC", "nrp-deepseek-v4-flash-FC", "nrp-qwen3-FC",
          "nrp-qwen3-small-FC", "nrp-qwen4-35b-a3b-FC",
          "macmini-qwen4-35b-a3b-nvfp4-FC", "macmini-qwen4-35b-a3b-nvfp4-nothink-FC"]
def load(f):
    txt = open(f, errors="replace").read().strip()
    out = []
    if txt.startswith("["):
        try: out = json.loads(txt)
        except Exception: pass
    else:
        for line in txt.splitlines():
            line = line.strip()
            if line.startswith("{"):
                try: out.append(json.loads(line))
                except Exception: pass
    return out
for model in MODELS:
    rdir = os.path.join(base, "result", model)
    if not os.path.isdir(rdir): continue
    fams, lat, errs = {}, [], 0
    for f in glob.glob(os.path.join(rdir, "**", "*_result.json"), recursive=True):
        if "prereq" in os.path.basename(f): continue
        rel = os.path.relpath(f, rdir).split(os.sep)
        if rel[0] == "agentic":
            fam = "memory/" + rel[2] if len(rel) >= 4 else "memory"
        else:
            fam = rel[0]
        es = load(f)
        rec = fams.setdefault(fam, [0, ""])
        rec[0] += len(es)
        mt = datetime.datetime.fromtimestamp(os.path.getmtime(f)).strftime("%d %H:%M")
        if mt > rec[1]: rec[1] = mt
        for e in es:
            if not isinstance(e, dict): continue
            if "Error during inference" in str(e.get("result", "")): errs += 1
            stack = [e.get("latency")]
            while stack:
                v = stack.pop()
                if isinstance(v, (int, float)): lat.append(v)
                elif isinstance(v, list): stack.extend(v)
    lat.sort()
    lats = (f"{len(lat)} calls, mean {statistics.mean(lat):.1f}s, "
            f"p95 {lat[min(len(lat)-1, int(len(lat)*.95))]:.1f}s") if lat else "no calls yet"
    fs = " | ".join(f"{k}: {v[0]} ({v[1]})" for k, v in sorted(fams.items()))
    print(f"{model}\n  {fs}\n  errors: {errs} | latency: {lats}")
EOF
echo "== log tails:"
for f in "$HOME"/bfcl/logs/nrp_lane*.log \
         "$HOME"/bfcl/logs/nrp_night2_*.log \
         "$HOME"/bfcl/logs/macmini_run2_*.log; do
  [ -f "$f" ] || continue
  echo "-- $(basename "$f"):"
  tail -c 400 "$f" | tr '\r' '\n' | grep -v '^$' | tail -2
done
