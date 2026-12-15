# Overnight babysit — BFCL ai-fleet runs (night of 2026-12-14/15)

You are waking up on a timer while Andrea sleeps. Reply in English, keep it
short, do not start anything beyond this brief, and never print or commit
`NRP_API_KEY`. Andrea asked for "all the results polished and on the blog
post by morning" and "do not get stuck": keep the pipeline moving, and if
something breaks, write it to `notes/run-log.md`, work around it, and carry
on with the rest.

## What is running

systemd user units (tool shells need `export XDG_RUNTIME_DIR=/run/user/$(id -u)`):

- `bfcl-macmini` — Mac mini run: thinking-ON first, then thinking-OFF, each
  family non_live -> live -> multi_turn -> memory with an evaluate after
  each, retry pass at model end. Log: `~/bfcl/logs/macmini_run2_20261214.log`.
- `bfcl-nrp-night2` — three parallel NRP lanes
  (`scripts/run_nrp_night2.sh`), each within the NRP fair-use per-model caps:
  - lane A: glm-5 @ 2 threads (documented cap; will NOT finish tonight —
    expected, it continues all day)
  - lane B: deepseek-v4-flash @ 12, then qwen3 @ 8
  - lane C: qwen3-small @ 8, then qwen4-35b-a3b @ 4 (unlisted cap)
  - logs: `~/bfcl/logs/nrp_laneA_glm5.log`, `nrp_laneB_deepseek_qwen3.log`,
    `nrp_laneC_small_qwen4.log`

Expected by ~07:00 PT: deepseek-v4-flash and qwen3-small COMPLETE (all four
families, full core overall); glm-5 with non_live + live complete and
multi_turn partial; qwen3 and qwen4-35b-a3b with the single-turn families
done or close; macmini thinking-ON with non_live + live + multi_turn
complete, memory starting. Anything better is a bonus.

## Every wake-up

1. Run `bash ~/bfcl/bfcl-ai-fleet/scripts/status_snapshot.sh` and read it.
2. If a unit is not active, restart it (both scripts are resumable —
   generate skips entries that already have results). Use a fresh unit name
   if the old one still exists in a failed state (`systemctl --user
   reset-failed <unit>` first, or name the new one with a suffix):
   ```bash
   systemd-run --user --unit=bfcl-nrp-night2b systemd-inhibit --what=sleep \
     --who="BFCL benchmark" --why="NRP night-2 parallel benchmark run pending" \
     bash /home/zonca/bfcl/bfcl-ai-fleet/scripts/run_nrp_night2.sh \
     >> /home/zonca/bfcl/logs/nrp_night2_restart.log 2>&1
   # macmini equivalent: --unit=bfcl-macmini2, script run_macmini.sh,
   #   log ~/bfcl/logs/macmini_run3_<date>.log
   ```
3. If a family completed since the last wake-up (new score files, or a new
   `=== evaluate` marker in a lane log):
   a. Run the analysis (the ONLY metric to quote is the CORE overall this
      prints; never the harness's own "Overall Acc" for our models — it
      counts the missing web_search as zero):
      ```bash
      ~/bfcl/venv/bin/python ~/bfcl/bfcl-ai-fleet/scripts/analyze_results.py \
        ~/bfcl/gorilla/berkeley-function-call-leaderboard \
        ~/bfcl/bfcl-ai-fleet/results/official_snapshot_2026-04-12 \
        ~/bfcl/bfcl-ai-fleet/results/our_runs
      ```
   b. Sync the score files of any model with new scores into the repo,
      then commit and push:
      ```bash
      for m in <models with new scores>; do
        rsync -a --exclude='*prereq*' \
          ~/bfcl/gorilla/berkeley-function-call-leaderboard/score/$m/ \
          ~/bfcl/bfcl-ai-fleet/results/our_runs/scores/$m/
      done
      cd ~/bfcl/bfcl-ai-fleet && git add -A results/our_runs && \
        git commit -m "Results: <what landed>" && git push
      ```
   c. Update the blog post (below).
4. Reply with 2-4 lines: what completed since the last wake-up, what is
   running, anything broken and what you did about it.

## Blog post updates

- File: `/tmp/opencode/zonca.dev/posts/2026-12-14-bfcl-ai-fleet.md`
  (repo `/tmp/opencode/zonca.dev`, branch `post/bfcl-ai-fleet-benchmark`,
  draft PR [zonca/zonca.dev#184 "Post draft: Ranking my own AI fleet with
  the Berkeley Function Calling Benchmark"](https://github.com/zonca/zonca.dev/pull/184).
  Pushing the branch updates the PR. Keep `draft: true`.)
- Replace the `*Run in progress.*` placeholders section by section as data
  lands. Keep an honest status line under Results saying which runs are
  still going. Numbers and tables first; prose polish only on the last
  wake-up of the night (~06:45): tighten the Takeaways, make sure every
  number matches
  `results/our_runs/core_overall.md`, and fix the Results intro line.
- Commit and push after each update:
  `cd /tmp/opencode/zonca.dev && git add -A && git commit -m "Post: <change>" && git push`

## Rules and gotchas

- glm-5 is the model serving this very agent: while lane A runs, your own
  turns may be slow. Expected, not an outage.
- The stale score files left by the 13:29 smoke test were deleted on the
  night of 12-14 (a 1-entry score file made a family look "complete", e.g.
  a fake multi-turn 100% for glm-5). Rule: a family's numbers are real only
  after the `=== evaluate` marker for that family appears in its lane (or
  the macmini) log; before that, treat any score file as partial and do
  not quote it.
- The NRP gateway caps output at 48k tokens/min per model: occasional 429s
  in the logs are normal; the harness retries indefinitely.
- Mac mini 32K context: some multi_turn_long_context entries cannot fit.
  They fail as deployed and are reported as a finding, not retried.
- Retry passes must hold `~/bfcl/logs/retry.lock` (run_nrp_night2.sh does).
  If you ever run `find_failed_ids.py` by hand, wrap it in
  `flock ~/bfcl/logs/retry.lock ...` — it writes the shared
  `test_case_ids_to_generate.json`.
- Two lanes never write the same files: results are per-model. Do not run a
  second generate for a model that a lane is already generating.
- Do NOT: merge the PR, deploy the blog, email anyone, log timeportal
  hours (Andrea will decide those later), or start benchmark runs beyond
  restarting the units above.
- If the analysis or a commit fails, fix the immediate cause, note it in
  `notes/run-log.md`, and continue with the rest of the checklist.
