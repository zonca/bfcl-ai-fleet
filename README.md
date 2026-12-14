# bfcl-ai-fleet

Objective tool-use intelligence and performance numbers for the LLMs I actually run,
measured with the [Berkeley Function Calling Leaderboard (BFCL)](https://gorilla.cs.berkeley.edu/leaderboard.html)
harness pinned to the exact commit behind the current official leaderboard
([`f7cf735`](https://github.com/ShishirPatil/gorilla/commit/f7cf7359b7ac615a0b294831c5ba2bc95ee4a000)).

Why: I pick coding-agent models for my tools from the models I can actually reach — the
[NRP](https://nrp.ai/documentation/userdocs/ai/llm-managed/) community LLM gateway and a
Mac mini under my desk — and I wanted an objective, reproducible ranking instead of vibes.

## The fleet

| Run | Serving | Notes |
|---|---|---|
| `nrp-deepseek-v4-flash-FC` | NRP gateway, datacenter GPUs | thinking default `max` |
| `nrp-glm-5-FC` | NRP gateway | thinking always on |
| `nrp-qwen3-FC` | NRP gateway | Qwen3.8-Flash-Next, thinking default `xhigh` |
| `nrp-qwen3-small-FC` | NRP gateway | Qwen3.8-27B |
| `nrp-qwen4-35b-a3b-FC` | NRP gateway | same weights as the Mac mini rows |
| `macmini-qwen4-35b-a3b-nvfp4-FC` | Ollama on a Mac mini, nvfp4 | thinking ON, as deployed |
| `macmini-qwen4-35b-a3b-nvfp4-nothink-FC` | Ollama on a Mac mini, nvfp4 | thinking OFF |

Rows 5 vs 6/7 isolate the serving stack and quantization on identical weights; 6 vs 7
isolates the thinking mode.

## Method

- Native function calling (FC) mode for every model.
- Every scoring category except `web_search` (needs an external search API) and
  `format_sensitivity` (prompt-mode models only): 13 single-turn categories, 4 multi-turn,
  3 memory.
- Models run as deployed (default thinking configuration), matching how coding agents
  actually use them.
- Generation through the official `bfcl` harness; every category scores deterministically
  (AST/exec for single-turn, state re-execution for multi-turn, exact-answer checking for
  memory) — no LLM judge involved, so all numbers are exactly reproducible.
- NRP runs respect the [fair-use policy](https://nrp.ai/documentation/userdocs/ai/llm-managed/fair-use/):
  conservative per-model concurrency and overnight scheduling.
- Comparison against the official leaderboard snapshot (2026-04-12, commit `f7cf735`):
  same-family entries and standard candles (Claude, Gemini, GPT), FC-vs-FC only, with a
  like-for-like "core overall" recomputed over the categories actually run.

## Repository layout

- `customizations/` — handler and model-config additions that register the seven runs in
  the pinned BFCL checkout (applied on top of a shallow clone at `f7cf735`).
- `scripts/` — run scripts (NRP overnight runner, Mac mini runner), latency
  micro-benchmark, analysis and plotting.
- `results/` — per-model score CSVs and result files, added as runs complete.
- `notes/` — methodology notes and findings.

## Reproduce

```bash
git clone https://github.com/ShishirPatil/gorilla.git
cd gorilla && git checkout f7cf7359b7ac615a0b294831c5ba2bc95ee4a000
cd berkeley-function-call-leaderboard
# apply the customizations/ patch, create a venv, pip install -e .,
# copy .env.example to .env and fill in your keys
# then run the commands in scripts/
```

## Status

Work in progress: runs and results are being added as they complete.

## Credit

BFCL is by the UC Berkeley Gorilla project (Apache 2.0). This repository only adds custom
model handlers, run scripts, and results.

## License

MIT
