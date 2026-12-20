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


## 2026-12-15 06:00 — Mac mini multi-turn execution bug (colon in instance name), fixed and regenerating

- Symptom: macmini thinking-ON multi_turn evaluated at 3.38% (miss_func
  2.5%). Every single tool execution in every entry failed with
  `Error during execution: invalid decimal literal (<string>, line 1)`,
  while the model's calls decoded correctly (`ls()`,
  `cd(folder='document')`, ...) and single-turn families scored normally.
- Root cause: the Ollama model name is `qwen4:35b-a3b-nvfp4`. The harness
  builds the execution instance name from
  `model_name.replace("/", "_").replace("-", "_").replace(".", "_")`
  (base_handler) plus `re.sub(r'[-./]', '_', ...)` (multi_turn_utils) —
  neither replaces `:`. The eval'd call becomes
  `qwen4:35b_a3b_nvfp4_..._instance.ls()`, which Python parses as the
  variable annotation `qwen4:` followed by `35b_...` → SyntaxError
  "invalid decimal literal". Reproduced standalone in one line of eval.
  NRP model names contain no colon, so only the Mac mini runs were hit;
  the eval-side ground-truth execution uses the registry name (colon-free)
  which is why GT state was built correctly and the score was 3% instead
  of an eval crash.
- Fix (harness working tree, one local commit on top of pinned f7cf735):
  add `:` to both sanitizations. Verified end-to-end by executing real
  GorillaFileSystem calls through `execute_multi_turn_func_call` with the
  macmini name — clean results.
- Impact: all execution-dependent results for the Mac mini were invalid:
  thinking-ON multi_turn (798 entries, ~10.4 h) and the in-flight memory
  prereqs; plus 2 stale smoke-test multi_turn entries of thinking-OFF.
  Single-turn families (AST-checked, no execution) are unaffected and
  remain valid: ON non-live 85.17% / live 77.35%.
- Action: stopped bfcl-macmini, deleted the affected result and score
  files (thinking-ON multi_turn + agentic/memory, thinking-OFF
  multi_turn), relaunched as bfcl-macmini2 (log
  `macmini_run3_20261215.log`). It regenerates thinking-ON multi_turn
  (~10 h at the Mac mini's pace) then memory, then thinking-OFF. The
  3.38% was never quoted in the post or committed as a result.
- Lesson: when adding a model whose serving name contains `:` (Ollama
  convention), smoke-test a multi-turn entry that actually executes a
  call, not just AST-scored single-turn categories.

## 2026-12-15 07:00 — Daytime NRP pause (fair-use courtesy), evening resume

- Andrea's call: keep the NRP footprint off the shared gateway during the
  working day — pause the NRP lanes at 09:00 PT, resume 19:00 PT tonight.
  The Mac mini (own hardware) runs uninterrupted.
- Implementation (no agent dependency): two one-shot systemd user timers,
  `bfcl-nrp-pause.timer` (09:00) and `bfcl-nrp-resume.timer` (19:00),
  driving `scripts/pause_nrp_daytime.sh` and
  `scripts/resume_nrp_evening.sh`. The resume relaunches the runner as
  transient unit `bfcl-nrp-night3` (log `nrp_night3_20261215.log`) and
  self-disables both timers on success. Both scripts are idempotent: the
  runner is resumable (`bfcl generate` skips entries with results), the
  pause stops any active NRP runner unit, the resume stops any previous
  runner before launching, so a re-run never double-launches.
- Safety net: two one-shot agent wake-ups (09:10 and 19:15 PT) verify the
  timers fired and fix it if not, per the same instruction.
- Expected effect: NRP idle 09:00-19:00; tonight lane C (qwen4-35b
  multi_turn tail + memory) finishes ~21:00, lanes A/B (glm-5, qwen3 plus
  deepseek's retry tail) run overnight and complete early tomorrow
  morning. Lane logs keep appending to the same nrp_lane[ABC]_*.log files,
  so the evaluate-marker analysis pipeline is unaffected.

## 2026-12-17 — All NRP runs complete; Mac mini thinking-on complete

- Night-3 finished all three lanes by 2026-12-16 11:56 PT (glm-5 last,
  its memory family closing at 11:56). The daytime-pause timers are
  elapsed and inert; stopped and disabled both (unit files kept for the
  record). Stopped/failed transient units reset from the unit list.
- Mac mini thinking-ON completed its regenerated multi_turn (800 entries,
  2026-12-15 21:16) and memory (155 x 3, 2026-12-17 04:29) with zero
  execution errors — the colon fix holds across ~30 h of generation.
  Thinking-OFF finished its single-turns and is in multi_turn (~17 h
  left at ~90 s/entry), memory after.
- deepseek-v4-flash keeps exactly 1 failed entry (multi_turn_miss_func)
  after two retry passes — deterministic failure, scored as incorrect by
  the harness; no further retries attempted.
- Complete core overall ranking: glm-5 76.63% (beats Claude Opus 4.5's
  75.33% on the same categories), qwen3-small 74.97%, deepseek-v4-flash
  70.97%, qwen4-35b-a3b 69.79%, qwen3 69.25%, Mac mini thinking-ON
  68.89%. glm-5's memory family (85.81%) is 12 points above the best
  official candle.

## 2026-12-18 — Mac mini thinking-OFF multi_turn complete

- Thinking-OFF multi_turn finished and evaluated 2026-12-18 13:29 PT:
  **45.62%** (vs 59.00% thinking ON) — thinking mode is worth 13.4
  points on multi-turn, on top of 10.6 on non-live call accuracy.
  Scores synced and committed; post updated (agentic table, thinking
  comparison, latency table, takeaways).
- Memory (the last family) in progress: ~226 s/entry, 15/576 done at
  14:35 PT, ETA early Sunday Dec 20 (~01:45 PT plus retry/evaluate
  pass). The earlier "late Dec 18" estimate came from multi-turn's
  2 min/entry rate; memory entries each carry a long prerequisite
  conversation (the thinking-ON run took 31 h for the same family).
- Nothink full-run mean latency so far 18.5 s over 13,185 calls
  (single-turns alone were 8.8 s; multi-turn entries pull it up).
- Wrap-up scheduled as a one-shot task for Dec 20 08:00 PT in the
  benchmark thread: analyze, commit, final post pass, summary to
  Andrea.

## 2026-12-20 — Benchmark complete: thinking-OFF memory family

- Thinking-OFF memory finished and evaluated 2026-12-19 01:05 PT:
  **60.86%** (vs 68.82% thinking ON). Final thinking-OFF core
  overall: **60.27%** — 8.6 points below thinking ON's 68.89%.
- Multi_turn re-evaluated 01:06 after the 2-entry retry pass: score
  unchanged at 45.62% (both retries deterministic failures, scored
  incorrect — same pattern as deepseek-v4-flash's single one).
- Unit bfcl-macmini2 exited success. Full nothink run: 16,508 API
  calls, mean latency 19.4 s. Scores re-synced (agentic/ included).
- All seven runs complete. Final fleet ranking (core overall): glm-5
  76.63%, qwen3-small 74.97%, deepseek-v4-flash 70.97%, qwen4-35b-a3b
  69.79%, qwen3 69.25%, Mac mini thinking-ON 68.89%, Mac mini
  thinking-OFF 60.27%.
