# BFCL ai-fleet analysis — core overall (no web_search)

Core overall = 10% non-live + 10% live + 10% irrelevance + 30% multi-turn + 40% memory, replicating the official aggregation with the agentic family reduced to memory (we do not run web_search).

## Fleet
| Run | Core overall | Non-live | Live | Irrelevance | Multi-turn | Memory | API calls | Latency mean |
|---|---|---|---|---|---|---|---|---|
| `nrp-deepseek-v4-flash-FC` | N/A | N/A | 0.00% | N/A | N/A | N/A | 133 | 27.4s |
| `nrp-glm-5-FC` | N/A | N/A | 0.00% | N/A | N/A | N/A | 601 | 34.1s |
| `nrp-qwen3-FC` | N/A | N/A | 0.00% | N/A | N/A | N/A | - | - |
| `nrp-qwen3-small-FC` | N/A | N/A | 0.00% | N/A | N/A | N/A | 745 | 3.7s |
| `nrp-qwen4-35b-a3b-FC` | N/A | N/A | 0.00% | N/A | N/A | N/A | - | - |
| `macmini-qwen4-35b-a3b-nvfp4-FC` | N/A | 85.17% | 77.35% | 74.13% | N/A | N/A | 9235 | 7.9s |
| `macmini-qwen4-35b-a3b-nvfp4-nothink-FC` | N/A | N/A | 0.00% | N/A | N/A | N/A | 32 | 8.1s |

## Official snapshot (2026-04-12) — same-family and standard candles
| Model | Core overall | Published overall | Recomputed full overall | Multi-turn | Memory |
|---|---|---|---|---|---|
| Claude-Opus-4-5-20251101 (FC) | 75.33% | 77.47% | 77.47% | 68.38% | 73.76% |
| Claude-Sonnet-4-5-20250929 (FC) | 70.03% | 73.24% | 73.24% | 61.37% | 64.95% |
| Claude-Haiku-4-5-20251001 (FC) | 62.88% | 68.70% | 68.70% | 53.62% | 54.41% |
| Gemini-3-Pro-Preview (FC) | 65.41% | 68.14% | 68.14% | 63.12% | 54.84% |
| Gemini-2.5-Flash (FC) | 52.69% | 56.24% | 56.23% | 36.25% | 41.29% |
| Gemini-2.5-Flash-Lite (FC) | 36.80% | 36.87% | 36.87% | 13.50% | 20.64% |
| GPT-5.2-2025-12-11 (FC) | 49.93% | 55.87% | 55.87% | 28.12% | 45.81% |
| GPT-5-mini-2025-08-07 (FC) | 47.92% | 55.46% | 55.46% | 27.50% | 44.30% |
| GPT-4.1-2025-04-14 (FC) | 45.14% | 53.96% | 53.96% | 38.88% | 23.87% |
| GLM-4.6 (FC thinking) | 68.02% | 72.38% | 72.38% | 68.00% | 55.70% |
| DeepSeek-V3.2-Exp (FC) | 51.06% | 54.12% | 54.12% | 37.38% | 54.19% |
| Qwen3-235B-A22B-Instruct-2507 (FC) | 41.97% | 47.99% | 47.99% | 45.38% | 23.87% |
| Qwen3-30B-A3B-Instruct-2507 (FC) | 40.42% | 41.39% | 41.39% | 30.00% | 17.63% |

## Replication validation (full overall vs published, all 108 snapshot models)
- models checked: 109
- max deviation: 0.006 pct-points (Gemini-2.5-Flash (FC))
- median deviation: 0.003 pct-points

## Missing categories for fleet models (run still in progress)

- `nrp-deepseek-v4-flash-FC`: irrelevance, live_irrelevance, live_multiple, live_parallel, live_parallel_multiple, live_relevance, live_simple, memory_kv, memory_rec_sum, memory_vector, multi_turn_base, multi_turn_long_context, multi_turn_miss_func, multi_turn_miss_param, multiple, parallel, parallel_multiple, simple_java, simple_javascript, simple_python
- `nrp-glm-5-FC`: irrelevance, live_irrelevance, live_multiple, live_parallel, live_parallel_multiple, live_relevance, live_simple, memory_kv, memory_rec_sum, memory_vector, multi_turn_base, multi_turn_long_context, multi_turn_miss_func, multi_turn_miss_param, multiple, parallel, parallel_multiple, simple_java, simple_javascript, simple_python
- `nrp-qwen3-FC`: irrelevance, live_irrelevance, live_multiple, live_parallel, live_parallel_multiple, live_relevance, live_simple, memory_kv, memory_rec_sum, memory_vector, multi_turn_base, multi_turn_long_context, multi_turn_miss_func, multi_turn_miss_param, multiple, parallel, parallel_multiple, simple_java, simple_javascript, simple_python
- `nrp-qwen3-small-FC`: irrelevance, live_irrelevance, live_multiple, live_parallel, live_parallel_multiple, live_relevance, live_simple, memory_kv, memory_rec_sum, memory_vector, multi_turn_base, multi_turn_long_context, multi_turn_miss_func, multi_turn_miss_param, multiple, parallel, parallel_multiple, simple_java, simple_javascript, simple_python
- `nrp-qwen4-35b-a3b-FC`: irrelevance, live_irrelevance, live_multiple, live_parallel, live_parallel_multiple, live_relevance, live_simple, memory_kv, memory_rec_sum, memory_vector, multi_turn_base, multi_turn_long_context, multi_turn_miss_func, multi_turn_miss_param, multiple, parallel, parallel_multiple, simple_java, simple_javascript, simple_python
- `macmini-qwen4-35b-a3b-nvfp4-FC`: memory_kv, memory_rec_sum, memory_vector, multi_turn_base, multi_turn_long_context, multi_turn_miss_func, multi_turn_miss_param
- `macmini-qwen4-35b-a3b-nvfp4-nothink-FC`: irrelevance, live_irrelevance, live_multiple, live_parallel, live_parallel_multiple, live_relevance, live_simple, memory_kv, memory_rec_sum, memory_vector, multi_turn_base, multi_turn_long_context, multi_turn_miss_func, multi_turn_miss_param, multiple, parallel, parallel_multiple, simple_java, simple_javascript, simple_python
