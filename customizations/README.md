# BFCL customizations for the ai-fleet runs

Everything needed to register seven custom function-calling models in the
pinned BFCL checkout ([ShishirPatil/gorilla](https://github.com/ShishirPatil/gorilla)
commit `f7cf7359b7ac615a0b294831c5ba2bc95ee4a000`):

| Registry name (`--model`) | Handler | Endpoint |
|---|---|---|
| `nrp-deepseek-v4-flash-FC` | `NRPHandler` | NRP gateway |
| `nrp-glm-5-FC` | `NRPHandler` | NRP gateway |
| `nrp-qwen3-FC` | `NRPHandler` | NRP gateway |
| `nrp-qwen3-small-FC` | `NRPHandler` | NRP gateway |
| `nrp-qwen4-35b-a3b-FC` | `NRPHandler` | NRP gateway |
| `macmini-qwen4-35b-a3b-nvfp4-FC` | `OllamaHandler` | Ollama, thinking on |
| `macmini-qwen4-35b-a3b-nvfp4-nothink-FC` | `OllamaNoThinkHandler` | Ollama, thinking off |

## Files

- `handlers/nrp.py`, `handlers/ollama_fc.py` — two small handler modules
  subclassing `OpenAICompletionsHandler` (the Novita pattern: native tools,
  no `store` parameter, per-provider base URL and API key).
- `model_config_and_supported_models.patch` — adds the imports, the seven
  `ModelConfig` entries (all `is_fc_model=True`, `underscore_to_dot=True`) and
  the `SUPPORTED_MODELS` keys.
- `env.fleet.example` — the environment variables the handlers read.
- `apply.sh` — copies the handlers and applies the patch to a checkout.

## Behavior notes (verified empirically, Dec 2026)

- **NRP gateway**: the default output cap is generous — multi-thousand-token
  thinking completions finish with `finish_reason=stop` — so the handler sends
  no `max_tokens`, which also keeps requests clear of the gateway's
  "requests >= 35% of context" single-concurrency rule. 429 responses are
  retried indefinitely with exponential backoff (inherited from the base
  handler).
- **Ollama 0.40.21 thinking toggle** (through the OpenAI-compatible
  `/v1/chat/completions`, which is what the handler uses):
  - thinking is **on by default** for `qwen4:35b-a3b-nvfp4`, exposed in the
    response `reasoning` field — this is the as-deployed "thinking on" run;
  - a `think` body parameter is **ignored** by `/v1` (verified: no change in
    behavior or token counts);
  - `reasoning_effort: "none"` **disables** thinking (verified: answers and
    token counts change to match the native `/api/chat` `think: false`
    behavior) — this is the "thinking off" run;
  - `reasoning_effort` values `minimal`/`low`/`medium` keep thinking on.
- Aggregate generation throughput on the Mac mini is compute-bound (~60 tok/s)
  and does not increase with request concurrency.
