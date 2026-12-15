# Run log

## 2026-12-14 — setup, smoke test, launch

**Setup**
- Harness: shallow clone of ShishirPatil/gorilla at `f7cf735` (the commit behind the
  official leaderboard snapshot of 2026-04-12), venv with Python 3.11, `pip install -e .`.
  One extra dependency needed: `soundfile` (required by the `qwen_agent` import chain,
  not pulled in by the pinned dependencies).
- Custom models registered: seven entries, two handler modules (see
  [customizations/](../customizations/)). Smoke-verified on the NRP gateway and the
  Mac mini before the full runs.

**Verified behavior (details in customizations/README.md)**
- NRP gateway: native tool calls pass through on all five models; default output cap
  is generous (a 9,494-token thinking completion finished with `finish_reason=stop`),
  so the handler sends no `max_tokens`.
- Mac mini (Ollama 0.40.21): thinking is on by default via `/v1` (exposed in
  `message.reasoning`); body parameter `think` is ignored by `/v1`; `reasoning_effort:
  "none"` disables thinking (answers and token counts change to match native
  `/api/chat` `think: false`).

**Smoke test** (7 entries: 2 simple_python, 1 multiple, 1 live_simple, 1 irrelevance,
2 multi_turn_base, via `--run-ids` + `--partial-eval`):
- All single-turn categories 100% for glm-5 and both Mac mini variants; generation
  had zero transport/handler errors.
- glm-5 multi-turn 2/2. Both Mac mini variants 0/2: the tool-call plumbing is fine
  (four clean turns of well-formed calls) but the model diverges from the
  ground-truth state and spirals after an execution error. Real model behavior —
  the full 200-entry category will quantify it.

**Latency calibration from the smoke**: glm-5 mean 4.5 s/call (max 19.8 s);
Mac mini thinking-on 7.5 s/call, thinking-off 8.1 s/call (prefill-dominated on
multi-turn histories; aggregate throughput is compute-bound at ~60 tok/s and does
not improve with concurrency).

**Launched**
- Mac mini full run (`scripts/run_macmini.sh`): thinking-on then thinking-off,
  2 threads, detached with logs in `~/bfcl/logs/`.
- NRP overnight run (`scripts/run_nrp_overnight.sh`): scheduled 21:00 PT, sequential
  glm-5 (2 threads), qwen4-35b-a3b (4), qwen3-small (4), qwen3 (8),
  deepseek-v4-flash (8), each followed by evaluation and a failed-entry retry pass.

**Known limit**: the Mac mini serves the model with a 32K context as deployed; some
`multi_turn_long_context` tool results are ~21K tokens by themselves, so a subset of
that category cannot fit. Those entries fail as deployed and are reported as a
finding, not worked around.

## 2026-12-14 (later) — background-run mechanism fixed; analysis prepared

- The first launch (detached with `setsid nohup` from a tool shell) was killed
  after ~7 minutes together with the 21:00 scheduler: the processes escaped the
  shell's process group but not its cgroup, and the cleanup reaped them (no OOM,
  no reboot, no crash in the log, result files intact). Relaunched both under
  the systemd user manager (`systemd-run --user --unit=bfcl-macmini` and
  `bfcl-nrp-overnight`, wrapped in `systemd-inhibit` against system suspend) —
  the same pattern this machine already uses for its long-running services. The
  Mac mini run was also restructured to per-family order (non_live -> live ->
  multi_turn -> memory) with an evaluation after each family.
- Official aggregation replicated exactly from the harness source
  (`eval_checker/eval_runner_helper.py`): overall = 10% non-live + 10% live
  (entry-weighted) + 10% irrelevance + 30% multi-turn + 40% agentic. Validated
  against all 109 published models: max deviation 0.006 pct-points.
- Two consequences:
  - the harness's own "Overall Acc" for our runs would count the missing
    web_search as ZERO inside the 40% agentic family, deflating our models by
    roughly 10 points — it must not be used;
  - the like-for-like metric is the CORE overall (agentic = memory only),
    computed identically for our models and the official ones by
    `scripts/analyze_results.py`. For reference: Claude-Opus-4.5 goes from
    77.47% published to 75.33% core, GPT-5.2 from 55.87% to 49.93%, GLM-4.6
    from 72.38% to 68.02%.
- Official snapshot CSVs (overall + the 4 per-family files) pinned in
  `results/official_snapshot_2026-04-12/`.

## 2026-12-14 (night) — NRP plan restructured into parallel lanes

- 2.5 h into the 21:00 sequential run, glm-5 was at 19/5010 entries with a
  661-hour ETA. Diagnosis from the result files: with all four families in
  one `bfcl generate` the harness runs the memory family first, and glm-5's
  memory-prereq entries cost ~19 API calls each at ~35 s/call (mean; long
  prerequisite conversations, thinking at max effort) — ~11 min/entry at
  its documented 2-request concurrency cap. Latency-bound, zero transport
  errors: no retry storm, just slow calls at the only concurrency NRP
  allows for glm-5 (fair-use table, 2026-12-10: glm-5 2, qwen3-small 8,
  qwen3/deepseek-v4-flash 16, 48k output tokens/min per model).
- Consequence: one-model-at-a-time could not deliver even two models by
  morning. Replaced `run_nrp_overnight.sh` mid-run with
  `run_nrp_night2.sh`: three parallel lanes (glm-5 @2;
  deepseek-v4-flash @12 then qwen3 @8; qwen3-small @8 then qwen4-35b-a3b @4,
  unlisted cap so conservative), one family per generate command in the
  order non_live -> live -> multi_turn -> memory with an evaluate after
  each, so complete families and scores land incrementally.
- Cross-lane hazards handled: retry passes serialize on
  `flock ~/bfcl/logs/retry.lock` because `find_failed_ids.py` writes the
  shared `test_case_ids_to_generate.json` at the harness root; the
  all-MiniLM-L6-v2 encoder for memory_vector scoring was pre-downloaded
  before any memory evaluate can race on the HF cache.
- Expected overnight: deepseek-v4-flash and qwen3-small complete; glm-5
  single-turn families complete with multi_turn grinding on (its full run
  is a ~2-day affair at cap 2); macmini thinking-ON through multi_turn.
- Wake-up automation: this session gets a timed prompt every 45 min
  following `notes/overnight_babysit.md` (status -> evaluate/analyze ->
  commit results -> update draft post -> short report), expiring 07:30 PT.

